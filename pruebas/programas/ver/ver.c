// SPDX-License-Identifier: GPL-3.0-or-later
//
// Draws with Vulkan and measures the frames. The same code for LUCIUS and for Windows; the window is
// in window_wayland.c and window_win32.c.
//
//   ver info             the screen, the GPU and its driver, one "name value" a line
//   ver scene SECONDS    a 3D scene in the whole screen, as many frames as it can
//   ver window SECONDS   a window that moves, at the rate of the screen
//   ver text SECONDS     a window with text that goes up, at the rate of the screen
//   ver open             opens a window and ends when it has been seen, as when opening an app
//
// The first two seconds are not measured: the drivers prepare what they need in them.
#include "../medir/platform.h"
#include "draw.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SECOND INT64_C(1000000000)

void unavailable(const char *why)
{
    fprintf(stderr, "ERROR: %s\n", why);
    exit(3);
}

static int descending(const void *a, const void *b)
{
    const int64_t x = *(const int64_t *)a;
    const int64_t y = *(const int64_t *)b;
    return (x < y) - (x > y);
}

// Draws for some seconds and returns how long each frame took, in nanoseconds.
static int64_t *measure(Window *window, Look look, bool capped, double seconds, size_t *count)
{
    const int64_t warm = 2 * SECOND;
    const int64_t length = (int64_t)(seconds * SECOND);
    const size_t most = (size_t)(seconds * 5000) + 16;
    int64_t *times = calloc(most, sizeof *times);
    if (!times) {
        fail("calloc");
    }
    Renderer *renderer = renderer_new(window, look, capped);
    const RendererInfo info = renderer_info(renderer);
    printf("# %s, %s\n", info.gpu, info.presents);
    fflush(stdout);
    const int64_t start = now_ns();
    int64_t now = start;
    size_t taken = 0;
    while (now - start < warm + length && taken < most) {
        if (!window_handle_events(window)) {
            fail("the window has been closed");
        }
        const double moment = (double)(now - start) / SECOND;
        if (look == LOOK_SMALL_SCENE) {
            window_move(window, moment);
        }
        now = renderer_frame(renderer, moment);
        if (now - start >= warm) {
            times[taken++] = now;
        }
    }
    if (taken < 2) {
        fail("not even two frames");
    }
    for (size_t i = 0; i + 1 < taken; ++i) {
        times[i] = times[i + 1] - times[i];
    }
    *count = taken - 1;
    renderer_free(renderer);
    return times;
}

static double frames_per_second(const int64_t *intervals, size_t count)
{
    int64_t sum = 0;
    for (size_t i = 0; i < count; ++i) {
        sum += intervals[i];
    }
    return (double)count * SECOND / (double)sum;
}

static void measure_scene(double seconds)
{
    Window *window = window_new("LUCIUS Pruebas", 0, 0);
    size_t count;
    int64_t *intervals = measure(window, LOOK_SCENE, false, seconds, &count);
    printf("graficos_fps %.6g\n", frames_per_second(intervals, count));
    qsort(intervals, count, sizeof *intervals, descending);
    printf("graficos_1_bajo %.6g\n", frames_per_second(intervals, (count + 99) / 100));
    free(intervals);
    window_free(window);
}

static void measure_pace(const char *name, Look look, int width, int height, double seconds)
{
    Window *window = window_new("LUCIUS Pruebas", width, height);
    const double refresh = window_refresh_rate(window);
    size_t count;
    int64_t *intervals = measure(window, look, true, seconds, &count);
    const double fps = frames_per_second(intervals, count);
    printf("%s_fps %.6g\n", name, fps);
    // Of the refreshes of the screen in that time, the part that got its new frame when it was due.
    if (refresh > 0) {
        const double period = SECOND / refresh;
        size_t on_time = 0;
        for (size_t i = 0; i < count; ++i) {
            on_time += (double)intervals[i] <= 1.5 * period;
        }
        const double refreshes = fmax((double)count, (double)count / fps * refresh);
        printf("%s_a_tiempo %.6g\n", name, 100 * (double)on_time / refreshes);
    }
    free(intervals);
    window_free(window);
}

static void open_as_an_app(void)
{
    Window *window = window_new("LUCIUS Pruebas", 640, 400);
    Renderer *renderer = renderer_new(window, LOOK_SMALL_SCENE, true);
    // With one frame for each refresh, the fourth cannot begin until the first has been seen.
    for (int i = 0; i < 4; ++i) {
        window_handle_events(window);
        renderer_frame(renderer, 0);
    }
    printf("abierta %lld\n", (long long)now_ns());
    renderer_free(renderer);
    window_free(window);
}

static void say_info(void)
{
    Window *window = window_new("LUCIUS Pruebas", 640, 400);
    Renderer *renderer = renderer_new(window, LOOK_SMALL_SCENE, false);
    const RendererInfo info = renderer_info(renderer);
    uint32_t width;
    uint32_t height;
    window_screen_size(window, &width, &height);
    printf("pantalla %ux%u\nrefresco %.3f\ngpu %s\ngpu_tipo %s\ngpu_controlador %s\nvulkan %s\ncuadros %s\n", width, height,
           window_refresh_rate(window), info.gpu, info.kind, info.driver, info.vulkan, info.presents);
    renderer_free(renderer);
    window_free(window);
}

int main(int count, char **arguments)
{
    const char *order = count > 1 ? arguments[1] : "";
    const double seconds = count == 3 ? strtod(arguments[2], NULL) : 0;
    if (count == 2 && strcmp(order, "info") == 0) {
        say_info();
    } else if (count == 2 && strcmp(order, "open") == 0) {
        open_as_an_app();
    } else if (strcmp(order, "scene") == 0 && seconds > 0) {
        measure_scene(seconds);
    } else if (strcmp(order, "window") == 0 && seconds > 0) {
        measure_pace("ventana", LOOK_SMALL_SCENE, 640, 400, seconds);
    } else if (strcmp(order, "text") == 0 && seconds > 0) {
        measure_pace("texto", LOOK_TEXT, 1200, 640, seconds);
    } else {
        fprintf(stderr, "Usage: ver info | open | scene SECONDS | window SECONDS | text SECONDS\n");
        return 2;
    }
    return 0;
}
