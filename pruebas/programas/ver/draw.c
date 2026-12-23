// SPDX-License-Identifier: GPL-3.0-or-later
//
// What the graphics test draws, with nothing beyond Vulkan 1.0 and the swapchain, so the same code
// runs on any computer that has Vulkan. The pictures depend only on the time, never on the frames.
#include "draw.h"

#include "../medir/platform.h"
#include "atlas.h"
#include "scene.frag.h"
#include "scene.vert.h"
#include "shadow.vert.h"
#include "text.frag.h"
#include "text.vert.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum {
    SLOTS = 2,  // frames that the CPU prepares while the GPU draws the one before
    MAX_IMAGES = 8,
    SHADOW_SIZE = 2048,
    RINGS = 24,
    SECTORS = 48,
    TEXT_COLUMNS = 110,  // the same as in text.vert
    TEXT_LINES = 600,
    TEXT_EXTRA = 200,  // lines that are repeated at the end, so it can go round
};

#define INSTANCE_FUNCTIONS(F) \
    F(vkDestroyInstance) F(vkEnumeratePhysicalDevices) F(vkGetPhysicalDeviceProperties) \
    F(vkGetPhysicalDeviceQueueFamilyProperties) F(vkGetPhysicalDeviceMemoryProperties) \
    F(vkGetPhysicalDeviceFormatProperties) F(vkCreateDevice) F(vkGetDeviceProcAddr) F(vkDestroySurfaceKHR) \
    F(vkGetPhysicalDeviceSurfaceSupportKHR) F(vkGetPhysicalDeviceSurfaceCapabilitiesKHR) \
    F(vkGetPhysicalDeviceSurfaceFormatsKHR) F(vkGetPhysicalDeviceSurfacePresentModesKHR)

#define DEVICE_FUNCTIONS(F) \
    F(vkDestroyDevice) F(vkGetDeviceQueue) F(vkDeviceWaitIdle) F(vkQueueSubmit) F(vkQueueWaitIdle) \
    F(vkCreateSwapchainKHR) F(vkDestroySwapchainKHR) F(vkGetSwapchainImagesKHR) F(vkAcquireNextImageKHR) \
    F(vkQueuePresentKHR) F(vkCreateImage) F(vkGetImageMemoryRequirements) F(vkBindImageMemory) F(vkCreateImageView) \
    F(vkDestroyImageView) F(vkCreateBuffer) F(vkGetBufferMemoryRequirements) F(vkBindBufferMemory) F(vkAllocateMemory) \
    F(vkMapMemory) F(vkCreateRenderPass) F(vkCreateFramebuffer) F(vkDestroyFramebuffer) F(vkCreateShaderModule) \
    F(vkCreatePipelineLayout) F(vkCreateGraphicsPipelines) F(vkCreateSampler) F(vkCreateDescriptorSetLayout) \
    F(vkCreateDescriptorPool) F(vkAllocateDescriptorSets) F(vkUpdateDescriptorSets) F(vkCreateCommandPool) \
    F(vkAllocateCommandBuffers) F(vkBeginCommandBuffer) F(vkEndCommandBuffer) F(vkCmdPipelineBarrier) \
    F(vkCmdCopyBufferToImage) F(vkCmdBeginRenderPass) F(vkCmdEndRenderPass) F(vkCmdBindPipeline) \
    F(vkCmdBindDescriptorSets) F(vkCmdBindVertexBuffers) F(vkCmdBindIndexBuffer) F(vkCmdPushConstants) \
    F(vkCmdSetViewport) F(vkCmdSetScissor) F(vkCmdDraw) F(vkCmdDrawIndexed) F(vkCreateFence) F(vkWaitForFences) \
    F(vkResetFences) F(vkCreateSemaphore) F(vkDestroySemaphore)

#define DECLARE(name) static PFN_##name name;
INSTANCE_FUNCTIONS(DECLARE)
DEVICE_FUNCTIONS(DECLARE)

typedef float Matrix[16];  // by columns

typedef struct {  // the same as frame.glsl
    Matrix camera;
    Matrix light;
    float eye[4];
    float light_from[4];
} Frame;

struct Renderer {
    Window *window;
    Look look;
    int side;  // balls

    VkInstance instance;
    VkSurfaceKHR surface;
    VkPhysicalDevice gpu;
    VkPhysicalDeviceProperties properties;
    VkPhysicalDeviceMemoryProperties memories;
    uint32_t family;
    VkDevice device;
    VkQueue queue;

    VkSurfaceFormatKHR format;
    VkPresentModeKHR presents;
    VkFormat depth_format;
    VkSwapchainKHR swapchain;
    VkExtent2D size;
    uint32_t image_count;
    VkImageView views[MAX_IMAGES];
    VkFramebuffer framebuffers[MAX_IMAGES];
    VkSemaphore drawn[MAX_IMAGES];

    VkRenderPass pass;
    VkRenderPass shadow_pass;
    VkFramebuffer shadow_framebuffer;
    VkImageView depth;
    VkImageView texture;  // the shadows, or the letters
    VkPipelineLayout layout;
    VkPipeline pipeline;
    VkPipeline shadow_pipeline;
    VkDescriptorSet sets[SLOTS];
    Frame *frames[SLOTS];
    VkBuffer vertices;
    VkBuffer indices;

    VkCommandPool pool;
    VkCommandBuffer commands[SLOTS];
    VkFence free[SLOTS];
    VkSemaphore acquired[SLOTS];
    int slot;
};

static void check(VkResult result, const char *what)
{
    if (result < 0) {
        fprintf(stderr, "ERROR: %s: VkResult %d\n", what, result);
        exit(1);
    }
}

// ---------------------------------------------------------------- mathematics

static void multiply(Matrix result, const Matrix a, const Matrix b)
{
    for (int column = 0; column < 4; ++column) {
        for (int row = 0; row < 4; ++row) {
            float sum = 0;
            for (int i = 0; i < 4; ++i) {
                sum += a[i * 4 + row] * b[column * 4 + i];
            }
            result[column * 4 + row] = sum;
        }
    }
}

