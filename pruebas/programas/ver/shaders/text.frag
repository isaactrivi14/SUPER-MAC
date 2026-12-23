// SPDX-License-Identifier: GPL-3.0-or-later
#version 450

layout(set = 0, binding = 1) uniform sampler2D atlas;

layout(location = 0) in vec2 place;
layout(location = 1) flat in vec3 colour;

layout(location = 0) out vec4 result;

void main()
{
    result = vec4(colour, texture(atlas, place).r);
}
