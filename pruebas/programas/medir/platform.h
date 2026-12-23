// SPDX-License-Identifier: GPL-3.0-or-later
// What the measuring programs need from the system. Each system does it its own way
// (platform_linux.c, platform_windows.c); what is measured, and how, is common code.
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// Time that never goes back, in nanoseconds. The same clock as time.monotonic_ns() of Python on
// Linux and time.perf_counter_ns() on Windows, so a parent can say when it started a program.
int64_t now_ns(void);

int cpu_count(void);
void run_on_cpu(int cpu);  // the calling thread stays on that CPU

typedef struct Thread Thread;
typedef void (*ThreadMain)(void *argument);
Thread *thread_start(ThreadMain main, void *argument);
void thread_join(Thread *thread);

typedef struct Semaphore Semaphore;
Semaphore *semaphore_new(void);
void semaphore_post(Semaphore *semaphore);
void semaphore_wait(Semaphore *semaphore);
void semaphore_free(Semaphore *semaphore);

// Sleeps until a moment of now_ns() with the finest timer that a normal program can use.
typedef struct Alarm Alarm;
Alarm *alarm_new(void);
void alarm_sleep_until(Alarm *alarm, int64_t moment);
void alarm_free(Alarm *alarm);

// Memory that comes from the kernel a page at a time, when it is touched.
void *pages_new(size_t size);
void pages_free(void *pages, size_t size);

void smallest_system_call(void);
void run_empty_process(void);  // this program with the argument "nothing", until it ends

// Two ends of a pipe or a TCP connection of this computer; each end reads and writes one byte.
typedef struct Channel Channel;
Channel *channel_new(bool tcp);
void channel_send(Channel *channel, int end, uint8_t byte);
uint8_t channel_receive(Channel *channel, int end);
void channel_free(Channel *channel);

// Files. Paths use "/" and are short. Every function stops the program if something fails.
#define PATH_SIZE 1024
void directory_make(const char *path);
void directory_remove(const char *path);
size_t directory_list(const char *path, uint64_t *bytes);  // files in it, and their sizes together
void file_write(const char *path, const void *data, size_t size);
void file_read(const char *path, void *data, size_t size);
void file_read_from_disk(const char *path, void *data, size_t size);  // not from the cache; 4096 aligned
void file_rename(const char *from, const char *to);
void file_remove(const char *path);
// Everything that has been written below a directory gets to the disk; `files` calls `visit` with
// the path of each of the files.
typedef void (*FileList)(void *context, void (*visit)(void *state, const char *path), void *state);
void flush_to_disk(const char *directory, FileList files, void *context);

// The whole system since it started: time of all the CPUs together, and the part they did nothing.
typedef struct {
    uint64_t total;
    uint64_t idle;
} CpuTimes;
CpuTimes cpu_times(void);

typedef struct {
    uint64_t total;
    uint64_t available;  // what a new program could ask for right now
} Memory;
Memory memory_of_system(void);
int process_count(void);

// The clock that goes on when the computer is off, in seconds; waits for its next tick.
// Returns a negative number if this system does not let a normal program see it.
double next_tick_of_hardware_clock(void);

_Noreturn void fail(const char *what);  // with the reason of the system