static void normalize(float v[3])
{
    const float length = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    for (int i = 0; i < 3; ++i) {
        v[i] /= length;
    }
}

static void cross(float result[3], const float a[3], const float b[3])
{
    result[0] = a[1] * b[2] - a[2] * b[1];
    result[1] = a[2] * b[0] - a[0] * b[2];
    result[2] = a[0] * b[1] - a[1] * b[0];
}

static float dot(const float a[3], const float b[3])
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

static void look_at(Matrix result, const float eye[3], const float target[3])
{
    float forward[3] = {target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]};
    const float up[3] = {0, 1, 0};
    float right[3];
    float above[3];
    normalize(forward);
    cross(right, forward, up);
    normalize(right);
    cross(above, right, forward);
    for (int i = 0; i < 3; ++i) {
        result[i * 4 + 0] = right[i];
        result[i * 4 + 1] = above[i];
        result[i * 4 + 2] = -forward[i];
        result[i * 4 + 3] = 0;
    }
    result[12] = -dot(right, eye);
    result[13] = -dot(above, eye);
    result[14] = dot(forward, eye);
    result[15] = 1;
}

// Down is positive in the screen of Vulkan, and the depth goes from 0 to 1.
static void perspective(Matrix result, float degrees, float aspect, float from, float to)
{
    const float f = 1.0F / tanf(degrees * 3.14159265F / 360.0F);
    const Matrix m = {f / aspect, 0, 0, 0, 0, -f, 0, 0, 0, 0, to / (from - to), -1, 0, 0, from * to / (from - to), 0};
    memcpy(result, m, sizeof m);
}

static void orthographic(Matrix result, float reach, float depth)
{
    const Matrix m = {1 / reach, 0, 0, 0, 0, -1 / reach, 0, 0, 0, 0, -1 / depth, 0, 0, 0, 0, 1};
    memcpy(result, m, sizeof m);
}

static void prepare_frame(const Renderer *r, Frame *frame, float seconds)
{
    const float away = r->look == LOOK_SCENE ? 17 : 8;
    const float eye[3] = {away * cosf(0.25F * seconds), 0.36F * away + 1.5F * sinf(0.3F * seconds), away * sinf(0.25F * seconds)};
    const float middle[3] = {0, -0.5F, 0};
    Matrix view;
    Matrix projection;
    look_at(view, eye, middle);
    perspective(projection, 55, (float)r->size.width / (float)r->size.height, 0.3F, 120);
    multiply(frame->camera, projection, view);

    float from[3] = {0.5F, 1, 0.35F};
    normalize(from);
    const float lamp[3] = {from[0] * 40, from[1] * 40, from[2] * 40};
    look_at(view, lamp, middle);
    orthographic(projection, r->look == LOOK_SCENE ? 28 : 8, 90);
    multiply(frame->light, projection, view);

    memcpy(frame->eye, eye, sizeof eye);
    frame->eye[3] = seconds;
    memcpy(frame->light_from, from, sizeof from);
    frame->light_from[3] = (float)r->side;
}

// ------------------------------------------------------------ device and memory

static void create_instance(Renderer *r)
{
    const PFN_vkGetInstanceProcAddr get = window_load_vulkan();
    if (!get) {
        unavailable("the system has no Vulkan");
    }
    const PFN_vkCreateInstance create = (PFN_vkCreateInstance)get(NULL, "vkCreateInstance");
    const VkApplicationInfo application = {
        .sType = VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "LUCIUS pruebas", .apiVersion = VK_API_VERSION_1_1};
    const char *extensions[] = {VK_KHR_SURFACE_EXTENSION_NAME, window_surface_extension()};
    const VkInstanceCreateInfo info = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &application,
                                       .enabledExtensionCount = 2, .ppEnabledExtensionNames = extensions};
    if (!create || create(&info, NULL, &r->instance) != VK_SUCCESS) {
        unavailable("Vulkan does not start: there is no driver that can draw in a window");
    }
