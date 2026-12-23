// SPDX-License-Identifier: GPL-3.0-or-later
// The same as the Frame of draw.c.
layout(set = 0, binding = 0) uniform Frame {
    mat4 camera;
    mat4 light;
    vec4 eye;         // and the seconds since the start
    vec4 light_from;  // and how many balls there are on each side of the square
} frame;
