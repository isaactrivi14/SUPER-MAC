// SPDX-License-Identifier: GPL-3.0-or-later
//
// Measures the computer and the system from an ordinary program. The same code for LUCIUS and for
// Windows; what each system does its own way is in platform_*.c.
//
//   medir frequency SECONDS             real frequency with every CPU busy
//   medir memory                        bandwidth (as STREAM does) and latency
//   medir kernel                        system call, context switch, thread, process, page fault,
//                                       pipe and local TCP
//   medir files DIRECTORY COUNT         creates, lists, reads, renames and removes files of 4 KB
//   medir idle SECONDS                  memory, CPU and processes in use
//   medir wait PERCENT SECONDS LIMIT    until the CPU stays below PERCENT that long; status 3 if never
//   medir clock SECONDS                 the clock of the system against the one of the hardware
//   medir load SECONDS SLICE            every CPU busy and a thread that wakes up each millisecond
//
// Writes one "metric value" a line. Lines that begin with "#" only say that it goes on.
#include "platform.h"

#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SECOND INT64_C(1000000000)
#define MAX_CPUS 256

static void say(const char *metric, double value)
{
    printf("%s %.6g\n", metric, value);
    fflush(stdout);
}

static int ascending(const void *a, const void *b)
{
    const double x = *(const double *)a;
    const double y = *(const double *)b;
    return (x > y) - (x < y);
}

static double median(double *values, int count)
{
    qsort(values, (size_t)count, sizeof *values, ascending);
    return count % 2 ? values[count / 2] : (values[count / 2 - 1] + values[count / 2]) / 2;
}

static uint64_t next_random(uint64_t *state)
{
    uint64_t x = *state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *state = x;
    return x * UINT64_C(0x2545F4914F6CDD1D);
}

static double number(const char *text)
{
    char *end = NULL;
    const double value = strtod(text, &end);
    if (end == text || *end != '\0' || value <= 0) {
        fprintf(stderr, "ERROR: not a number: %s\n", text);
        exit(2);
    }
    return value;
}

// ------------------------------------------------------------------ frequency

typedef struct {
    int cpu;
    int64_t until;
    double megahertz;
} Spinner;

static void spin(void *argument)
{
    Spinner *self = argument;
    run_on_cpu(self->cpu);
    // A multiplication that needs the one before takes three cycles in every processor since 2008.
    const int64_t rounds = 1000000;
    uint64_t value = 3;
    int64_t cycles = 0;
    const int64_t start = now_ns();
    int64_t end = start;
    while (end < self->until) {
        for (int64_t i = 0; i < rounds; ++i) {
            __asm__ volatile("imul %0, %0\n imul %0, %0\n imul %0, %0\n imul %0, %0\n imul %0, %0\n"
                             "imul %0, %0\n imul %0, %0\n imul %0, %0\n imul %0, %0\n imul %0, %0\n"
                             : "+r"(value) : : "cc");
        }
        cycles += rounds * 10 * 3;
        end = now_ns();
    }
    self->megahertz = (double)cycles * 1000 / (double)(end - start);
}

static void measure_frequency(double seconds)
{
    const int cpus = cpu_count() < MAX_CPUS ? cpu_count() : MAX_CPUS;
    Spinner spinners[MAX_CPUS];
    Thread *threads[MAX_CPUS];
    const int64_t until = now_ns() + (int64_t)(seconds * SECOND);
    for (int i = 0; i < cpus; ++i) {
        spinners[i] = (Spinner){.cpu = i, .until = until};
        threads[i] = thread_start(spin, &spinners[i]);
    }
    double sum = 0;
    double least = INFINITY;
    for (int i = 0; i < cpus; ++i) {
        thread_join(threads[i]);
        sum += spinners[i].megahertz;
        least = fmin(least, spinners[i].megahertz);
    }
    say("frecuencia_media", sum / cpus);
    say("frecuencia_minima", least);
}

// --------------------------------------------------------------------- memory

enum { COPY, TRIAD, STOP };

typedef struct {
    int cpu;
    size_t count;
    double *a;
    double *b;
    double *c;
    int order;
    Semaphore *go;
    Semaphore *done;
} Mover;