#define LOAD_INSTANCE(name) \
    if (!(name = (PFN_##name)get(r->instance, #name))) { \
        fail(#name); \
    }
    INSTANCE_FUNCTIONS(LOAD_INSTANCE)
    r->surface = window_surface(r->window, r->instance, get);
}

// The quickest kind of GPU that can draw in the window: in a computer with two, the same in both systems.
static void choose_gpu(Renderer *r)
{
    static const int worth[] = {[VK_PHYSICAL_DEVICE_TYPE_OTHER] = 1, [VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU] = 4,
                                [VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU] = 5, [VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU] = 3,
                                [VK_PHYSICAL_DEVICE_TYPE_CPU] = 2};
    VkPhysicalDevice gpus[16];
    uint32_t count = 16;
    vkEnumeratePhysicalDevices(r->instance, &count, gpus);
    int best = 0;
    for (uint32_t i = 0; i < count; ++i) {
        VkPhysicalDeviceProperties properties;
        vkGetPhysicalDeviceProperties(gpus[i], &properties);
        const int value = properties.deviceType <= VK_PHYSICAL_DEVICE_TYPE_CPU ? worth[properties.deviceType] : 1;
        VkQueueFamilyProperties families[16];
        uint32_t family_count = 16;
        vkGetPhysicalDeviceQueueFamilyProperties(gpus[i], &family_count, families);
        for (uint32_t family = 0; family < family_count && value > best; ++family) {
            VkBool32 presents = VK_FALSE;
            vkGetPhysicalDeviceSurfaceSupportKHR(gpus[i], family, r->surface, &presents);
            if (presents && (families[family].queueFlags & VK_QUEUE_GRAPHICS_BIT)) {
                best = value;
                r->gpu = gpus[i];
                r->family = family;
                r->properties = properties;
            }
        }
    }
    if (best == 0) {
        unavailable("no GPU can draw in the window with Vulkan");
    }
    vkGetPhysicalDeviceMemoryProperties(r->gpu, &r->memories);
}

static void create_device(Renderer *r)
{
    const float priority = 1;
    const VkDeviceQueueCreateInfo queue = {.sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
                                           .queueFamilyIndex = r->family, .queueCount = 1, .pQueuePriorities = &priority};
    const char *extensions[] = {VK_KHR_SWAPCHAIN_EXTENSION_NAME};
    const VkDeviceCreateInfo info = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .queueCreateInfoCount = 1,
                                     .pQueueCreateInfos = &queue, .enabledExtensionCount = 1,
                                     .ppEnabledExtensionNames = extensions};
    check(vkCreateDevice(r->gpu, &info, NULL, &r->device), "vkCreateDevice");
#define LOAD_DEVICE(name) \
    if (!(name = (PFN_##name)vkGetDeviceProcAddr(r->device, #name))) { \
        fail(#name); \
    }
    DEVICE_FUNCTIONS(LOAD_DEVICE)
    vkGetDeviceQueue(r->device, r->family, 0, &r->queue);
}

static VkDeviceMemory allocate(const Renderer *r, VkMemoryRequirements needs, VkMemoryPropertyFlags wanted, VkMemoryPropertyFlags must)
{
    for (int attempt = 0; attempt < 2; ++attempt) {
        const VkMemoryPropertyFlags flags = attempt == 0 ? wanted | must : must;
        for (uint32_t i = 0; i < r->memories.memoryTypeCount; ++i) {
            if ((needs.memoryTypeBits >> i & 1) && (r->memories.memoryTypes[i].propertyFlags & flags) == flags) {
                const VkMemoryAllocateInfo info = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
                                                   .allocationSize = needs.size, .memoryTypeIndex = i};
                VkDeviceMemory memory;
                if (vkAllocateMemory(r->device, &info, NULL, &memory) == VK_SUCCESS) {
                    return memory;
                }
            }
        }
    }
    fail("there is no memory for the GPU");
}

// A buffer that the CPU can write, in the memory of the GPU if there is such a thing.
static VkBuffer create_buffer(const Renderer *r, VkBufferUsageFlags usage, size_t size, void **mapped)
{
    const VkBufferCreateInfo info = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = size, .usage = usage};
    VkBuffer buffer;
    check(vkCreateBuffer(r->device, &info, NULL, &buffer), "vkCreateBuffer");
    VkMemoryRequirements needs;
    vkGetBufferMemoryRequirements(r->device, buffer, &needs);
    const VkDeviceMemory memory = allocate(r, needs, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT,
                                           VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    check(vkBindBufferMemory(r->device, buffer, memory, 0), "vkBindBufferMemory");
    check(vkMapMemory(r->device, memory, 0, size, 0, mapped), "vkMapMemory");
    return buffer;
}

static VkImageView create_view(const Renderer *r, VkImage image, VkFormat format, VkImageAspectFlags aspect)
{
    const VkImageViewCreateInfo info = {.sType = VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO, .image = image,
                                        .viewType = VK_IMAGE_VIEW_TYPE_2D, .format = format,
                                        .subresourceRange = {.aspectMask = aspect, .levelCount = 1, .layerCount = 1}};
    VkImageView view;
    check(vkCreateImageView(r->device, &info, NULL, &view), "vkCreateImageView");
    return view;
}

static VkImageView create_image(const Renderer *r, VkExtent2D size, VkFormat format, VkImageUsageFlags usage,
                                VkImageAspectFlags aspect, VkImage *image)
{
    const VkImageCreateInfo info = {.sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO, .imageType = VK_IMAGE_TYPE_2D,
                                    .format = format, .extent = {size.width, size.height, 1}, .mipLevels = 1, .arrayLayers = 1,
                                    .samples = VK_SAMPLE_COUNT_1_BIT, .tiling = VK_IMAGE_TILING_OPTIMAL, .usage = usage};
    check(vkCreateImage(r->device, &info, NULL, image), "vkCreateImage");
    VkMemoryRequirements needs;
    vkGetImageMemoryRequirements(r->device, *image, &needs);
    const VkDeviceMemory memory = allocate(r, needs, 0, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    check(vkBindImageMemory(r->device, *image, memory, 0), "vkBindImageMemory");
    return create_view(r, *image, format, aspect);
}

// -------------------------------------------------------------------- swapchain

static void choose_format(Renderer *r)
{
    VkSurfaceFormatKHR formats[64];
    uint32_t count = 64;
    vkGetPhysicalDeviceSurfaceFormatsKHR(r->gpu, r->surface, &count, formats);
    r->format = formats[0];
    for (uint32_t i = count; i-- > 0;) {
        if (formats[i].format == VK_FORMAT_B8G8R8A8_SRGB || formats[i].format == VK_FORMAT_R8G8B8A8_SRGB) {
            r->format = formats[i];
        }
    }
    VkFormatProperties properties;
    vkGetPhysicalDeviceFormatProperties(r->gpu, VK_FORMAT_D32_SFLOAT, &properties);
    r->depth_format = properties.optimalTilingFeatures & VK_FORMAT_FEATURE_DEPTH_STENCIL_ATTACHMENT_BIT
        ? VK_FORMAT_D32_SFLOAT : VK_FORMAT_X8_D24_UNORM_PACK32;
}

static void choose_presents(Renderer *r, bool capped)
{
    VkPresentModeKHR modes[8];
    uint32_t count = 8;
    vkGetPhysicalDeviceSurfacePresentModesKHR(r->gpu, r->surface, &count, modes);
    r->presents = VK_PRESENT_MODE_FIFO_KHR;
    for (uint32_t i = 0; i < count && !capped; ++i) {
        if (modes[i] == VK_PRESENT_MODE_IMMEDIATE_KHR
            || (modes[i] == VK_PRESENT_MODE_MAILBOX_KHR && r->presents == VK_PRESENT_MODE_FIFO_KHR)) {
            r->presents = modes[i];
        }
    }
}

static void create_swapchain(Renderer *r)
{
    VkSurfaceCapabilitiesKHR able;
    check(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(r->gpu, r->surface, &able), "vkGetPhysicalDeviceSurfaceCapabilitiesKHR");
    r->size = able.currentExtent;
    if (r->size.width == UINT32_MAX) {
        window_size(r->window, &r->size.width, &r->size.height);
    }
    uint32_t images = able.minImageCount + 1 > 3 ? able.minImageCount + 1 : 3;
    if (able.maxImageCount != 0 && images > able.maxImageCount) {
        images = able.maxImageCount;
    }
    const VkSwapchainKHR old = r->swapchain;
    const VkSwapchainCreateInfoKHR info = {
        .sType = VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR, .surface = r->surface, .minImageCount = images,
        .imageFormat = r->format.format, .imageColorSpace = r->format.colorSpace, .imageExtent = r->size, .imageArrayLayers = 1,
        .imageUsage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT, .preTransform = able.currentTransform,
        .compositeAlpha = able.supportedCompositeAlpha & VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR
            ? VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR : VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,
        .presentMode = r->presents, .clipped = VK_TRUE, .oldSwapchain = old};
    check(vkCreateSwapchainKHR(r->device, &info, NULL, &r->swapchain), "vkCreateSwapchainKHR");
    if (old) {
        vkDestroySwapchainKHR(r->device, old, NULL);
    }
    VkImage own[MAX_IMAGES];
    r->image_count = MAX_IMAGES;
    check(vkGetSwapchainImagesKHR(r->device, r->swapchain, &r->image_count, own), "vkGetSwapchainImagesKHR");

    VkImage depth;
    r->depth = create_image(r, r->size, r->depth_format, VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,
                            VK_IMAGE_ASPECT_DEPTH_BIT, &depth);
    for (uint32_t i = 0; i < r->image_count; ++i) {
        r->views[i] = create_view(r, own[i], r->format.format, VK_IMAGE_ASPECT_COLOR_BIT);
        const VkImageView attachments[] = {r->views[i], r->depth};
        const VkFramebufferCreateInfo framebuffer = {
            .sType = VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO, .renderPass = r->pass, .attachmentCount = 2,
            .pAttachments = attachments, .width = r->size.width, .height = r->size.height, .layers = 1};
        check(vkCreateFramebuffer(r->device, &framebuffer, NULL, &r->framebuffers[i]), "vkCreateFramebuffer");
        const VkSemaphoreCreateInfo semaphore = {.sType = VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
        check(vkCreateSemaphore(r->device, &semaphore, NULL, &r->drawn[i]), "vkCreateSemaphore");
    }
}

static void replace_swapchain(Renderer *r)
{
    vkDeviceWaitIdle(r->device);
    for (uint32_t i = 0; i < r->image_count; ++i) {
        vkDestroyFramebuffer(r->device, r->framebuffers[i], NULL);
        vkDestroyImageView(r->device, r->views[i], NULL);
        vkDestroySemaphore(r->device, r->drawn[i], NULL);
    }
    create_swapchain(r);
}

// ----------------------------------------------------------- passes and pipelines

static void create_passes(Renderer *r)
{
    const VkAttachmentDescription attachments[] = {
        {.format = r->format.format, .samples = VK_SAMPLE_COUNT_1_BIT, .loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR,
         .storeOp = VK_ATTACHMENT_STORE_OP_STORE, .stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE,
         .stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE, .finalLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR},
        {.format = r->depth_format, .samples = VK_SAMPLE_COUNT_1_BIT, .loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR,
         .storeOp = VK_ATTACHMENT_STORE_OP_DONT_CARE, .stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE,
         .stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE,
         .finalLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL}};
    const VkAttachmentReference colour = {0, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    const VkAttachmentReference depth = {1, VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    const VkSubpassDescription subpass = {.pipelineBindPoint = VK_PIPELINE_BIND_POINT_GRAPHICS, .colorAttachmentCount = 1,
                                          .pColorAttachments = &colour, .pDepthStencilAttachment = &depth};
    const VkPipelineStageFlags writes = VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT
        | VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT | VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT;
    const VkSubpassDependency before = {
        .srcSubpass = VK_SUBPASS_EXTERNAL, .srcStageMask = writes, .dstStageMask = writes,
        .srcAccessMask = VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT,
        .dstAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT | VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_READ_BIT
            | VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT};
    const VkRenderPassCreateInfo info = {.sType = VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO, .attachmentCount = 2,
                                         .pAttachments = attachments, .subpassCount = 1, .pSubpasses = &subpass,
                                         .dependencyCount = 1, .pDependencies = &before};
    check(vkCreateRenderPass(r->device, &info, NULL, &r->pass), "vkCreateRenderPass");
    if (r->look == LOOK_TEXT) {
        return;
    }

    VkImage shadow;
    // Every driver can draw on this format and read it afterwards.
    const VkFormat format = VK_FORMAT_D16_UNORM;
    const VkExtent2D size = {SHADOW_SIZE, SHADOW_SIZE};
    r->texture = create_image(r, size, format, VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT | VK_IMAGE_USAGE_SAMPLED_BIT,
                              VK_IMAGE_ASPECT_DEPTH_BIT, &shadow);
    const VkAttachmentDescription only = {
        .format = format, .samples = VK_SAMPLE_COUNT_1_BIT, .loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR,
        .storeOp = VK_ATTACHMENT_STORE_OP_STORE, .stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE,
        .stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE, .finalLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL};
    const VkAttachmentReference first = {0, VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL};
    const VkSubpassDescription shadow_subpass = {.pipelineBindPoint = VK_PIPELINE_BIND_POINT_GRAPHICS,
                                                 .pDepthStencilAttachment = &first};
    const VkPipelineStageFlags tests = VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT | VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT;
    const VkSubpassDependency around[] = {
        {.srcSubpass = VK_SUBPASS_EXTERNAL, .srcStageMask = VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT, .dstStageMask = tests,
         .srcAccessMask = VK_ACCESS_SHADER_READ_BIT, .dstAccessMask = VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT},
        {.dstSubpass = VK_SUBPASS_EXTERNAL, .srcStageMask = tests, .dstStageMask = VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT,
         .srcAccessMask = VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT, .dstAccessMask = VK_ACCESS_SHADER_READ_BIT}};
    const VkRenderPassCreateInfo shadow_info = {.sType = VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO, .attachmentCount = 1,
                                                .pAttachments = &only, .subpassCount = 1, .pSubpasses = &shadow_subpass,
                                                .dependencyCount = 2, .pDependencies = around};
    check(vkCreateRenderPass(r->device, &shadow_info, NULL, &r->shadow_pass), "vkCreateRenderPass");
    const VkFramebufferCreateInfo framebuffer = {.sType = VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,
                                                 .renderPass = r->shadow_pass, .attachmentCount = 1, .pAttachments = &r->texture,
                                                 .width = SHADOW_SIZE, .height = SHADOW_SIZE, .layers = 1};
    check(vkCreateFramebuffer(r->device, &framebuffer, NULL, &r->shadow_framebuffer), "vkCreateFramebuffer");
}

static VkPipelineShaderStageCreateInfo shader(const Renderer *r, VkShaderStageFlagBits stage, const uint32_t *code, size_t size)
{
    const VkShaderModuleCreateInfo info = {.sType = VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = size, .pCode = code};
    VkPipelineShaderStageCreateInfo result = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = stage, .pName = "main"};
    check(vkCreateShaderModule(r->device, &info, NULL, &result.module), "vkCreateShaderModule");
    return result;
}

static VkPipeline create_pipeline(const Renderer *r, VkRenderPass pass, const VkPipelineShaderStageCreateInfo *stages,
                                  uint32_t stage_count)
{
    const bool text = r->look == LOOK_TEXT;
    const VkVertexInputBindingDescription binding = {
        .stride = text ? sizeof(uint32_t) : 3 * sizeof(float),
        .inputRate = text ? VK_VERTEX_INPUT_RATE_INSTANCE : VK_VERTEX_INPUT_RATE_VERTEX};
    const VkVertexInputAttributeDescription attribute = {.format = text ? VK_FORMAT_R32_UINT : VK_FORMAT_R32G32B32_SFLOAT};
    const VkPipelineVertexInputStateCreateInfo input = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO, .vertexBindingDescriptionCount = 1,
        .pVertexBindingDescriptions = &binding, .vertexAttributeDescriptionCount = 1, .pVertexAttributeDescriptions = &attribute};
    const VkPipelineInputAssemblyStateCreateInfo assembly = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology = text ? VK_PRIMITIVE_TOPOLOGY_TRIANGLE_STRIP : VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    const VkPipelineViewportStateCreateInfo viewport = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO, .viewportCount = 1, .scissorCount = 1};
    const VkPipelineRasterizationStateCreateInfo raster = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO, .polygonMode = VK_POLYGON_MODE_FILL,
        .cullMode = text ? VK_CULL_MODE_NONE : VK_CULL_MODE_BACK_BIT, .frontFace = VK_FRONT_FACE_COUNTER_CLOCKWISE, .lineWidth = 1};
    const VkPipelineMultisampleStateCreateInfo samples = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO, .rasterizationSamples = VK_SAMPLE_COUNT_1_BIT};
    const VkPipelineDepthStencilStateCreateInfo depth = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO, .depthTestEnable = !text, .depthWriteEnable = !text,
        .depthCompareOp = VK_COMPARE_OP_LESS};
    const VkPipelineColorBlendAttachmentState mix = {
        .blendEnable = text, .srcColorBlendFactor = VK_BLEND_FACTOR_SRC_ALPHA,
        .dstColorBlendFactor = VK_BLEND_FACTOR_ONE_MINUS_SRC_ALPHA, .colorBlendOp = VK_BLEND_OP_ADD,
        .srcAlphaBlendFactor = VK_BLEND_FACTOR_ONE, .dstAlphaBlendFactor = VK_BLEND_FACTOR_ZERO, .alphaBlendOp = VK_BLEND_OP_ADD,
        .colorWriteMask = VK_COLOR_COMPONENT_R_BIT | VK_COLOR_COMPONENT_G_BIT | VK_COLOR_COMPONENT_B_BIT | VK_COLOR_COMPONENT_A_BIT};
    const VkPipelineColorBlendStateCreateInfo blend = {.sType = VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
                                                       .attachmentCount = pass == r->pass ? 1 : 0, .pAttachments = &mix};
    const VkDynamicState states[] = {VK_DYNAMIC_STATE_VIEWPORT, VK_DYNAMIC_STATE_SCISSOR};
    const VkPipelineDynamicStateCreateInfo dynamic = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO, .dynamicStateCount = 2, .pDynamicStates = states};
    const VkGraphicsPipelineCreateInfo info = {
        .sType = VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, .stageCount = stage_count, .pStages = stages,
        .pVertexInputState = &input, .pInputAssemblyState = &assembly, .pViewportState = &viewport, .pRasterizationState = &raster,
        .pMultisampleState = &samples, .pDepthStencilState = &depth, .pColorBlendState = &blend, .pDynamicState = &dynamic,
        .layout = r->layout, .renderPass = pass};
    VkPipeline pipeline;
    check(vkCreateGraphicsPipelines(r->device, VK_NULL_HANDLE, 1, &info, NULL, &pipeline), "vkCreateGraphicsPipelines");
    return pipeline;
}

