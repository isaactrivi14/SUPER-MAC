// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "window.h"

typedef struct Renderer Renderer;

typedef enum { LOOK_SCENE, LOOK_SMALL_SCENE, LOOK_TEXT } Look;

typedef struct {
    char gpu[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE];
    char driver[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE];
    const char *kind;     // of GPU
    const char *presents;  // how the frames get to the screen
    char vulkan[32];
} RendererInfo;

// capped: one frame for each refresh of the screen; if not, as many as it can.
Renderer *renderer_new(Window *window, Look look, bool capped);
RendererInfo renderer_info(const Renderer *renderer);
// Draws how it looks at that moment, and shows it. Returns the time (now_ns) when it could begin.
int64_t renderer_frame(Renderer *renderer, double seconds);
void renderer_free(Renderer *renderer);
