// SPDX-License-Identifier: GPL-3.0-or-later
#version 450
#extension GL_GOOGLE_include_directive : enable
#include "scene.glsl"

layout(location = 0) in vec3 position;

void main()
{
    gl_Position = frame.light * vec4(place(position), 1.0);
}
