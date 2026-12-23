// SPDX-License-Identifier: GPL-3.0-or-later
#define _GNU_SOURCE
#include "platform.h"

#include <arpa/inet.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/tcp.h>
#include <pthread.h>
#include <sched.h>
#include <semaphore.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

void fail(const char *what)
{
    fprintf(stderr, "ERROR: %s: %s\n", what, strerror(errno));
    exit(1);
}

int64_t now_ns(void)
{
    struct timespec time;
    clock_gettime(CLOCK_MONOTONIC, &time);
    return time.tv_sec * INT64_C(1000000000) + time.tv_nsec;
}

int cpu_count(void)
{
    cpu_set_t set;
    if (sched_getaffinity(0, sizeof set, &set) != 0) {
        fail("sched_getaffinity");
    }
    return CPU_COUNT(&set);
}

void run_on_cpu(int cpu)
{
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof set, &set) != 0) {
        fail("sched_setaffinity");
    }
}

struct Thread {
    pthread_t id;
    ThreadMain main;
    void *argument;
};

static void *thread_begin(void *thread)
{
    const Thread *self = thread;
    self->main(self->argument);
    return NULL;
}

Thread *thread_start(ThreadMain main, void *argument)
{
    Thread *thread = malloc(sizeof *thread);
    if (!thread) {
        fail("malloc");
    }
    thread->main = main;
    thread->argument = argument;
    errno = pthread_create(&thread->id, NULL, thread_begin, thread);
    if (errno != 0) {
        fail("pthread_create");
    }
    return thread;
}

void thread_join(Thread *thread)
{
    pthread_join(thread->id, NULL);
    free(thread);
}

struct Semaphore {
    sem_t value;
};

Semaphore *semaphore_new(void)
{
    Semaphore *semaphore = malloc(sizeof *semaphore);
    if (!semaphore || sem_init(&semaphore->value, 0, 0) != 0) {
        fail("sem_init");
    }
    return semaphore;
}

void semaphore_post(Semaphore *semaphore)
{
    sem_post(&semaphore->value);
}

void semaphore_wait(Semaphore *semaphore)
{
    while (sem_wait(&semaphore->value) != 0) {
    }
}

void semaphore_free(Semaphore *semaphore)
{
    sem_destroy(&semaphore->value);
    free(semaphore);
}

struct Alarm {
    int unused;
};

Alarm *alarm_new(void)
{
    static Alarm alarm;
    return &alarm;
}

void alarm_sleep_until(Alarm *alarm, int64_t moment)
{
    (void)alarm;
    const struct timespec time = {.tv_sec = moment / 1000000000, .tv_nsec = moment % 1000000000};
    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &time, NULL) == EINTR) {
    }
}

void alarm_free(Alarm *alarm)
{
    (void)alarm;
}

void *pages_new(size_t size)
{
    void *pages = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (pages == MAP_FAILED) {
        fail("mmap");
    }
    return pages;
}

void pages_free(void *pages, size_t size)
{
    munmap(pages, size);
}

void smallest_system_call(void)
{
    // The number of the CPU, asked to the kernel: the same as NtGetCurrentProcessorNumber.
    syscall(SYS_getcpu, NULL, NULL, NULL);
}

void run_empty_process(void)
{
    static char program[PATH_SIZE];
    if (!program[0] && readlink("/proc/self/exe", program, sizeof program - 1) < 0) {
        fail("/proc/self/exe");
    }
    char *const arguments[] = {program, "nothing", NULL};
    pid_t child;
    errno = posix_spawn(&child, program, NULL, NULL, arguments, environ);
    int status = 0;
    if (errno != 0 || waitpid(child, &status, 0) != child || status != 0) {
        fail("posix_spawn");
    }
}

struct Channel {
    int in[2];
    int out[2];
};