static void move_memory(void *argument)
{
    Mover *self = argument;
    run_on_cpu(self->cpu);
    for (size_t i = 0; i < self->count; ++i) {
        self->a[i] = 1;
        self->b[i] = 2;
        self->c[i] = 0;
    }
    semaphore_post(self->done);
    for (;;) {
        semaphore_wait(self->go);
        double *restrict a = self->a;
        const double *restrict b = self->b;
        const double *restrict c = self->c;
        if (self->order == STOP) {
            return;
        }
        if (self->order == COPY) {
            for (size_t i = 0; i < self->count; ++i) {
                a[i] = b[i];
            }
        } else {
            for (size_t i = 0; i < self->count; ++i) {
                a[i] = b[i] + 3.0 * c[i];
            }
        }
        semaphore_post(self->done);
    }
}

static void measure_bandwidth(void)
{
    const int cpus = cpu_count() < MAX_CPUS ? cpu_count() : MAX_CPUS;
    const size_t count = ((size_t)128 << 20) / sizeof(double) / (size_t)cpus;  // 128 MB for each of the three
    const size_t bytes = count * sizeof(double);
    Mover movers[MAX_CPUS];
    Thread *threads[MAX_CPUS];
    for (int i = 0; i < cpus; ++i) {
        movers[i] = (Mover){.cpu = i, .count = count, .a = pages_new(bytes), .b = pages_new(bytes), .c = pages_new(bytes),
                            .go = semaphore_new(), .done = semaphore_new()};
        threads[i] = thread_start(move_memory, &movers[i]);
    }
    for (int i = 0; i < cpus; ++i) {
        semaphore_wait(movers[i].done);
    }
    enum { TIMES = 15 };
    for (int order = COPY; order <= TRIAD; ++order) {
        double rates[TIMES];
        const double moved = (double)(bytes * (size_t)cpus * (order == COPY ? 2 : 3));
        for (int time = 0; time < TIMES; ++time) {
            const int64_t start = now_ns();
            for (int i = 0; i < cpus; ++i) {
                movers[i].order = order;
                semaphore_post(movers[i].go);
            }
            for (int i = 0; i < cpus; ++i) {
                semaphore_wait(movers[i].done);
            }
            rates[time] = moved / (double)(now_ns() - start);
        }
        say(order == COPY ? "memoria_copia" : "memoria_triad", median(rates, TIMES));
    }
    for (int i = 0; i < cpus; ++i) {
        movers[i].order = STOP;
        semaphore_post(movers[i].go);
        thread_join(threads[i]);
        pages_free(movers[i].a, bytes);
        pages_free(movers[i].b, bytes);
        pages_free(movers[i].c, bytes);
        semaphore_free(movers[i].go);
        semaphore_free(movers[i].done);
    }
}

typedef struct Line {
    struct Line *next;
    char rest[64 - sizeof(void *)];
} Line;

static void measure_latency(void)
{
    // One walk through every line of 256 MB, in an order that the processor cannot guess.
    const size_t size = (size_t)256 << 20;
    const size_t count = size / sizeof(Line);
    Line *lines = pages_new(size);
    for (size_t i = 0; i < count; ++i) {
        lines[i].next = &lines[i];
    }
    uint64_t random = 20261223;
    for (size_t i = count - 1; i > 0; --i) {
        const size_t other = next_random(&random) % i;
        Line *next = lines[i].next;
        lines[i].next = lines[other].next;
        lines[other].next = next;
    }
    const Line *line = lines;
    int64_t steps = 0;
    const int64_t start = now_ns();
    int64_t end = start;
    while (end - start < 2 * SECOND) {
        for (int i = 0; i < 1000000; ++i) {
            line = line->next;
        }
        steps += 1000000;
        end = now_ns();
    }
    if (!line) {
        fail("the walk");  // the compiler has to believe that it matters
    }
    say("memoria_latencia", (double)(end - start) / (double)steps);
    pages_free(lines, size);
}

// --------------------------------------------------------------------- kernel

typedef void (*Work)(void *state, int64_t times);

