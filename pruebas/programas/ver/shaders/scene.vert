// SPDX-License-Identifier: GPL-3.0-or-later
#version 450
#extension GL_GOOGLE_include_directive : enable
#include "scene.glsl"

layout(location = 0) in vec3 position;  // of a ball with radius 1: it is the normal too

layout(location = 0) out vec3 world;
layout(location = 1) out vec3 normal;
layout(location = 2) out vec4 in_light;
layout(location = 3) flat out vec3 colour;

void main()
{
    const bool floor_ = gl_InstanceIndex == constants.balls;
    world = place(position);
    normal = floor_ ? vec3(0.0, 1.0, 0.0) : position;
    in_light = frame.light * vec4(world, 1.0);
    const float turn = 0.11 * float(gl_InstanceIndex % 7);
    colour = floor_ ? vec3(0.32, 0.34, 0.42) : mix(vec3(0.95, 0.42, 0.55), vec3(0.24, 0.38, 0.95), turn);
    gl_Position = frame.camera * vec4(world, 1.0);
}
