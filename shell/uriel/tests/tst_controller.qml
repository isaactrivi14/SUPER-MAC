// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import Lucius.UrielBar
import QtTest

/// The states of the bar and what moves it from one to another.
TestCase {
    id: test

    name: "Controller"

    BarController {
        id: bar

        controls: ["ask"]
    }

    SignalSpy {
        id: cancelled

        target: bar
        signalName: "cancelled"
    }

    SignalSpy {
        id: submitted

        target: bar
        signalName: "submitted"
    }

    function init() {
        bar.state = BarController.Hidden;
        cancelled.clear();
        submitted.clear();
    }

    function test_toggle_data() {
        return [
            { tag: "hidden", from: BarController.Hidden, to: BarController.Idle, cancels: 0 },
            { tag: "idle", from: BarController.Idle, to: BarController.Hidden, cancels: 0 },
            { tag: "listening", from: BarController.Listening, to: BarController.Hidden, cancels: 1 },
            // The cancel button stays at hand while Uriel works.
            { tag: "thinking", from: BarController.Thinking, to: BarController.Thinking, cancels: 0 }
        ];
    }

    function test_toggle(data) {
        bar.state = data.from;
        bar.toggle();
        compare(bar.state, data.to);
        compare(cancelled.count, data.cancels);
    }

    function test_cancel_data() {
        return [
            { tag: "hidden", from: BarController.Hidden, to: BarController.Hidden, cancels: 0 },
            { tag: "idle", from: BarController.Idle, to: BarController.Hidden, cancels: 0 },
            { tag: "listening", from: BarController.Listening, to: BarController.Idle, cancels: 1 },
            { tag: "thinking", from: BarController.Thinking, to: BarController.Idle, cancels: 1 }
        ];
    }

    function test_cancel(data) {
        bar.state = data.from;
        bar.cancel();
        compare(bar.state, data.to);
        compare(cancelled.count, data.cancels);
    }

    function test_submit() {
        verify(!bar.submit("hola"), "hidden");
        bar.state = BarController.Idle;
        verify(!bar.submit("   "), "empty");
        verify(bar.submit("  ¿qué hora es? "));
        compare(submitted.count, 1);
        compare(submitted.signalArguments[0][0], "¿qué hora es?");
        // Whoever answers decides when it is thinking.
        compare(bar.state, BarController.Idle);
        bar.state = BarController.Thinking;
        verify(!bar.submit("otra"), "one question at a time");
        bar.state = BarController.Idle;
        bar.controls = [];
        verify(!bar.submit("otra"), "nobody answers");
        bar.controls = ["ask"];
        compare(submitted.count, 1);
    }

    function test_level() {
        bar.state = BarController.Idle;
        bar.level = 0.5;
        compare(bar.level, 0);
        bar.state = BarController.Listening;
        bar.level = 0.5;
        compare(bar.level, 0.5);
        bar.level = 7;
        compare(bar.level, 1);
        bar.level = -1;
        compare(bar.level, 0);
        bar.level = 0.8;
        bar.level = NaN;
        compare(bar.level, 0);
        bar.level = 0.8;
        bar.state = BarController.Thinking;
        compare(bar.level, 0);
    }
}
