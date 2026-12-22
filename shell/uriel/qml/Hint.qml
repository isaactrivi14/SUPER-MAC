// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick

/// A short text above the bar about one of its parts.
Rectangle {
    id: hint

    /// The part that it is about; null hides it.
    property Item target: null
    property string text
    /// Time before it shows, in milliseconds.
    property int delay: 500

    implicitWidth: label.implicitWidth + 20
    implicitHeight: 26
    radius: 13
    color: "#f2121620"
    border.width: 1
    border.color: "#47a0d2ff"
    visible: false

    onTargetChanged: visible = false

    Timer {
        interval: hint.delay
        running: hint.target !== null && !hint.visible
        onTriggered: hint.visible = true
    }

    Text {
        id: label

        anchors.centerIn: parent
        text: hint.text
        textFormat: Text.PlainText
        color: "#f7faff"
        font.pixelSize: 12
        font.weight: Font.Medium
    }
}