static void create_pipelines(Renderer *r)
{
    const VkSamplerCreateInfo sampler_info = {
        .sType = VK_STRUCTURE_TYPE_SAMPLER_CREATE_INFO,
        .magFilter = r->look == LOOK_TEXT ? VK_FILTER_LINEAR : VK_FILTER_NEAREST,
        .minFilter = r->look == LOOK_TEXT ? VK_FILTER_LINEAR : VK_FILTER_NEAREST,
        .addressModeU = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE, .addressModeV = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,
        .addressModeW = VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    VkSampler sampler;
    check(vkCreateSampler(r->device, &sampler_info, NULL, &sampler), "vkCreateSampler");
    const VkDescriptorSetLayoutBinding bindings[] = {
        {.binding = 0, .descriptorType = VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, .descriptorCount = 1,
         .stageFlags = VK_SHADER_STAGE_VERTEX_BIT | VK_SHADER_STAGE_FRAGMENT_BIT},
        {.binding = 1, .descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, .descriptorCount = 1,
         .stageFlags = VK_SHADER_STAGE_FRAGMENT_BIT, .pImmutableSamplers = &sampler}};
    const VkDescriptorSetLayoutCreateInfo set_info = {
        .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO, .bindingCount = 2, .pBindings = bindings};
    VkDescriptorSetLayout set_layout;
    check(vkCreateDescriptorSetLayout(r->device, &set_info, NULL, &set_layout), "vkCreateDescriptorSetLayout");
    const VkDescriptorPoolSize sizes[] = {{VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, SLOTS},
                                          {VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, SLOTS}};
    const VkDescriptorPoolCreateInfo pool_info = {
        .sType = VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO, .maxSets = SLOTS, .poolSizeCount = 2, .pPoolSizes = sizes};
    VkDescriptorPool pool;
    check(vkCreateDescriptorPool(r->device, &pool_info, NULL, &pool), "vkCreateDescriptorPool");
    for (int i = 0; i < SLOTS; ++i) {
        const VkDescriptorSetAllocateInfo allocation = {.sType = VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,
                                                        .descriptorPool = pool, .descriptorSetCount = 1, .pSetLayouts = &set_layout};
        check(vkAllocateDescriptorSets(r->device, &allocation, &r->sets[i]), "vkAllocateDescriptorSets");
        const VkBuffer buffer = create_buffer(r, VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT, sizeof(Frame), (void **)&r->frames[i]);
        const VkDescriptorBufferInfo frame = {.buffer = buffer, .range = sizeof(Frame)};
        const VkDescriptorImageInfo image = {.imageView = r->texture,
                                             .imageLayout = r->look == LOOK_TEXT ? VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL
                                                                                 : VK_IMAGE_LAYOUT_DEPTH_STENCIL_READ_ONLY_OPTIMAL};
        const VkWriteDescriptorSet writes[] = {
            {.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = r->sets[i], .dstBinding = 0, .descriptorCount = 1,
             .descriptorType = VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, .pBufferInfo = &frame},
            {.sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, .dstSet = r->sets[i], .dstBinding = 1, .descriptorCount = 1,
             .descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, .pImageInfo = &image}};
        vkUpdateDescriptorSets(r->device, 2, writes, 0, NULL);
    }
    const VkPushConstantRange constants = {.stageFlags = VK_SHADER_STAGE_VERTEX_BIT, .size = 32};
    const VkPipelineLayoutCreateInfo layout = {.sType = VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .setLayoutCount = 1,
                                               .pSetLayouts = &set_layout, .pushConstantRangeCount = 1,
                                               .pPushConstantRanges = &constants};
    check(vkCreatePipelineLayout(r->device, &layout, NULL, &r->layout), "vkCreatePipelineLayout");
#define SHADER(stage, name) shader(r, VK_SHADER_STAGE_##stage##_BIT, name, sizeof name)
    if (r->look == LOOK_TEXT) {
        const VkPipelineShaderStageCreateInfo stages[] = {SHADER(VERTEX, text_vert), SHADER(FRAGMENT, text_frag)};
        r->pipeline = create_pipeline(r, r->pass, stages, 2);
        return;
    }
    const VkPipelineShaderStageCreateInfo stages[] = {SHADER(VERTEX, scene_vert), SHADER(FRAGMENT, scene_frag)};
    r->pipeline = create_pipeline(r, r->pass, stages, 2);
    const VkPipelineShaderStageCreateInfo shadow = SHADER(VERTEX, shadow_vert);
    r->shadow_pipeline = create_pipeline(r, r->shadow_pass, &shadow, 1);
}

// --------------------------------------------------------------------- contents

static void create_ball(Renderer *r)
{
    float *position;
    uint16_t *index;
    r->vertices = create_buffer(r, VK_BUFFER_USAGE_VERTEX_BUFFER_BIT, (RINGS + 1) * (SECTORS + 1) * 3 * sizeof *position,
                                (void **)&position);
    r->indices = create_buffer(r, VK_BUFFER_USAGE_INDEX_BUFFER_BIT, RINGS * SECTORS * 6 * sizeof *index, (void **)&index);
    for (int ring = 0; ring <= RINGS; ++ring) {
        for (int sector = 0; sector <= SECTORS; ++sector) {
            const float down = 3.14159265F * (float)ring / RINGS;
            const float round = 6.28318531F * (float)sector / SECTORS;
            *position++ = sinf(down) * cosf(round);
            *position++ = cosf(down);
            *position++ = sinf(down) * sinf(round);
        }
    }
    for (int ring = 0; ring < RINGS; ++ring) {
        for (int sector = 0; sector < SECTORS; ++sector) {
            const int here = ring * (SECTORS + 1) + sector;
            const int below = here + SECTORS + 1;
            const int corners[] = {here, here + 1, below, here + 1, below + 1, below};
            for (int i = 0; i < 6; ++i) {
                *index++ = (uint16_t)corners[i];
            }
        }
    }
}

// Lines that look like a program, always the same ones.
static void create_text(Renderer *r)
{
    static const char *const words[] = {"const", "while", "return", "window", "frame", "level", "=", "(", ")", "{", "}", "0.25",
                                        "light", "for", "count", "size", "+", "screen", "->", "if", "else", "true", "pixels", ";"};
    enum { WORDS = sizeof words / sizeof *words };
    uint32_t *letters;
    r->vertices = create_buffer(r, VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,
                                (TEXT_LINES + TEXT_EXTRA) * TEXT_COLUMNS * sizeof *letters, (void **)&letters);
    uint32_t random = 20261223;
    for (int line = 0; line < TEXT_LINES; ++line) {
        random = random * 1664525 + 1013904223;
        int column = (int)(random >> 28) % 5 * 4;
        uint32_t *here = letters + line * TEXT_COLUMNS;
        memset(here, 0, TEXT_COLUMNS * sizeof *here);
        const int end = TEXT_COLUMNS - (int)(random >> 8 & 63);
        while (column < end) {
            random = random * 1664525 + 1013904223;
            const uint32_t word = (random >> 16) % WORDS;
            for (const char *letter = words[word]; *letter && column < end; ++letter) {
                here[column++] = (uint32_t)(*letter - ' ') | word % 4 << 8;
            }
            ++column;
        }
    }
    memcpy(letters + TEXT_LINES * TEXT_COLUMNS, letters, TEXT_EXTRA * TEXT_COLUMNS * sizeof *letters);
}

static void create_atlas(Renderer *r)
{
    const VkExtent2D size = {ATLAS_WIDTH, ATLAS_HEIGHT};
    VkImage image;
    r->texture = create_image(r, size, VK_FORMAT_R8_UNORM, VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_SAMPLED_BIT,
                              VK_IMAGE_ASPECT_COLOR_BIT, &image);
    void *pixels;
    const VkBuffer source = create_buffer(r, VK_BUFFER_USAGE_TRANSFER_SRC_BIT, sizeof atlas, &pixels);
    memcpy(pixels, atlas, sizeof atlas);

    const VkCommandBuffer commands = r->commands[0];
    const VkCommandBufferBeginInfo begin = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
    check(vkBeginCommandBuffer(commands, &begin), "vkBeginCommandBuffer");
    VkImageMemoryBarrier barrier = {
        .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER, .dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
        .newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .image = image,
        .subresourceRange = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT, .levelCount = 1, .layerCount = 1}};
    vkCmdPipelineBarrier(commands, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1,
                         &barrier);
    const VkBufferImageCopy region = {.imageSubresource = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT, .layerCount = 1},
                                      .imageExtent = {ATLAS_WIDTH, ATLAS_HEIGHT, 1}};
    vkCmdCopyBufferToImage(commands, source, image, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &region);
    barrier.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
    barrier.dstAccessMask = VK_ACCESS_SHADER_READ_BIT;
    barrier.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
    barrier.newLayout = VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
    vkCmdPipelineBarrier(commands, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT, 0, 0, NULL, 0, NULL, 1,
                         &barrier);
    check(vkEndCommandBuffer(commands), "vkEndCommandBuffer");
    const VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &commands};
    check(vkQueueSubmit(r->queue, 1, &submit, VK_NULL_HANDLE), "vkQueueSubmit");
    vkQueueWaitIdle(r->queue);
}