static double microseconds_each(Work work, void *state)
{
    const int64_t enough = SECOND / 40;
    int64_t times = 1;
    for (;;) {
        const int64_t start = now_ns();
        work(state, times);
        const int64_t taken = now_ns() - start;
        if (taken >= enough) {
            break;
        }
        times = taken < enough / 20 ? times * 10 : times * enough / taken + times / 10 + 1;
    }
    enum { BATCHES = 25 };
    double each[BATCHES];
    for (int i = 0; i < BATCHES; ++i) {
        const int64_t start = now_ns();
        work(state, times);
        each[i] = (double)(now_ns() - start) / 1000 / (double)times;
    }
    return median(each, BATCHES);
}

static void call_system(void *state, int64_t times)
{
    (void)state;
    while (times-- > 0) {
        smallest_system_call();
    }
}

typedef struct {
    Semaphore *there;
    Semaphore *back;
    bool stop;
} Partner;

static void answer_on_the_same_cpu(void *argument)
{
    Partner *self = argument;
    run_on_cpu(0);
    for (;;) {
        semaphore_wait(self->there);
        if (self->stop) {
            return;
        }
        semaphore_post(self->back);
    }
}

static void switch_context(void *state, int64_t times)
{
    Partner *partner = state;
    while (times-- > 0) {
        semaphore_post(partner->there);
        semaphore_wait(partner->back);
    }
}

static void do_nothing(void *argument)
{
    (void)argument;
}

static void create_thread(void *state, int64_t times)
{
    (void)state;
    while (times-- > 0) {
        thread_join(thread_start(do_nothing, NULL));
    }
}

static void create_process(void *state, int64_t times)
{
    (void)state;
    while (times-- > 0) {
        run_empty_process();
    }
}

static void touch_pages(void *state, int64_t times)
{
    (void)state;
    const int64_t most = 16384;  // 64 MB
    while (times > 0) {
        const int64_t count = times < most ? times : most;
        volatile char *pages = pages_new((size_t)count * 4096);
        for (int64_t i = 0; i < count; ++i) {
            pages[i * 4096] = 1;
        }
        pages_free((void *)pages, (size_t)count * 4096);
        times -= count;
    }
}

enum { AGAIN = 1, ENOUGH = 0 };

static void echo(void *argument)
{
    Channel *channel = argument;
    while (channel_receive(channel, 1) == AGAIN) {
        channel_send(channel, 1, AGAIN);
    }
}

static void go_and_come(void *state, int64_t times)
{
    Channel *channel = state;
    while (times-- > 0) {
        channel_send(channel, 0, AGAIN);
        channel_receive(channel, 0);
    }
}

static double measure_channel(bool tcp)
{
    Channel *channel = channel_new(tcp);
    Thread *other = thread_start(echo, channel);
    const double result = microseconds_each(go_and_come, channel);
    channel_send(channel, 0, ENOUGH);
    thread_join(other);
    channel_free(channel);
    return result;
}

static void switch_on_one_cpu(void *result)
{
    Partner partner = {.there = semaphore_new(), .back = semaphore_new()};
    run_on_cpu(0);
    Thread *other = thread_start(answer_on_the_same_cpu, &partner);
    *(double *)result = microseconds_each(switch_context, &partner) / 2;  // there and back
    partner.stop = true;
    semaphore_post(partner.there);
    thread_join(other);
    semaphore_free(partner.there);
    semaphore_free(partner.back);
}

static void measure_kernel(void)
{
    say("llamada", microseconds_each(call_system, NULL));
    double switched = 0;
    thread_join(thread_start(switch_on_one_cpu, &switched));
    say("cambio_contexto", switched);
    say("crear_hilo", microseconds_each(create_thread, NULL));
    say("crear_proceso", microseconds_each(create_process, NULL));
    say("fallo_pagina", microseconds_each(touch_pages, NULL));
    say("tuberia", measure_channel(false));
    say("tcp_local", measure_channel(true));
}

// ---------------------------------------------------------------------- files

enum { FILE_SIZE = 4096, FILES_EACH = 200 };

typedef struct {
    const char *root;
    int count;
} Tree;

static void path_of(char *path, const Tree *tree, char letter, int index)
{
    snprintf(path, PATH_SIZE, "%s/d%03d/%c%05d.dat", tree->root, index / FILES_EACH, letter, index);
}

