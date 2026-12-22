// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

/// The light inside the capsule and its shadow outside, drawn by the graphics card. Its
/// clock only runs while something moves.
ShaderEffect {
    id: aura

    required property AuraMotion motion
    /// The capsule, in the coordinates of this item.
    required property rect capsule

    readonly property real phase: motion.phase
    readonly property real energy: motion.energy
    readonly property real reach: motion.reach
    readonly property real drift: motion.drift
    readonly property size area: Qt.size(width, height)
    readonly property vector4d pill: Qt.vector4d(capsule.x, capsule.y, capsule.width, capsule.height)

    fragmentShader: "qrc:/qt/qml/Lucius/UrielBar/shaders/aura.frag.qsb"
    Accessible.ignored: true

    Timer {
        property double last: 0

        interval: aura.motion.interval
        repeat: true
        running: aura.motion.moving
        onRunningChanged: last = Date.now()
        onTriggered: {
            const now = Date.now();
            aura.motion.advance(now - last);
            last = now;
        }
    }
}