static void create_commands(Renderer *r)
{
    const VkCommandPoolCreateInfo pool = {.sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
                                          .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, .queueFamilyIndex = r->family};
    check(vkCreateCommandPool(r->device, &pool, NULL, &r->pool), "vkCreateCommandPool");
    const VkCommandBufferAllocateInfo buffers = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = r->pool,
                                                 .level = VK_COMMAND_BUFFER_LEVEL_PRIMARY, .commandBufferCount = SLOTS};
    check(vkAllocateCommandBuffers(r->device, &buffers, r->commands), "vkAllocateCommandBuffers");
    const VkFenceCreateInfo fence = {.sType = VK_STRUCTURE_TYPE_FENCE_CREATE_INFO, .flags = VK_FENCE_CREATE_SIGNALED_BIT};
    const VkSemaphoreCreateInfo semaphore = {.sType = VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
    for (int i = 0; i < SLOTS; ++i) {
        check(vkCreateFence(r->device, &fence, NULL, &r->free[i]), "vkCreateFence");
        check(vkCreateSemaphore(r->device, &semaphore, NULL, &r->acquired[i]), "vkCreateSemaphore");
    }
}

Renderer *renderer_new(Window *window, Look look, bool capped)
{
    Renderer *r = calloc(1, sizeof *r);
    if (!r) {
        fail("calloc");
    }
    r->window = window;
    r->look = look;
    r->side = look == LOOK_SCENE ? 24 : 5;
    create_instance(r);
    choose_gpu(r);
    create_device(r);
    choose_format(r);
    choose_presents(r, capped);
    create_commands(r);
    create_passes(r);
    if (look == LOOK_TEXT) {
        create_text(r);
        create_atlas(r);
    } else {
        create_ball(r);
    }
    create_pipelines(r);
    create_swapchain(r);
    return r;
}

