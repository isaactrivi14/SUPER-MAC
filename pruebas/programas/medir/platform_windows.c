// SPDX-License-Identifier: GPL-3.0-or-later
// The functions that end in A take UTF-8: the manifest says so (../windows.manifest).
#define WIN32_LEAN_AND_MEAN
#include "platform.h"

#include <winsock2.h>
#include <windows.h>
#include <winternl.h>
#include <psapi.h>

#include <process.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef CREATE_WAITABLE_TIMER_HIGH_RESOLUTION
#define CREATE_WAITABLE_TIMER_HIGH_RESOLUTION 0x00000002
#endif

void fail(const char *what)
{
    fprintf(stderr, "ERROR: %s: %lu\n", what, GetLastError());
    exit(1);
}

int64_t now_ns(void)
{
    static LARGE_INTEGER frequency;
    LARGE_INTEGER counter;
    if (frequency.QuadPart == 0) {
        QueryPerformanceFrequency(&frequency);
    }
    QueryPerformanceCounter(&counter);
    const int64_t seconds = counter.QuadPart / frequency.QuadPart;
    const int64_t rest = counter.QuadPart % frequency.QuadPart;
    return seconds * INT64_C(1000000000) + rest * INT64_C(1000000000) / frequency.QuadPart;
}

int cpu_count(void)
{
    return (int)GetActiveProcessorCount(ALL_PROCESSOR_GROUPS);
}

void run_on_cpu(int cpu)
{
    if (SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu) == 0) {
        fail("SetThreadAffinityMask");
    }
}

struct Thread {
    HANDLE handle;
    ThreadMain main;
    void *argument;
};

static unsigned __stdcall thread_begin(void *thread)
{
    const Thread *self = thread;
    self->main(self->argument);
    return 0;
}

Thread *thread_start(ThreadMain main, void *argument)
{
    Thread *thread = malloc(sizeof *thread);
    if (!thread) {
        fail("malloc");
    }
    thread->main = main;
    thread->argument = argument;
    thread->handle = (HANDLE)_beginthreadex(NULL, 0, thread_begin, thread, 0, NULL);
    if (!thread->handle) {
        fail("_beginthreadex");
    }
    return thread;
}

void thread_join(Thread *thread)
{
    WaitForSingleObject(thread->handle, INFINITE);
    CloseHandle(thread->handle);
    free(thread);
}

struct Semaphore {
    HANDLE handle;
};

Semaphore *semaphore_new(void)
{
    Semaphore *semaphore = malloc(sizeof *semaphore);
    if (!semaphore) {
        fail("malloc");
    }
    semaphore->handle = CreateSemaphoreA(NULL, 0, MAXLONG, NULL);
    if (!semaphore->handle) {
        fail("CreateSemaphore");
    }
    return semaphore;
}

void semaphore_post(Semaphore *semaphore)
{
    ReleaseSemaphore(semaphore->handle, 1, NULL);
}

void semaphore_wait(Semaphore *semaphore)
{
    WaitForSingleObject(semaphore->handle, INFINITE);
}

void semaphore_free(Semaphore *semaphore)
{
    CloseHandle(semaphore->handle);
    free(semaphore);
}

struct Alarm {
    HANDLE timer;
};

Alarm *alarm_new(void)
{
    Alarm *alarm = malloc(sizeof *alarm);
    if (!alarm) {
        fail("malloc");
    }
    // The normal timer has steps of 1 to 16 ms, and the test would measure the timer.
    alarm->timer = CreateWaitableTimerExW(NULL, NULL, CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_ALL_ACCESS);
    if (!alarm->timer) {
        fail("CreateWaitableTimerEx");
    }
    return alarm;
}

void alarm_sleep_until(Alarm *alarm, int64_t moment)
{
    const int64_t left = moment - now_ns();
    if (left <= 0) {
        return;
    }
    const LARGE_INTEGER due = {.QuadPart = -(left / 100)};
    if (!SetWaitableTimer(alarm->timer, &due, 0, NULL, NULL, FALSE)) {
        fail("SetWaitableTimer");
    }
    WaitForSingleObject(alarm->timer, INFINITE);
}

void alarm_free(Alarm *alarm)
{
    CloseHandle(alarm->timer);
    free(alarm);
}

void *pages_new(size_t size)
{
    void *pages = VirtualAlloc(NULL, size, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!pages) {
        fail("VirtualAlloc");
    }
    return pages;
}

void pages_free(void *pages, size_t size)
{
    (void)size;
    VirtualFree(pages, 0, MEM_RELEASE);
}

