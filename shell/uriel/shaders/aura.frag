// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#version 440

// The light at the bottom of the capsule and the shadow that it casts, in one pass. Waves
// of blue rise and fall from the lower edge, and a white rim follows its curve.

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float phase;    // where the waves are, in radians
    float energy;   // brightness, from 0 to 1
    float reach;    // how high the light gets, in capsule heights
    float drift;    // sideways shift, in capsule widths
    vec2 area;      // the size of the item, in pixels
    vec4 pill;      // the capsule inside it: x, y, width and height
};

const vec3 DEEP = vec3(0.075, 0.255, 0.95);
const vec3 AZURE = vec3(0.12, 0.50, 1.00);
const vec3 SKY = vec3(0.42, 0.80, 1.00);
const vec3 WHITE = vec3(0.92, 0.98, 1.00);

// Distance to the capsule, in pixels: negative inside.
float capsule(vec2 p)
{
    float radius = pill.w * 0.5;
    vec2 q = abs(p - pill.xy - pill.zw * 0.5);
    return length(vec2(max(q.x - pill.z * 0.5 + radius, 0.0), q.y)) - radius;
}

float lobe(vec2 p, float x, float width, float height)
{
    vec2 q = vec2((p.x - x) / width, p.y / height);
    return exp(-dot(q, q));
}

float shadow(vec2 p, float offset, float blur)
{
    return 1.0 - smoothstep(-blur, blur, capsule(p - vec2(0.0, offset)));
}

void main()
{
    vec2 p = qt_TexCoord0 * area;
    float d = capsule(p);
    float inside = clamp(0.5 - d / fwidth(d), 0.0, 1.0);

    // Outside there is only shadow: under the glass it would darken what shows through.
    float shade = 0.30 * shadow(p, 10.0, 24.0) + 0.20 * shadow(p, 2.0, 6.0);
    vec4 outer = vec4(0.012, 0.016, 0.035, 1.0) * shade * (1.0 - inside);
    // Keep fwidth() above this branch; shadow-only pixels skip all wave, lobe and noise math.
    if (inside <= 0.0) {
        fragColor = outer * qt_Opacity;
        return;
    }

    // x from -0.5 to 0.5 across the capsule and y in capsule heights from its lower edge.
    vec2 q = vec2((p.x - pill.x) / pill.z - 0.5, (pill.y + pill.w - p.y) / pill.w);
    float x = q.x - drift;

    // Two depths of light: a deep blue pool that fills the lower half and, over it, the waves.
    float wave = 0.60 + 0.20 * sin(7.0 * x + phase) + 0.13 * sin(12.0 * x - 1.37 * phase + 1.9)
        + 0.07 * sin(21.0 * x + 0.73 * phase + 4.1);
    float qy = max(q.y, 0.0);
    float poolY = qy / max(0.95 * reach * (0.55 + 0.45 * wave), 0.02);
    float pool = exp(-poolY * poolY * 1.5);
    float crest = exp(-pow(qy / max(reach * wave, 0.02), 1.35) * 2.1);

    vec2 r = vec2(x, q.y);
    float a = lobe(r, 0.30 * sin(0.61 * phase), 0.22, 0.95 * reach);
    float b = lobe(r, -0.24 + 0.12 * sin(0.83 * phase + 2.1), 0.15, 0.70 * reach);
    float c = lobe(r, 0.27 + 0.11 * sin(0.71 * phase + 4.4), 0.17, 0.80 * reach);
    float gather = max(a, max(b, c));

    // The light falls off towards both ends, as if it came from the middle.
    float centre = 1.0 - smoothstep(0.24, 0.55, abs(q.x - 0.6 * drift));
    float deep = pool * (0.42 + 0.30 * gather) * mix(0.45, 1.0, centre);
    // The brightest part stays under the line of text, so that it can always be read.
    float under = 1.0 - 0.88 * smoothstep(0.14, 0.42, q.y);
    float light = crest * (0.30 + 0.70 * gather) * mix(0.30, 1.0, centre) * under;

    // The rim: thin, along the lower edge and brighter where the light gathers.
    float lower = smoothstep(0.62, 0.0, q.y);
    float rim = exp(d / 2.3) * lower * (0.25 + 0.85 * gather) * mix(0.15, 1.0, centre);

    vec3 hue = mix(AZURE, SKY, clamp(0.9 * b + 0.6 * c * a, 0.0, 1.0));
    vec3 colour = mix(DEEP, hue, clamp(light * 1.25, 0.0, 1.0));
    colour = mix(colour, WHITE, clamp(1.1 * rim + 0.5 * light * light, 0.0, 1.0));
    float strength = energy * (1.0 - (1.0 - deep) * (1.0 - light) * (1.0 - rim));

    // One step of 8 bits of noise, so that the falloff has no bands.
    float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
    strength = clamp(strength + noise / 255.0 * step(0.004, strength), 0.0, 1.0) * inside;

    fragColor = (vec4(colour, 1.0) * strength + outer) * qt_Opacity;
}
