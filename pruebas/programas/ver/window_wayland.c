// SPDX-License-Identifier: GPL-3.0-or-later
#include "window.h"

#include "../medir/platform.h"
#include "fractional-scale-v1.h"
#include "viewporter.h"
#include "xdg-decoration-unstable-v1.h"
#include "xdg-shell.h"

#include <dlfcn.h>
#include <poll.h>
#include <stdlib.h>
#include <string.h>
#include <wayland-client.h>

struct Window {
    struct wl_display *display;
    struct wl_registry *registry;
    struct wl_compositor *compositor;
    struct wl_output *output;
    struct wl_surface *surface;
    struct xdg_wm_base *shell;
    struct xdg_surface *shell_surface;
    struct xdg_toplevel *toplevel;
    struct zxdg_decoration_manager_v1 *decorations;
    struct wp_viewporter *viewporter;
    struct wp_viewport *viewport;
    struct wp_fractional_scale_manager_v1 *scales;
    int width;  // in the units of the desktop
    int height;
    uint32_t scale;  // in 120ths
    int32_t refresh;  // in thousandths of Hz
    int32_t screen_width;
    int32_t screen_height;
    bool configured;
    bool closed;
};

static void output_mode(void *data, struct wl_output *output, uint32_t flags, int32_t width, int32_t height, int32_t refresh)
{
    (void)output;
    Window *window = data;
    if (flags & WL_OUTPUT_MODE_CURRENT) {
        window->refresh = refresh;
        window->screen_width = width;
        window->screen_height = height;
    }
}

static void output_geometry(void *data, struct wl_output *output, int32_t x, int32_t y, int32_t width, int32_t height,
                            int32_t subpixel, const char *make, const char *model, int32_t transform)
{
    (void)data, (void)output, (void)x, (void)y, (void)width, (void)height, (void)subpixel, (void)make, (void)model;
    (void)transform;
}

static void output_done(void *data, struct wl_output *output)
{
    (void)data, (void)output;
}

static void output_scale(void *data, struct wl_output *output, int32_t factor)
{
    (void)data, (void)output, (void)factor;
}

static const struct wl_output_listener output_listener = {
    .geometry = output_geometry, .mode = output_mode, .done = output_done, .scale = output_scale};

static void shell_ping(void *data, struct xdg_wm_base *shell, uint32_t serial)
{
    (void)data;
    xdg_wm_base_pong(shell, serial);
}

static const struct xdg_wm_base_listener shell_listener = {.ping = shell_ping};

static void registry_global(void *data, struct wl_registry *registry, uint32_t name, const char *interface, uint32_t version)
{
    Window *window = data;
    (void)version;
    if (strcmp(interface, wl_compositor_interface.name) == 0) {
        window->compositor = wl_registry_bind(registry, name, &wl_compositor_interface, 4);
    } else if (strcmp(interface, wl_output_interface.name) == 0 && !window->output) {
        window->output = wl_registry_bind(registry, name, &wl_output_interface, 2);
        wl_output_add_listener(window->output, &output_listener, window);
    } else if (strcmp(interface, xdg_wm_base_interface.name) == 0) {
        window->shell = wl_registry_bind(registry, name, &xdg_wm_base_interface, 1);
        xdg_wm_base_add_listener(window->shell, &shell_listener, window);
    } else if (strcmp(interface, zxdg_decoration_manager_v1_interface.name) == 0) {
        window->decorations = wl_registry_bind(registry, name, &zxdg_decoration_manager_v1_interface, 1);
    } else if (strcmp(interface, wp_viewporter_interface.name) == 0) {
        window->viewporter = wl_registry_bind(registry, name, &wp_viewporter_interface, 1);
    } else if (strcmp(interface, wp_fractional_scale_manager_v1_interface.name) == 0) {
        window->scales = wl_registry_bind(registry, name, &wp_fractional_scale_manager_v1_interface, 1);
    }
}

static void registry_global_remove(void *data, struct wl_registry *registry, uint32_t name)
{
    (void)data, (void)registry, (void)name;
}

static const struct wl_registry_listener registry_listener = {.global = registry_global, .global_remove = registry_global_remove};

static void toplevel_configure(void *data, struct xdg_toplevel *toplevel, int32_t width, int32_t height, struct wl_array *states)
{
    (void)toplevel, (void)states;
    Window *window = data;
    // The size is decided once: a window that changes while it is measured would not be the same test.
    if (width > 0 && height > 0 && !window->configured) {
        window->width = width;
        window->height = height;
    }
}

static void toplevel_close(void *data, struct xdg_toplevel *toplevel)
{
    (void)toplevel;
    ((Window *)data)->closed = true;
}

static const struct xdg_toplevel_listener toplevel_listener = {.configure = toplevel_configure, .close = toplevel_close};

static void surface_configure(void *data, struct xdg_surface *surface, uint32_t serial)
{
    ((Window *)data)->configured = true;
    xdg_surface_ack_configure(surface, serial);
}

static const struct xdg_surface_listener surface_listener = {.configure = surface_configure};

static void preferred_scale(void *data, struct wp_fractional_scale_v1 *object, uint32_t scale)
{
    (void)object;
    ((Window *)data)->scale = scale;
}

static const struct wp_fractional_scale_v1_listener scale_listener = {.preferred_scale = preferred_scale};