static void every_file(void *context, void (*visit)(void *state, const char *path), void *state)
{
    const Tree *tree = context;
    char path[PATH_SIZE];
    for (int i = 0; i < tree->count; ++i) {
        path_of(path, tree, 'f', i);
        visit(state, path);
    }
}

// Bytes that cannot be compressed, different in each file.
static void contents_of(uint64_t *data, int index)
{
    uint64_t random = UINT64_C(0x9E3779B97F4A7C15) * (uint64_t)(index + 1);
    for (size_t i = 0; i < FILE_SIZE / sizeof *data; ++i) {
        data[i] = next_random(&random);
    }
}

static void check_contents(const uint64_t *data, int index)
{
    uint64_t expected[FILE_SIZE / sizeof(uint64_t)];
    contents_of(expected, index);
    if (memcmp(data, expected, FILE_SIZE) != 0) {
        fprintf(stderr, "ERROR: the file %d does not have what was written\n", index);
        exit(1);
    }
}

static void say_rate(const char *metric, int count, int64_t start)
{
    say(metric, (double)count * SECOND / (double)(now_ns() - start));
}

static void measure_files(const char *root, int count)
{
    Tree tree = {.root = root, .count = count};
    const int directories = (count + FILES_EACH - 1) / FILES_EACH;
    char path[PATH_SIZE];
    char other[PATH_SIZE];
    uint64_t *data = pages_new(FILE_SIZE);  // aligned, as reading without the cache needs

    directory_make(root);
    int64_t start = now_ns();
    int64_t making = 0;
    for (int i = 0; i < directories; ++i) {
        snprintf(path, sizeof path, "%s/d%03d", root, i);
        directory_make(path);
    }
    for (int i = 0; i < count; ++i) {
        const int64_t before = now_ns();
        contents_of(data, i);
        making += now_ns() - before;
        path_of(path, &tree, 'f', i);
        file_write(path, data, FILE_SIZE);
    }
    flush_to_disk(root, every_file, &tree);
    say_rate("archivos_crear", count, start + making);

    start = now_ns();
    size_t found = 0;
    uint64_t bytes = 0;
    for (int i = 0; i < directories; ++i) {
        snprintf(path, sizeof path, "%s/d%03d", root, i);
        found += directory_list(path, &bytes);
    }
    say_rate("archivos_listar", count, start);
    if (found != (size_t)count || bytes != (uint64_t)count * FILE_SIZE) {
        fprintf(stderr, "ERROR: %zu files of %" PRIu64 " bytes together\n", found, bytes);
        exit(1);
    }

    start = now_ns();
    for (int i = 0; i < count; ++i) {
        path_of(path, &tree, 'f', i);
        file_read(path, data, FILE_SIZE);
    }
    say_rate("archivos_leer", count, start);

    // Out of the time: what is on the disk is what was written.
    for (int i = 0; i < count; ++i) {
        path_of(path, &tree, 'f', i);
        file_read_from_disk(path, data, FILE_SIZE);
        check_contents(data, i);
    }
    printf("# %d files are right on the disk\n", count);

    start = now_ns();
    for (int i = 0; i < count; ++i) {
        path_of(path, &tree, 'f', i);
        path_of(other, &tree, 'g', i);
        file_rename(path, other);
    }
    flush_to_disk(root, NULL, NULL);
    say_rate("archivos_renombrar", count, start);

    start = now_ns();
    for (int i = 0; i < count; ++i) {
        path_of(path, &tree, 'g', i);
        file_remove(path);
    }
    for (int i = 0; i < directories; ++i) {
        snprintf(path, sizeof path, "%s/d%03d", root, i);
        directory_remove(path);
    }
    flush_to_disk(root, NULL, NULL);
    say_rate("archivos_borrar", count, start);
    directory_remove(root);
    pages_free(data, FILE_SIZE);
}

// ----------------------------------------------------------------------- idle

static void sleep_seconds(double seconds)
{
    Alarm *alarm = alarm_new();
    alarm_sleep_until(alarm, now_ns() + (int64_t)(seconds * SECOND));
    alarm_free(alarm);
}