// ----------------------------------------------------------------------- frames

static void set_area(VkCommandBuffer commands, VkExtent2D size)
{
    const VkViewport viewport = {.width = (float)size.width, .height = (float)size.height, .maxDepth = 1};
    const VkRect2D scissor = {.extent = size};
    vkCmdSetViewport(commands, 0, 1, &viewport);
    vkCmdSetScissor(commands, 0, 1, &scissor);
}

static void draw_balls(const Renderer *r, VkCommandBuffer commands)
{
    const int balls = r->side * r->side;
    const VkDeviceSize start = 0;
    vkCmdBindDescriptorSets(commands, VK_PIPELINE_BIND_POINT_GRAPHICS, r->layout, 0, 1, &r->sets[r->slot], 0, NULL);
    vkCmdBindVertexBuffers(commands, 0, 1, &r->vertices, &start);
    vkCmdBindIndexBuffer(commands, r->indices, 0, VK_INDEX_TYPE_UINT16);
    vkCmdPushConstants(commands, r->layout, VK_SHADER_STAGE_VERTEX_BIT, 0, sizeof balls, &balls);
    vkCmdDrawIndexed(commands, RINGS * SECTORS * 6, (uint32_t)balls + 1, 0, 0, 0);
}

static void draw_text(const Renderer *r, VkCommandBuffer commands, double seconds)
{
    uint32_t width;
    uint32_t height;
    window_size(r->window, &width, &height);
    const double scale = (double)r->size.height / 640;  // the window is 640 high in the units of the desktop
    const double cell[2] = {10 * scale, 20 * scale};
    const double moved = fmod(seconds * 300 * scale, TEXT_LINES * cell[1]);
    const uint32_t first = (uint32_t)(moved / cell[1]);
    uint32_t lines = (uint32_t)(r->size.height / cell[1]) + 2;
    lines = lines < TEXT_EXTRA ? lines : TEXT_EXTRA;
    const float constants[5] = {(float)r->size.width, (float)r->size.height, (float)cell[0], (float)cell[1], (float)moved};
    const VkDeviceSize start = 0;
    vkCmdBindDescriptorSets(commands, VK_PIPELINE_BIND_POINT_GRAPHICS, r->layout, 0, 1, &r->sets[r->slot], 0, NULL);
    vkCmdBindVertexBuffers(commands, 0, 1, &r->vertices, &start);
    vkCmdPushConstants(commands, r->layout, VK_SHADER_STAGE_VERTEX_BIT, 0, sizeof constants, constants);
    vkCmdDraw(commands, 4, lines * TEXT_COLUMNS, 0, first * TEXT_COLUMNS);
}

