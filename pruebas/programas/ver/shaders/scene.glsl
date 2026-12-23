// SPDX-License-Identifier: GPL-3.0-or-later
#include "frame.glsl"

// The last instance is the floor: a ball that has been made very big and flat.
layout(push_constant) uniform Constants { int balls; } constants;

vec3 place(vec3 position)
{
    if (gl_InstanceIndex == constants.balls) {
        return position * vec3(60.0, 0.02, 60.0) - vec3(0.0, 1.0, 0.0);
    }
    const int side = int(frame.light_from.w);
    const vec2 cell = vec2(gl_InstanceIndex % side, gl_InstanceIndex / side) - 0.5 * float(side - 1);
    const float wave = sin(0.7 * cell.x + 1.3 * frame.eye.w) + cos(0.6 * cell.y + 1.1 * frame.eye.w);
    return position * 0.62 + vec3(cell.x * 1.6, 0.45 * wave, cell.y * 1.6);
}