Channel *channel_new(bool tcp)
{
    Channel *channel = malloc(sizeof *channel);
    if (!channel) {
        fail("malloc");
    }
    if (!tcp) {
        int there[2];
        int back[2];
        if (pipe(there) != 0 || pipe(back) != 0) {
            fail("pipe");
        }
        *channel = (Channel){.in = {back[0], there[0]}, .out = {there[1], back[1]}};
        return channel;
    }
    struct sockaddr_in address = {.sin_family = AF_INET, .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
    socklen_t size = sizeof address;
    const int door = socket(AF_INET, SOCK_STREAM, 0);
    const int first = socket(AF_INET, SOCK_STREAM, 0);
    if (door < 0 || first < 0 || bind(door, (struct sockaddr *)&address, size) != 0 || listen(door, 1) != 0
        || getsockname(door, (struct sockaddr *)&address, &size) != 0
        || connect(first, (struct sockaddr *)&address, size) != 0) {
        fail("TCP");
    }
    const int second = accept(door, NULL, NULL);
    const int yes = 1;
    if (second < 0 || setsockopt(first, IPPROTO_TCP, TCP_NODELAY, &yes, sizeof yes) != 0
        || setsockopt(second, IPPROTO_TCP, TCP_NODELAY, &yes, sizeof yes) != 0) {
        fail("TCP");
    }
    close(door);
    *channel = (Channel){.in = {first, second}, .out = {first, second}};
    return channel;
}

void channel_send(Channel *channel, int end, uint8_t byte)
{
    if (write(channel->out[end], &byte, 1) != 1) {
        fail("write");
    }
}

uint8_t channel_receive(Channel *channel, int end)
{
    uint8_t byte = 0;
    if (read(channel->in[end], &byte, 1) != 1) {
        fail("read");
    }
    return byte;
}

void channel_free(Channel *channel)
{
    for (int end = 0; end < 2; ++end) {
        close(channel->in[end]);
        if (channel->out[end] != channel->in[end]) {
            close(channel->out[end]);
        }
    }
    free(channel);
}

void directory_make(const char *path)
{
    if (mkdir(path, 0700) != 0) {
        fail(path);
    }
}

void directory_remove(const char *path)
{
    if (rmdir(path) != 0) {
        fail(path);
    }
}

size_t directory_list(const char *path, uint64_t *bytes)
{
    DIR *directory = opendir(path);
    if (!directory) {
        fail(path);
    }
    size_t count = 0;
    for (const struct dirent *entry; (entry = readdir(directory));) {
        if (entry->d_name[0] == '.') {
            continue;
        }
        struct stat file;
        if (fstatat(dirfd(directory), entry->d_name, &file, AT_SYMLINK_NOFOLLOW) != 0) {
            fail(entry->d_name);
        }
        *bytes += (uint64_t)file.st_size;
        ++count;
    }
    closedir(directory);
    return count;
}

void file_write(const char *path, const void *data, size_t size)
{
    const int file = open(path, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    if (file < 0 || write(file, data, size) != (ssize_t)size || close(file) != 0) {
        fail(path);
    }
}

void file_read(const char *path, void *data, size_t size)
{
    const int file = open(path, O_RDONLY | O_CLOEXEC);
    if (file < 0 || read(file, data, size) != (ssize_t)size) {
        fail(path);
    }
    close(file);
}

void file_read_from_disk(const char *path, void *data, size_t size)
{
    // What is already on the disk leaves the cache; what is not, stays, and it would be a lie to
    // read it. That is why flush_to_disk() comes first.
    const int file = open(path, O_RDONLY | O_CLOEXEC);
    if (file < 0 || posix_fadvise(file, 0, 0, POSIX_FADV_DONTNEED) != 0 || read(file, data, size) != (ssize_t)size) {
        fail(path);
    }
    close(file);
}

void file_rename(const char *from, const char *to)
{
    if (rename(from, to) != 0) {
        fail(from);
    }
}

void file_remove(const char *path)
{
    if (unlink(path) != 0) {
        fail(path);
    }
}

void flush_to_disk(const char *directory, FileList files, void *context)
{
    (void)files;
    (void)context;
    const int folder = open(directory, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (folder < 0 || syncfs(folder) != 0) {
        fail(directory);
    }
    close(folder);
}

static void read_text(const char *path, char *text, size_t size)
{
    const int file = open(path, O_RDONLY | O_CLOEXEC);
    const ssize_t length = file < 0 ? -1 : read(file, text, size - 1);
    if (length < 0) {
        fail(path);
    }
    text[length] = '\0';
    close(file);
}

CpuTimes cpu_times(void)
{
    char text[512];
    read_text("/proc/stat", text, sizeof text);
    // user nice system idle iowait irq softirq steal; the guests are already in user and nice.
    unsigned long long v[8] = {0};
    if (sscanf(text, "cpu %llu %llu %llu %llu %llu %llu %llu %llu", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6],
               &v[7]) < 4) {
        fail("/proc/stat");
    }
    CpuTimes times = {.idle = v[3] + v[4]};
    for (int i = 0; i < 8; ++i) {
        times.total += v[i];
    }
    return times;
}

Memory memory_of_system(void)
{
    char text[1024];
    read_text("/proc/meminfo", text, sizeof text);
    unsigned long long total = 0;
    unsigned long long available = 0;
    const char *total_line = strstr(text, "MemTotal:");
    const char *available_line = strstr(text, "MemAvailable:");
    if (!total_line || !available_line || sscanf(total_line, "MemTotal: %llu", &total) != 1
        || sscanf(available_line, "MemAvailable: %llu", &available) != 1) {
        fail("/proc/meminfo");
    }
    return (Memory){.total = total * 1024, .available = available * 1024};
}

int process_count(void)
{
    DIR *directory = opendir("/proc");
    if (!directory) {
        fail("/proc");
    }
    int count = 0;
    for (const struct dirent *entry; (entry = readdir(directory));) {
        if (entry->d_name[0] < '1' || entry->d_name[0] > '9') {
            continue;
        }
        // The threads of the kernel have no command line, and in Windows they are not processes.
        char path[300];
        char byte;
        snprintf(path, sizeof path, "/proc/%s/cmdline", entry->d_name);
        const int file = open(path, O_RDONLY | O_CLOEXEC);
        if (file >= 0) {
            count += read(file, &byte, 1) == 1;
            close(file);
        }
    }
    closedir(directory);
    return count;
}

double next_tick_of_hardware_clock(void)
{
    static const char path[] = "/sys/class/rtc/rtc0/since_epoch";
    if (access(path, R_OK) != 0) {
        return -1;
    }
    char text[64];
    read_text(path, text, sizeof text);
    const long long before = atoll(text);
    long long after = before;
    while (after == before) {
        const struct timespec moment = {.tv_nsec = 200000};
        nanosleep(&moment, NULL);
        read_text(path, text, sizeof text);
        after = atoll(text);
    }
    return (double)after;
}
