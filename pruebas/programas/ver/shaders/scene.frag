// SPDX-License-Identifier: GPL-3.0-or-later
#version 450
#extension GL_GOOGLE_include_directive : enable
#include "frame.glsl"

layout(set = 0, binding = 1) uniform sampler2D shadow;

layout(location = 0) in vec3 world;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec4 in_light;
layout(location = 3) flat in vec3 colour;

layout(location = 0) out vec4 result;

float lit()
{
    const vec3 at = in_light.xyz / in_light.w;
    const vec2 middle = at.xy * 0.5 + 0.5;
    const vec2 texel = 1.0 / vec2(textureSize(shadow, 0));
    float sum = 0.0;
    for (int y = -1; y <= 1; ++y) {
        for (int x = -1; x <= 1; ++x) {
            sum += texture(shadow, middle + vec2(x, y) * texel).r > at.z - 0.002 ? 1.0 : 0.0;
        }
    }
    return sum / 9.0;
}

vec3 shine(vec3 n, vec3 v, vec3 l, vec3 light)
{
    const float roughness = 0.28;
    const vec3 h = normalize(v + l);
    const float nl = max(dot(n, l), 0.0);
    const float nv = max(dot(n, v), 0.001);
    const float nh = max(dot(n, h), 0.0);
    const float a = roughness * roughness;
    const float d = nh * nh * (a * a - 1.0) + 1.0;
    const float k = (roughness + 1.0) * (roughness + 1.0) / 8.0;
    const float visible = 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
    const float fresnel = 0.04 + 0.96 * pow(1.0 - max(dot(h, v), 0.0), 5.0);
    return (colour / 3.14159 + a * a / (3.14159 * d * d) * visible * fresnel) * light * nl;
}

void main()
{
    const vec3 n = normalize(normal);
    const vec3 v = normalize(frame.eye.xyz - world);
    vec3 sum = colour * mix(vec3(0.05, 0.05, 0.08), vec3(0.16, 0.19, 0.30), n.y * 0.5 + 0.5);
    sum += shine(n, v, normalize(frame.light_from.xyz), vec3(3.4, 3.1, 2.7)) * lit();
    for (int i = 0; i < 4; ++i) {
        const float turn = 1.5708 * float(i) + 0.6 * frame.eye.w;
        const vec3 lamp = vec3(9.0 * cos(turn), 3.0, 9.0 * sin(turn)) - world;
        const vec3 light = mix(vec3(9.0, 3.0, 5.0), vec3(3.0, 5.0, 10.0), float(i % 2));
        sum += shine(n, v, normalize(lamp), light / (1.0 + 0.25 * dot(lamp, lamp)) * 4.0);
    }
    const float far = 1.0 - exp(-0.0009 * dot(frame.eye.xyz - world, frame.eye.xyz - world));
    sum = mix(sum, vec3(0.09, 0.10, 0.20), far);
    result = vec4(sum / (1.0 + sum), 1.0);
}
