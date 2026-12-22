// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import QtQuick
import QtQuick.Templates as T

/// A round button of the bar, with only a glyph. Its text is what screen readers say and what
/// the hint shows.
T.AbstractButton {
    id: button

    required property string glyph

    implicitWidth: 40
    implicitHeight: 40
    padding: 10
    hoverEnabled: true
    focusPolicy: Qt.TabFocus
    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.description: enabled ? "" : qsTr("Todavía no disponible")

    contentItem: Glyph {
        name: button.glyph
        color: Qt.rgba(1, 1, 1, button.enabled ? 0.96 : 0.42)
    }
    background: Rectangle {
        radius: height / 2
        color: Qt.rgba(1, 1, 1, button.down ? 0.24 : button.checked ? 0.20 : button.hovered ? 0.13 : 0)
        border.width: button.visualFocus ? 2 : 0
        border.color: "#bfe4ff"
    }
}
