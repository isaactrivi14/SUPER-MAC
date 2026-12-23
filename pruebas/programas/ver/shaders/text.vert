// SPDX-License-Identifier: GPL-3.0-or-later
#version 450

layout(push_constant) uniform Constants {
    vec2 screen;  // in pixels
    vec2 cell;
    float moved;
} constants;

layout(location = 0) in uint letter;  // its place in the atlas, and its colour from bit 8

layout(location = 0) out vec2 place;
layout(location = 1) flat out vec3 colour;

const int columns = 110;  // the same as in draw.c

void main()
{
    const vec2 corner = vec2(gl_VertexIndex & 1, gl_VertexIndex >> 1);
    const uint glyph = letter & 0xffu;
    place = (vec2(glyph % 16u, glyph / 16u) + corner) / vec2(16.0, 6.0);
    const vec3 colours[4] = vec3[4](vec3(0.92, 0.93, 0.97), vec3(0.95, 0.55, 0.68), vec3(0.55, 0.68, 1.0), vec3(0.62, 0.86, 0.70));
    colour = colours[letter >> 8];
    const vec2 at = (vec2(gl_InstanceIndex % columns, gl_InstanceIndex / columns) + corner) * constants.cell;
    gl_Position = vec4((at + vec2(24.0, -constants.moved)) / constants.screen * 2.0 - 1.0, 0.0, 1.0);
}
