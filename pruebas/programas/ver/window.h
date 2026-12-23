// SPDX-License-Identifier: GPL-3.0-or-later
// A window with no toolkit: window_wayland.c for LUCIUS and window_win32.c for Windows.
#pragma once

#include <stdbool.h>
#include <stdint.h>

#define VK_NO_PROTOTYPES
#ifdef _WIN32
#define VK_USE_PLATFORM_WIN32_KHR
#else
#define VK_USE_PLATFORM_WAYLAND_KHR
#endif
#include <vulkan/vulkan.h>

typedef struct Window Window;

_Noreturn void unavailable(const char *why);  // this system cannot do this test: status 3

// Size in the units of the desktop; 0 by 0 is the whole screen. The pixels are in window_size().
Window *window_new(const char *title, int width, int height);
void window_size(const Window *window, uint32_t *width, uint32_t *height);
double window_refresh_rate(const Window *window);  // of its screen, in Hz
void window_screen_size(const Window *window, uint32_t *width, uint32_t *height);  // in pixels
bool window_handle_events(Window *window);  // false once it has been closed

// Goes to and fro. On Wayland no program moves its own window: there it does nothing, and a script
// of KWin moves it (so/mover-ventana.js).
void window_move(Window *window, double seconds);

PFN_vkGetInstanceProcAddr window_load_vulkan(void);  // NULL if the system has no Vulkan
const char *window_surface_extension(void);
VkSurfaceKHR window_surface(Window *window, VkInstance instance, PFN_vkGetInstanceProcAddr get);

void window_free(Window *window);
