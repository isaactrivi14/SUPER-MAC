// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import Lucius.UrielBar
import QtTest

/// The numbers of the aura: when they move, how fast and within what limits.
TestCase {
    id: test

    name: "Motion"

    readonly property var visibleStates: [
        { tag: "idle", mode: BarController.Idle },
        { tag: "listening", mode: BarController.Listening },
        { tag: "thinking", mode: BarController.Thinking }
    ]

    AuraMotion {
        id: motion
    }

    function init() {
        motion.mode = BarController.Hidden;
        motion.level = 0;
        motion.reduced = false;
        motion.phase = 0;
    }

    /// Runs the clock, stops where the bar would stop it and returns the seconds it ran.
    function run(seconds: real): real {
        let elapsed = 0;
        while (elapsed < seconds && motion.moving) {
            motion.advance(motion.interval);
            elapsed += motion.interval / 1000;
        }
        return elapsed;
    }

    function test_hidden_does_not_move() {
        verify(!motion.moving);
        motion.mode = BarController.Thinking;
        verify(motion.moving);
        motion.mode = BarController.Hidden;
        verify(!motion.moving);
    }

    function test_frames_per_second_data() {
        return visibleStates;
    }

    function test_frames_per_second(data) {
        motion.mode = data.mode;
        verify(1000 / motion.interval <= 60, `${1000 / motion.interval}`);
    }

    function test_idle_rests() {
        motion.mode = BarController.Idle;
        const seconds = run(60);
        verify(!motion.moving);
        verify(seconds >= motion.restAfter / 1000 && seconds < motion.restAfter / 1000 + 12, `${seconds} s`);
        verify(motion.energy > 0.3, "the light stays on");
        motion.mode = BarController.Listening;
        verify(motion.moving);
    }

    function test_listening_and_thinking_go_on() {
        for (const mode of [BarController.Listening, BarController.Thinking]) {
            motion.mode = mode;
            run(60);
            verify(motion.moving);
        }
    }

    function test_the_voice_makes_the_light_grow() {
        motion.mode = BarController.Listening;
        run(2);
        const energy = motion.energy;
        const reach = motion.reach;
        motion.level = 1;
        run(0.3);
        verify(motion.energy > energy + 0.25, `${energy} → ${motion.energy}`);
        verify(motion.reach > reach + 0.3, `${reach} → ${motion.reach}`);
    }

    function test_thinking_pulses_and_shifts() {
        motion.mode = BarController.Thinking;
        run(3);
        let energy = [1, 0];
        let drift = [1, -1];
        for (let i = 0; i < 4 * 60; i++) {
            motion.advance(1000 / 60);
            energy = [Math.min(energy[0], motion.energy), Math.max(energy[1], motion.energy)];
            drift = [Math.min(drift[0], motion.drift), Math.max(drift[1], motion.drift)];
        }
        verify(energy[1] - energy[0] > 0.2, `energy ${energy}`);
        verify(drift[0] < -0.2 && drift[1] > 0.2, `drift ${drift}`);
    }

    function test_reduced_motion_data() {
        return visibleStates;
    }

    function test_reduced_motion(data) {
        motion.reduced = true;
        motion.mode = data.mode;
        const seconds = run(20);
        verify(!motion.moving, "nothing goes on moving");
        verify(seconds < 3, `${seconds} s`);
        compare(motion.phase, 0);
        compare(motion.drift, 0);
        verify(motion.energy > 0.3);
    }

    function test_no_jumps() {
        // Every change of state and of voice, frame by frame.
        let before = { energy: 0, reach: motion.reach, drift: 0, phase: 0 };
        for (const [mode, level] of [[BarController.Idle, 0], [BarController.Listening, 1], [BarController.Listening, 0],
                                     [BarController.Thinking, 0], [BarController.Listening, 1], [BarController.Idle, 0]]) {
            motion.mode = mode;
            motion.level = level;
            for (let i = 0; i < 90; i++) {
                motion.advance(1000 / 60);
                verify(motion.energy >= 0 && motion.energy <= 1, `energy ${motion.energy}`);
                verify(Math.abs(motion.energy - before.energy) < 0.13, `energy ${before.energy} → ${motion.energy}`);
                verify(Math.abs(motion.reach - before.reach) < 0.13, `reach ${before.reach} → ${motion.reach}`);
                verify(Math.abs(motion.drift - before.drift) < 0.03, `drift ${before.drift} → ${motion.drift}`);
                verify(motion.phase - before.phase < 0.06, `phase ${before.phase} → ${motion.phase}`);
                before = { energy: motion.energy, reach: motion.reach, drift: motion.drift, phase: motion.phase };
            }
        }
    }

    function test_a_late_frame_does_not_leap() {
        motion.mode = BarController.Thinking;
        run(2);
        const phase = motion.phase;
        motion.advance(60000);
        verify(motion.phase - phase < 0.2);
        motion.advance(-5000);
        verify(motion.phase >= phase);
    }
}