void smallest_system_call(void)
{
    static ULONG(NTAPI * number)(void);
    if (!number) {
        const FARPROC found = GetProcAddress(GetModuleHandleA("ntdll.dll"), "NtGetCurrentProcessorNumber");
        if (!found) {
            fail("NtGetCurrentProcessorNumber");
        }
        memcpy(&number, &found, sizeof number);
    }
    number();
}

void run_empty_process(void)
{
    static char program[PATH_SIZE];
    if (!program[0] && GetModuleFileNameA(NULL, program, sizeof program) == 0) {
        fail("GetModuleFileName");
    }
    char command[PATH_SIZE + 16];
    snprintf(command, sizeof command, "\"%s\" nothing", program);
    STARTUPINFOA start = {.cb = sizeof start};
    PROCESS_INFORMATION child;
    if (!CreateProcessA(program, command, NULL, NULL, FALSE, 0, NULL, NULL, &start, &child)) {
        fail("CreateProcess");
    }
    DWORD status = 1;
    WaitForSingleObject(child.hProcess, INFINITE);
    GetExitCodeProcess(child.hProcess, &status);
    CloseHandle(child.hThread);
    CloseHandle(child.hProcess);
    if (status != 0) {
        fail("the empty process");
    }
}

struct Channel {
    bool tcp;
    HANDLE in[2];
    HANDLE out[2];
    SOCKET socket[2];
};

Channel *channel_new(bool tcp)
{
    Channel *channel = calloc(1, sizeof *channel);
    if (!channel) {
        fail("malloc");
    }
    channel->tcp = tcp;
    if (!tcp) {
        if (!CreatePipe(&channel->in[1], &channel->out[0], NULL, 0)
            || !CreatePipe(&channel->in[0], &channel->out[1], NULL, 0)) {
            fail("CreatePipe");
        }
        return channel;
    }
    WSADATA data;
    if (WSAStartup(MAKEWORD(2, 2), &data) != 0) {
        fail("WSAStartup");
    }
    struct sockaddr_in address = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
    int size = sizeof address;
    const SOCKET door = socket(AF_INET, SOCK_STREAM, 0);
    channel->socket[0] = socket(AF_INET, SOCK_STREAM, 0);
    if (door == INVALID_SOCKET || channel->socket[0] == INVALID_SOCKET || bind(door, (struct sockaddr *)&address, size) != 0
        || listen(door, 1) != 0 || getsockname(door, (struct sockaddr *)&address, &size) != 0
        || connect(channel->socket[0], (struct sockaddr *)&address, size) != 0) {
        fail("TCP");
    }
    channel->socket[1] = accept(door, NULL, NULL);
    if (channel->socket[1] == INVALID_SOCKET) {
        fail("TCP");
    }
    const BOOL yes = TRUE;
    for (int end = 0; end < 2; ++end) {
        if (setsockopt(channel->socket[end], IPPROTO_TCP, TCP_NODELAY, (const char *)&yes, sizeof yes) != 0) {
            fail("TCP_NODELAY");
        }
    }
    closesocket(door);
    return channel;
}

void channel_send(Channel *channel, int end, uint8_t byte)
{
    DWORD written = 0;
    if (channel->tcp ? send(channel->socket[end], (const char *)&byte, 1, 0) != 1
                     : !WriteFile(channel->out[end], &byte, 1, &written, NULL)) {
        fail("write");
    }
}

uint8_t channel_receive(Channel *channel, int end)
{
    uint8_t byte = 0;
    DWORD read = 0;
    if (channel->tcp ? recv(channel->socket[end], (char *)&byte, 1, 0) != 1
                     : !ReadFile(channel->in[end], &byte, 1, &read, NULL)) {
        fail("read");
    }
    return byte;
}

void channel_free(Channel *channel)
{
    for (int end = 0; end < 2; ++end) {
        if (channel->tcp) {
            closesocket(channel->socket[end]);
        } else {
            CloseHandle(channel->in[end]);
            CloseHandle(channel->out[end]);
        }
    }
    free(channel);
}

void directory_make(const char *path)
{
    if (!CreateDirectoryA(path, NULL)) {
        fail(path);
    }
}

void directory_remove(const char *path)
{
    if (!RemoveDirectoryA(path)) {
        fail(path);
    }
}

