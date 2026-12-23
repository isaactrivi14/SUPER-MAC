// SPDX-License-Identifier: GPL-3.0-or-later
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <dwmapi.h>

#include "window.h"

#include "../medir/platform.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

struct Window {
    HWND handle;
    uint32_t width;
    uint32_t height;
    int left;
    int top;
    int reach_x;  // how far it goes when it moves
    int reach_y;
    bool closed;
};

static LRESULT CALLBACK window_message(HWND handle, UINT message, WPARAM first, LPARAM second)
{
    Window *window = (Window *)GetWindowLongPtrA(handle, GWLP_USERDATA);
    switch (message) {
    case WM_CLOSE:
        window->closed = true;
        return 0;
    case WM_ERASEBKGND:
        return 1;
    case WM_SETCURSOR:
        SetCursor(LoadCursor(NULL, IDC_ARROW));
        return TRUE;
    default:
        return DefWindowProcA(handle, message, first, second);
    }
}

Window *window_new(const char *title, int width, int height)
{
    Window *window = calloc(1, sizeof *window);
    if (!window) {
        fail("calloc");
    }
    const HINSTANCE instance = GetModuleHandleA(NULL);
    const WNDCLASSA kind = {.lpfnWndProc = window_message, .hInstance = instance, .lpszClassName = "LuciusPruebas"};
    RegisterClassA(&kind);

    const int screen_width = GetSystemMetrics(SM_CXSCREEN);
    const int screen_height = GetSystemMetrics(SM_CYSCREEN);
    const bool whole_screen = width == 0;
    const DWORD style = whole_screen ? WS_POPUP : WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    const UINT dpi = GetDpiForSystem();
    RECT outside = {.right = whole_screen ? screen_width : MulDiv(width, (int)dpi, 96),
                    .bottom = whole_screen ? screen_height : MulDiv(height, (int)dpi, 96)};
    if (!whole_screen) {
        AdjustWindowRectExForDpi(&outside, style, FALSE, 0, dpi);
    }
    const int full_width = outside.right - outside.left;
    const int full_height = outside.bottom - outside.top;
    window->left = whole_screen ? 0 : (screen_width - full_width) / 2;
    window->top = whole_screen ? 0 : (screen_height - full_height) / 2;
    window->reach_x = window->left * 3 / 4;
    window->reach_y = window->top * 3 / 4;
    // Above the others: a program that is not started by hand may open its window behind them.
    window->handle = CreateWindowExA(WS_EX_TOPMOST, kind.lpszClassName, title, style, window->left, window->top, full_width,
                                     full_height, NULL, NULL, instance, NULL);
    if (!window->handle) {
        fail("CreateWindowEx");
    }
    SetWindowLongPtrA(window->handle, GWLP_USERDATA, (LONG_PTR)window);
    ShowWindow(window->handle, SW_SHOW);
    SetForegroundWindow(window->handle);
    RECT inside;
    GetClientRect(window->handle, &inside);
    window->width = (uint32_t)inside.right;
    window->height = (uint32_t)inside.bottom;
    return window;
}

void window_size(const Window *window, uint32_t *width, uint32_t *height)
{
    *width = window->width;
    *height = window->height;
}

double window_refresh_rate(const Window *window)
{
    (void)window;
    DWM_TIMING_INFO timing = {.cbSize = sizeof timing};
    if (SUCCEEDED(DwmGetCompositionTimingInfo(NULL, &timing)) && timing.rateRefresh.uiDenominator != 0) {
        return (double)timing.rateRefresh.uiNumerator / timing.rateRefresh.uiDenominator;
    }
    DEVMODEA mode = {.dmSize = sizeof mode};
    return EnumDisplaySettingsA(NULL, ENUM_CURRENT_SETTINGS, &mode) ? mode.dmDisplayFrequency : 0;
}

void window_screen_size(const Window *window, uint32_t *width, uint32_t *height)
{
    (void)window;
    *width = (uint32_t)GetSystemMetrics(SM_CXSCREEN);
    *height = (uint32_t)GetSystemMetrics(SM_CYSCREEN);
}

bool window_handle_events(Window *window)
{
    MSG message;
    while (PeekMessageA(&message, NULL, 0, 0, PM_REMOVE)) {
        TranslateMessage(&message);
        DispatchMessageA(&message);
    }
    return !window->closed;
}

void window_move(Window *window, double seconds)
{
    // The same path as so/mover-ventana.js.
    const int x = window->left + (int)lround(window->reach_x * sin(seconds * 1.7));
    const int y = window->top + (int)lround(window->reach_y * sin(seconds * 2.3));
    SetWindowPos(window->handle, NULL, x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE);
}

PFN_vkGetInstanceProcAddr window_load_vulkan(void)
{
    const HMODULE library = LoadLibraryA("vulkan-1.dll");
    PFN_vkGetInstanceProcAddr get = NULL;
    if (library) {
        const FARPROC found = GetProcAddress(library, "vkGetInstanceProcAddr");
        memcpy(&get, &found, sizeof get);
    }
    return get;
}

const char *window_surface_extension(void)
{
    return VK_KHR_WIN32_SURFACE_EXTENSION_NAME;
}

VkSurfaceKHR window_surface(Window *window, VkInstance instance, PFN_vkGetInstanceProcAddr get)
{
    const PFN_vkCreateWin32SurfaceKHR create = (PFN_vkCreateWin32SurfaceKHR)get(instance, "vkCreateWin32SurfaceKHR");
    const VkWin32SurfaceCreateInfoKHR info = {.sType = VK_STRUCTURE_TYPE_WIN32_SURFACE_CREATE_INFO_KHR,
                                              .hinstance = GetModuleHandleA(NULL), .hwnd = window->handle};
    VkSurfaceKHR surface = VK_NULL_HANDLE;
    if (!create || create(instance, &info, NULL, &surface) != VK_SUCCESS) {
        fail("vkCreateWin32SurfaceKHR");
    }
    return surface;
}

void window_free(Window *window)
{
    DestroyWindow(window->handle);
    free(window);
}
