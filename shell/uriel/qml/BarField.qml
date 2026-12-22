// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick

/// The question, in one line, with the text that says what Uriel is doing when it is empty.
FocusScope {
    id: field

    property alias text: input.text
    property alias readOnly: input.readOnly
    required property string placeholder

    signal accepted

    function selectAll() {
        input.selectAll();
    }

    implicitHeight: 40

    Text {
        anchors {
            fill: parent
            leftMargin: 4  // after the cursor
        }
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        visible: input.length === 0 && input.preeditText.length === 0
        text: field.placeholder
        textFormat: Text.PlainText
        color: "#dbe6fb"
        font: input.font
        Accessible.ignored: true
    }

    TextInput {
        id: input

        anchors.fill: parent
        focus: true
        activeFocusOnTab: true
        clip: true
        maximumLength: 4000
        verticalAlignment: TextInput.AlignVCenter
        selectByMouse: true
        color: "#f7faff"
        selectionColor: "#2f6fe8"
        selectedTextColor: "#ffffff"
        font.pixelSize: 16
        font.weight: Font.Medium
        cursorDelegate: Rectangle {
            width: 2
            radius: 1
            color: "#9fd6ff"
            visible: input.cursorVisible
        }
        Accessible.role: Accessible.EditableText
        Accessible.name: qsTr("Pregunta para Uriel")
        Accessible.description: field.placeholder
        onAccepted: field.accepted()
    }
}