static void record(Renderer *r, VkCommandBuffer commands, uint32_t image, double seconds)
{
    const VkCommandBufferBeginInfo begin = {.sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
                                            .flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    check(vkBeginCommandBuffer(commands, &begin), "vkBeginCommandBuffer");
    const VkClearValue clear[] = {{.color = {.float32 = {0.022F, 0.028F, 0.075F, 1}}}, {.depthStencil = {.depth = 1}}};
    if (r->look != LOOK_TEXT) {
        prepare_frame(r, r->frames[r->slot], (float)seconds);
        const VkExtent2D size = {SHADOW_SIZE, SHADOW_SIZE};
        const VkRenderPassBeginInfo shadow = {.sType = VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO, .renderPass = r->shadow_pass,
                                              .framebuffer = r->shadow_framebuffer, .renderArea = {.extent = size},
                                              .clearValueCount = 1, .pClearValues = &clear[1]};
        vkCmdBeginRenderPass(commands, &shadow, VK_SUBPASS_CONTENTS_INLINE);
        vkCmdBindPipeline(commands, VK_PIPELINE_BIND_POINT_GRAPHICS, r->shadow_pipeline);
        set_area(commands, size);
        draw_balls(r, commands);
        vkCmdEndRenderPass(commands);
    }
    const VkRenderPassBeginInfo pass = {.sType = VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO, .renderPass = r->pass,
                                        .framebuffer = r->framebuffers[image], .renderArea = {.extent = r->size},
                                        .clearValueCount = 2, .pClearValues = clear};
    vkCmdBeginRenderPass(commands, &pass, VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(commands, VK_PIPELINE_BIND_POINT_GRAPHICS, r->pipeline);
    set_area(commands, r->size);
    if (r->look == LOOK_TEXT) {
        draw_text(r, commands, seconds);
    } else {
        draw_balls(r, commands);
    }
    vkCmdEndRenderPass(commands);
    check(vkEndCommandBuffer(commands), "vkEndCommandBuffer");
}

int64_t renderer_frame(Renderer *r, double seconds)
{
    const int slot = r->slot;
    check(vkWaitForFences(r->device, 1, &r->free[slot], VK_TRUE, UINT64_MAX), "vkWaitForFences");
    uint32_t image = 0;
    VkResult result = vkAcquireNextImageKHR(r->device, r->swapchain, UINT64_MAX, r->acquired[slot], VK_NULL_HANDLE, &image);
    while (result == VK_ERROR_OUT_OF_DATE_KHR) {
        replace_swapchain(r);
        result = vkAcquireNextImageKHR(r->device, r->swapchain, UINT64_MAX, r->acquired[slot], VK_NULL_HANDLE, &image);
    }
    check(result, "vkAcquireNextImageKHR");
    const int64_t begun = now_ns();

    check(vkResetFences(r->device, 1, &r->free[slot]), "vkResetFences");
    record(r, r->commands[slot], image, seconds);
    const VkPipelineStageFlags stage = VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT;
    const VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO, .waitSemaphoreCount = 1,
                                 .pWaitSemaphores = &r->acquired[slot], .pWaitDstStageMask = &stage, .commandBufferCount = 1,
                                 .pCommandBuffers = &r->commands[slot], .signalSemaphoreCount = 1,
                                 .pSignalSemaphores = &r->drawn[image]};
    check(vkQueueSubmit(r->queue, 1, &submit, r->free[slot]), "vkQueueSubmit");
    const VkPresentInfoKHR present = {.sType = VK_STRUCTURE_TYPE_PRESENT_INFO_KHR, .waitSemaphoreCount = 1,
                                      .pWaitSemaphores = &r->drawn[image], .swapchainCount = 1, .pSwapchains = &r->swapchain,
                                      .pImageIndices = &image};
    result = vkQueuePresentKHR(r->queue, &present);
    if (result == VK_ERROR_OUT_OF_DATE_KHR) {
        replace_swapchain(r);
    } else {
        check(result, "vkQueuePresentKHR");
    }
    r->slot = (slot + 1) % SLOTS;
    return begun;
}

RendererInfo renderer_info(const Renderer *r)
{
    static const char *const kinds[] = {"otra", "integrada", "dedicada", "virtual", "por software"};
    RendererInfo info = {.kind = kinds[r->properties.deviceType <= VK_PHYSICAL_DEVICE_TYPE_CPU ? r->properties.deviceType : 0],
                         .presents = r->presents == VK_PRESENT_MODE_IMMEDIATE_KHR ? "inmediata"
                             : r->presents == VK_PRESENT_MODE_MAILBOX_KHR ? "la más nueva en cada refresco"
                                                                          : "una en cada refresco"};
    memcpy(info.gpu, r->properties.deviceName, sizeof info.gpu);
    // Each maker writes the version its own way; this is the number as the driver gives it.
    snprintf(info.driver, sizeof info.driver, "%u.%u.%u (0x%08x)", VK_API_VERSION_MAJOR(r->properties.driverVersion),
             VK_API_VERSION_MINOR(r->properties.driverVersion), VK_API_VERSION_PATCH(r->properties.driverVersion),
             r->properties.driverVersion);
    snprintf(info.vulkan, sizeof info.vulkan, "%u.%u.%u", VK_API_VERSION_MAJOR(r->properties.apiVersion),
             VK_API_VERSION_MINOR(r->properties.apiVersion), VK_API_VERSION_PATCH(r->properties.apiVersion));
    return info;
}

void renderer_free(Renderer *r)
{
    // The process ends right after: the driver takes back what is not given back here.
    vkDeviceWaitIdle(r->device);
    vkDestroySwapchainKHR(r->device, r->swapchain, NULL);
    vkDestroyDevice(r->device, NULL);
    vkDestroySurfaceKHR(r->instance, r->surface, NULL);
    vkDestroyInstance(r->instance, NULL);
    free(r);
}