size_t directory_list(const char *path, uint64_t *bytes)
{
    char pattern[PATH_SIZE];
    snprintf(pattern, sizeof pattern, "%s/*", path);
    WIN32_FIND_DATAA found;
    const HANDLE search = FindFirstFileExA(pattern, FindExInfoBasic, &found, FindExSearchNameMatch, NULL, FIND_FIRST_EX_LARGE_FETCH);
    if (search == INVALID_HANDLE_VALUE) {
        fail(path);
    }
    size_t count = 0;
    do {
        if (found.cFileName[0] != '.') {
            *bytes += ((uint64_t)found.nFileSizeHigh << 32) | found.nFileSizeLow;
            ++count;
        }
    } while (FindNextFileA(search, &found));
    FindClose(search);
    return count;
}

void file_write(const char *path, const void *data, size_t size)
{
    const HANDLE file = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD written = 0;
    if (file == INVALID_HANDLE_VALUE || !WriteFile(file, data, (DWORD)size, &written, NULL) || written != size
        || !CloseHandle(file)) {
        fail(path);
    }
}

static void read_with(const char *path, void *data, size_t size, DWORD flags)
{
    const HANDLE file = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, flags, NULL);
    DWORD count = 0;
    if (file == INVALID_HANDLE_VALUE || !ReadFile(file, data, (DWORD)size, &count, NULL) || count != size) {
        fail(path);
    }
    CloseHandle(file);
}

void file_read(const char *path, void *data, size_t size)
{
    read_with(path, data, size, FILE_ATTRIBUTE_NORMAL);
}

void file_read_from_disk(const char *path, void *data, size_t size)
{
    read_with(path, data, size, FILE_FLAG_NO_BUFFERING);
}

void file_rename(const char *from, const char *to)
{
    if (!MoveFileA(from, to)) {
        fail(from);
    }
}

void file_remove(const char *path)
{
    if (!DeleteFileA(path)) {
        fail(path);
    }
}

typedef NTSTATUS(NTAPI *FlushEx)(HANDLE, ULONG, PVOID, ULONG, PIO_STATUS_BLOCK);

static void flush_without_barrier(void *state, const char *path)
{
    const FlushEx flush = *(const FlushEx *)state;
    const HANDLE file = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    IO_STATUS_BLOCK status;
    const ULONG no_sync = 2; // FLUSH_FLAGS_NO_SYNC: to the disk, and the order to the disk comes later
    if (file == INVALID_HANDLE_VALUE
        || (flush ? flush(file, no_sync, NULL, 0, &status) < 0 : !FlushFileBuffers(file))) {
        fail(path);
    }
    CloseHandle(file);
}

void flush_to_disk(const char *directory, FileList files, void *context)
{
    // A normal program cannot flush a whole volume, as syncfs() does on Linux. So the files go one
    // by one without waiting for the disk, and the last flush empties the memory of the disk and
    // the journal of NTFS, where renames and removals are.
    if (files) {
        FlushEx flush = NULL;  // Windows has had it since version 8; Wine may not
        const FARPROC found = GetProcAddress(GetModuleHandleA("ntdll.dll"), "NtFlushBuffersFileEx");
        memcpy(&flush, &found, sizeof flush);
        files(context, flush_without_barrier, &flush);
    }
    char path[PATH_SIZE];
    snprintf(path, sizeof path, "%s/flush", directory);
    const HANDLE file = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    DWORD written = 0;
    if (file == INVALID_HANDLE_VALUE || !WriteFile(file, "x", 1, &written, NULL) || !FlushFileBuffers(file)) {
        fail(path);
    }
    CloseHandle(file);
    file_remove(path);
}

static uint64_t number(FILETIME time)
{
    return ((uint64_t)time.dwHighDateTime << 32) | time.dwLowDateTime;
}

CpuTimes cpu_times(void)
{
    FILETIME idle;
    FILETIME kernel;  // it has the idle time inside
    FILETIME user;
    if (!GetSystemTimes(&idle, &kernel, &user)) {
        fail("GetSystemTimes");
    }
    return (CpuTimes){.total = number(kernel) + number(user), .idle = number(idle)};
}

Memory memory_of_system(void)
{
    MEMORYSTATUSEX status = {.dwLength = sizeof status};
    if (!GlobalMemoryStatusEx(&status)) {
        fail("GlobalMemoryStatusEx");
    }
    return (Memory){.total = status.ullTotalPhys, .available = status.ullAvailPhys};
}

int process_count(void)
{
    static DWORD ids[16384];
    DWORD bytes = 0;
    if (!EnumProcesses(ids, sizeof ids, &bytes)) {
        fail("EnumProcesses");
    }
    return (int)(bytes / sizeof *ids) - 1;  // all but the idle one, that is not a process
}

double next_tick_of_hardware_clock(void)
{
    return -1;
}