static double busy_percent(CpuTimes before, CpuTimes after)
{
    const uint64_t total = after.total - before.total;
    return total == 0 ? 0 : 100.0 * (1 - (double)(after.idle - before.idle) / (double)total);
}

static void measure_idle(double seconds)
{
    const int samples = seconds < 2 ? 2 : (int)seconds;
    double *used = calloc((size_t)samples, sizeof *used);
    if (!used) {
        fail("calloc");
    }
    const CpuTimes before = cpu_times();
    for (int i = 0; i < samples; ++i) {
        sleep_seconds(seconds / samples);
        const Memory memory = memory_of_system();
        used[i] = (double)(memory.total - memory.available) / (1 << 20);
    }
    say("cpu_reposo", busy_percent(before, cpu_times()));
    say("ram_usada", median(used, samples));
    say("procesos", process_count());
    free(used);
}

static int wait_for_quiet(double percent, double seconds, double limit)
{
    enum { STEPS = 5 };  // looks each fifth of the time that it has to be quiet
    CpuTimes past[STEPS + 1];
    int64_t moments[STEPS + 1];
    const int64_t start = now_ns();
    for (int i = 0;; ++i) {
        const int here = i % (STEPS + 1);
        past[here] = cpu_times();
        moments[here] = now_ns();
        if (i >= STEPS) {
            const int before = (i + 1) % (STEPS + 1);
            if (busy_percent(past[before], past[here]) < percent) {
                printf("tranquilo_desde %" PRId64 "\n", moments[before]);
                return 0;
            }
        }
        if (now_ns() - start > (int64_t)(limit * SECOND)) {
            fprintf(stderr, "ERROR: the CPU has not been below %g %% in %g s\n", percent, limit);
            return 3;
        }
        if (i % 50 == 49) {
            printf("# waiting\n");
            fflush(stdout);
        }
        sleep_seconds(seconds / STEPS);
    }
}

static int compare_clocks(double seconds)
{
    const double first = next_tick_of_hardware_clock();
    if (first < 0) {
        fprintf(stderr, "ERROR: there is no hardware clock to look at\n");
        return 3;
    }
    const int64_t start = now_ns();
    sleep_seconds(seconds - 0.5);
    const double last = next_tick_of_hardware_clock();
    const int64_t end = now_ns();
    const double expected = last - first;
    say("reloj_desvio", 100 * ((double)(end - start) / SECOND - expected) / expected);
    return 0;
}

// ----------------------------------------------------------------------- load

typedef struct {
    int64_t start;
    int64_t slice;
    int slices;
    double *units;  // of work, in each slice
} Worker;

static volatile double sink;

static void keep_busy(void *argument)
{
    Worker *self = argument;
    // Whole numbers, fractions and memory of the second level of cache, as most programs.
    enum { WORDS = 32768 };
    uint64_t *words = pages_new(WORDS * sizeof *words);
    uint64_t random = 88172645463325252;
    double fraction = 1;
    for (;;) {
        for (int i = 0; i < WORDS; ++i) {
            const uint64_t value = next_random(&random);
            words[value % WORDS] += value;
            fraction = fraction * 0.999999 + (double)(words[i] >> 40);
        }
        const int64_t slice = (now_ns() - self->start) / self->slice;
        if (slice >= self->slices) {
            break;
        }
        self->units[slice] += 1;
    }
    sink = fraction;
    pages_free(words, WORDS * sizeof *words);
}

enum { LATE_BINS = 200000 };  // of a microsecond

typedef struct {
    int64_t until;
    int64_t count;
    int64_t most;
    int64_t *late;
} Probe;

static void wake_each_millisecond(void *argument)
{
    Probe *self = argument;
    const int64_t period = SECOND / 1000;
    Alarm *alarm = alarm_new();
    int64_t moment = now_ns() + period;
    while (moment < self->until) {
        alarm_sleep_until(alarm, moment);
        const int64_t now = now_ns();
        const int64_t late = now > moment ? (now - moment) / 1000 : 0;
        ++self->late[late < LATE_BINS ? late : LATE_BINS - 1];
        ++self->count;
        self->most = late > self->most ? late : self->most;
        moment += period;
        if (moment <= now) {
            moment = now + period;
        }
    }
    alarm_free(alarm);
}