Window *window_new(const char *title, int width, int height)
{
    Window *window = calloc(1, sizeof *window);
    if (!window) {
        fail("calloc");
    }
    window->width = width;
    window->height = height;
    window->scale = 120;
    window->display = wl_display_connect(NULL);
    if (!window->display) {
        unavailable("there is no Wayland desktop to open a window in");
    }
    window->registry = wl_display_get_registry(window->display);
    wl_registry_add_listener(window->registry, &registry_listener, window);
    wl_display_roundtrip(window->display);
    if (!window->compositor || !window->shell || !window->output) {
        unavailable("the desktop does not have normal windows");
    }
    window->surface = wl_compositor_create_surface(window->compositor);
    if (window->scales && window->viewporter) {
        wp_fractional_scale_v1_add_listener(
            wp_fractional_scale_manager_v1_get_fractional_scale(window->scales, window->surface), &scale_listener, window);
        window->viewport = wp_viewporter_get_viewport(window->viewporter, window->surface);
    }
    window->shell_surface = xdg_wm_base_get_xdg_surface(window->shell, window->surface);
    xdg_surface_add_listener(window->shell_surface, &surface_listener, window);
    window->toplevel = xdg_surface_get_toplevel(window->shell_surface);
    xdg_toplevel_add_listener(window->toplevel, &toplevel_listener, window);
    xdg_toplevel_set_title(window->toplevel, title);
    xdg_toplevel_set_app_id(window->toplevel, "io.github.isaactrivi14.pruebas");
    if (width == 0) {
        xdg_toplevel_set_fullscreen(window->toplevel, NULL);
    } else {
        xdg_toplevel_set_min_size(window->toplevel, width, height);
        xdg_toplevel_set_max_size(window->toplevel, width, height);
        if (window->decorations) {
            zxdg_toplevel_decoration_v1_set_mode(
                zxdg_decoration_manager_v1_get_toplevel_decoration(window->decorations, window->toplevel),
                ZXDG_TOPLEVEL_DECORATION_V1_MODE_SERVER_SIDE);
        }
    }
    wl_surface_commit(window->surface);
    while (!window->configured && wl_display_dispatch(window->display) >= 0) {
    }
    wl_display_roundtrip(window->display);  // the scale, if it came later
    if (!window->configured || window->width <= 0) {
        fail("the desktop did not say the size of the window");
    }
    if (window->viewport) {
        wp_viewport_set_destination(window->viewport, window->width, window->height);
    }
    return window;
}

void window_size(const Window *window, uint32_t *width, uint32_t *height)
{
    *width = ((uint32_t)window->width * window->scale + 60) / 120;
    *height = ((uint32_t)window->height * window->scale + 60) / 120;
}

double window_refresh_rate(const Window *window)
{
    return window->refresh / 1000.0;
}

void window_screen_size(const Window *window, uint32_t *width, uint32_t *height)
{
    *width = (uint32_t)window->screen_width;
    *height = (uint32_t)window->screen_height;
}

bool window_handle_events(Window *window)
{
    while (wl_display_prepare_read(window->display) != 0) {
        wl_display_dispatch_pending(window->display);
    }
    wl_display_flush(window->display);
    struct pollfd connection = {.fd = wl_display_get_fd(window->display), .events = POLLIN};
    if (poll(&connection, 1, 0) > 0) {
        wl_display_read_events(window->display);
    } else {
        wl_display_cancel_read(window->display);
    }
    if (wl_display_dispatch_pending(window->display) < 0) {
        fail("the connection with the desktop");
    }
    return !window->closed;
}

void window_move(Window *window, double seconds)
{
    (void)window, (void)seconds;
}

PFN_vkGetInstanceProcAddr window_load_vulkan(void)
{
    void *library = dlopen("libvulkan.so.1", RTLD_NOW | RTLD_LOCAL);
    PFN_vkGetInstanceProcAddr get = NULL;
    if (library) {
        void *found = dlsym(library, "vkGetInstanceProcAddr");
        memcpy(&get, &found, sizeof get);
    }
    return get;
}

const char *window_surface_extension(void)
{
    return VK_KHR_WAYLAND_SURFACE_EXTENSION_NAME;
}

VkSurfaceKHR window_surface(Window *window, VkInstance instance, PFN_vkGetInstanceProcAddr get)
{
    const PFN_vkCreateWaylandSurfaceKHR create = (PFN_vkCreateWaylandSurfaceKHR)get(instance, "vkCreateWaylandSurfaceKHR");
    const VkWaylandSurfaceCreateInfoKHR info = {.sType = VK_STRUCTURE_TYPE_WAYLAND_SURFACE_CREATE_INFO_KHR,
                                                .display = window->display, .surface = window->surface};
    VkSurfaceKHR surface = VK_NULL_HANDLE;
    if (!create || create(instance, &info, NULL, &surface) != VK_SUCCESS) {
        fail("vkCreateWaylandSurfaceKHR");
    }
    return surface;
}

void window_free(Window *window)
{
    xdg_toplevel_destroy(window->toplevel);
    xdg_surface_destroy(window->shell_surface);
    wl_surface_destroy(window->surface);
    wl_display_roundtrip(window->display);
    wl_display_disconnect(window->display);
    free(window);
}
