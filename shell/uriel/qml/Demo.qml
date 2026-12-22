// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

/// Plays the part of the assistant, to try the bar alone: the microphone hears a made-up
/// voice and a question makes it think for four seconds.
Item {
    id: demo

    required property BarController controller

    Connections {
        target: demo.controller

        function onSubmitted() {
            demo.controller.state = BarController.Thinking;
        }
        function onMicrophonePressed() {
            demo.controller.state = demo.controller.state === BarController.Listening ? BarController.Idle
                                                                                     : BarController.Listening;
        }
    }

    Timer {
        interval: 4000
        running: demo.controller.state === BarController.Thinking
        onTriggered: demo.controller.state = BarController.Idle
    }

    Timer {
        property real t: 0

        interval: 33
        repeat: true
        running: demo.controller.state === BarController.Listening
        onTriggered: {
            t += interval / 1000;
            // Words are fast bumps and phrases, slow ones with silences between them.
            const phrase = Math.max(0, Math.sin(t * 1.3) + 0.35);
            demo.controller.level = Math.min(1, phrase * (0.35 + 0.65 * Math.abs(Math.sin(t * 7.1) * Math.sin(t * 3.7))));
        }
    }
}
