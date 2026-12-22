// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQml

/// The numbers behind the aura. Whoever owns it calls advance() while `moving` is true;
/// when it is false, nothing changes and nothing has to be drawn again.
QtObject {
    id: motion

    /// One of BarController's states.
    property int mode: BarController.Hidden
    /// How loud the voice is, from 0 to 1. It counts while listening.
    property real level: 0
    /// Without waves, pulse or shift: only the brightness changes.
    property bool reduced: false
    /// Calm time, in milliseconds, before the light of the idle state stops to save battery.
    property int restAfter: 12000

    readonly property bool moving: mode !== BarController.Hidden && !settled
    /// Time between frames, in milliseconds: 20 per second at rest and under 60 otherwise.
    readonly property int interval: mode === BarController.Idle ? 50 : 17

    // What the shader draws.
    property real phase: 0
    readonly property real energy: Math.min(1, glow + pulse * 0.14 * Math.sin(beat))
    readonly property real reach: spread + pulse * 0.08 * Math.sin(beat)
    readonly property real drift: pulse * 0.24 * Math.sin(beat / 2)

    property bool settled: false
    property real glow: 0
    property real spread: 0.4
    property real voice: 0
    property real pace: 0
    property real pulse: 0
    property real beat: 0
    property real calm: 0

    onModeChanged: {
        calm = 0;
        settled = false;
        if (mode === BarController.Hidden) {
            // The next time, the light grows from nothing.
            glow = 0;
            spread = 0.4;
            voice = 0;
            pace = 0;
            pulse = 0;
            beat = 0;
        }
    }
    onLevelChanged: settled = false
    onReducedChanged: settled = false

    function approach(value: real, target: real, seconds: real, dt: real): real {
        const next = target + (value - target) * Math.exp(-dt / seconds);
        return Math.abs(next - target) < 0.002 ? target : next;
    }

    function advance(milliseconds: real) {
        const dt = Math.min(Math.max(milliseconds, 0), 100) / 1000;
        const listening = mode === BarController.Listening;
        const thinking = mode === BarController.Thinking;
        calm += dt * 1000;

        // The voice rises fast and falls slowly, like the needle of a meter.
        const loudness = listening ? level : 0;
        voice = approach(voice, loudness, reduced ? 0.35 : loudness > voice ? 0.05 : 0.22, dt);

        const resting = !listening && !thinking && calm >= restAfter;
        const speed = reduced || resting ? 0 : listening ? 1.5 + 1.5 * voice : thinking ? 1.2 : 0.4;
        pace = approach(pace, speed, resting ? 1.2 : 0.4, dt);
        phase += pace * dt;

        const beating = thinking && !reduced ? 1 : 0;
        pulse = approach(pulse, beating, 0.35, dt);
        // One pulse every 1.7 seconds, and one trip to each side every two.
        beat = pulse > 0 ? beat + dt * 2 * Math.PI / 1.7 : 0;

        const brightness = listening ? 0.60 + 0.40 * voice : thinking ? 0.78 : 0.42;
        const height = listening ? 0.62 + 0.50 * voice : thinking ? 0.74 : 0.46;
        glow = approach(glow, brightness, 0.16, dt);
        spread = approach(spread, height, 0.16, dt);

        settled = pace === 0 && pulse === 0 && voice === loudness && glow === brightness && spread === height
            && (reduced || resting);
    }
}