static double late_percentile(const Probe *probe, double part)
{
    const int64_t wanted = (int64_t)ceil((double)probe->count * part);
    int64_t seen = 0;
    for (int i = 0; i < LATE_BINS; ++i) {
        seen += probe->late[i];
        if (seen >= wanted) {
            return i;
        }
    }
    return (double)probe->most;
}

static void measure_load(double seconds, double slice)
{
    const int cpus = cpu_count() < MAX_CPUS ? cpu_count() : MAX_CPUS;
    const int slices = (int)(seconds / slice + 0.5);
    if (slices < 2) {
        fprintf(stderr, "ERROR: at least two slices\n");
        exit(2);
    }
    Worker workers[MAX_CPUS];
    Thread *threads[MAX_CPUS];
    const int64_t start = now_ns();
    for (int i = 0; i < cpus; ++i) {
        workers[i] = (Worker){.start = start, .slice = (int64_t)(slice * SECOND), .slices = slices,
                              .units = calloc((size_t)slices, sizeof(double))};
        if (!workers[i].units) {
            fail("calloc");
        }
        threads[i] = thread_start(keep_busy, &workers[i]);
    }
    Probe probe = {.until = start + (int64_t)(slice * slices * SECOND), .late = calloc(LATE_BINS, sizeof(int64_t))};
    if (!probe.late) {
        fail("calloc");
    }
    Thread *watcher = thread_start(wake_each_millisecond, &probe);

    double first = 0;
    double last = 0;
    for (int part = 0; part < slices; ++part) {
        const int64_t end = start + (int64_t)(slice * (part + 1) * SECOND) + SECOND / 5;
        while (now_ns() < end) {
            sleep_seconds((double)(end - now_ns()) / SECOND + 0.001);
        }
        double units = 0;
        for (int i = 0; i < cpus; ++i) {
            units += workers[i].units[part];
        }
        printf("# slice %d of %d: %.0f units\n", part + 1, slices, units);
        fflush(stdout);
        first = part == 0 ? units : first;
        last = units;
    }
    for (int i = 0; i < cpus; ++i) {
        thread_join(threads[i]);
        free(workers[i].units);
    }
    thread_join(watcher);
    say("retraso_p50", late_percentile(&probe, 0.5));
    say("retraso_p99", late_percentile(&probe, 0.99));
    say("retraso_p999", late_percentile(&probe, 0.999));
    say("retraso_maximo", (double)probe.most);
    say("rendimiento_final", 100 * last / first);
    free(probe.late);
}

int main(int count, char **arguments)
{
    const char *order = count > 1 ? arguments[1] : "";
    if (count == 2 && strcmp(order, "nothing") == 0) {
        return 0;
    }
    if (count == 3 && strcmp(order, "frequency") == 0) {
        measure_frequency(number(arguments[2]));
    } else if (count == 2 && strcmp(order, "memory") == 0) {
        measure_bandwidth();
        measure_latency();
    } else if (count == 2 && strcmp(order, "kernel") == 0) {
        measure_kernel();
    } else if (count == 4 && strcmp(order, "files") == 0) {
        measure_files(arguments[2], (int)number(arguments[3]));
    } else if (count == 3 && strcmp(order, "idle") == 0) {
        measure_idle(number(arguments[2]));
    } else if (count == 5 && strcmp(order, "wait") == 0) {
        return wait_for_quiet(number(arguments[2]), number(arguments[3]), number(arguments[4]));
    } else if (count == 3 && strcmp(order, "clock") == 0) {
        return compare_clocks(number(arguments[2]));
    } else if (count == 4 && strcmp(order, "load") == 0) {
        measure_load(number(arguments[2]), number(arguments[3]));
    } else {
        fprintf(stderr, "Usage: medir frequency SECONDS | memory | kernel | files DIRECTORY COUNT | idle SECONDS |\n"
                        "             wait PERCENT SECONDS LIMIT | clock SECONDS | load SECONDS SLICE\n");
        return 2;
    }
    return 0;
}
