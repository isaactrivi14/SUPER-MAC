// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick

/// The bar where people talk to Uriel: a capsule of dark glass with light at the bottom. The
/// item is bigger than the capsule, to leave room for the shadow and the hints.
Item {
    id: bar

    required property BarController controller
    property bool demo: false
    property bool reducedMotion: MotionPreference.reduced
    /// Whether the compositor blurs what is behind. Without it, the glass is opaque: the text
    /// of a window would show through and mix with the one of the bar.
    property bool blurred: true
    property alias text: field.text
    readonly property rect pill: Qt.rect(glass.x, glass.y, glass.width, glass.height)
    readonly property AuraMotion motion: motion
    readonly property bool busy: controller.state === BarController.Listening || controller.state === BarController.Thinking
    /// Somebody pressed Enter and there is nobody to answer yet.
    property bool unanswered: false

    implicitWidth: Math.min(640, Screen.width - 48) + 72
    implicitHeight: 60 + 40 + 36

    Keys.onEscapePressed: controller.cancel()

    Connections {
        target: bar.controller

        function onStateChanged() {
            bar.unanswered = false;
            if (bar.controller.state === BarController.Idle) {
                field.selectAll();
                field.forceActiveFocus();
            } else if (bar.busy) {
                bar.Accessible.announce(field.placeholder);
            }
        }
    }

    AuraMotion {
        id: motion

        mode: bar.controller.state
        level: bar.controller.level
        reduced: bar.reducedMotion
    }

    Rectangle {
        id: glass

        anchors {
            fill: parent
            leftMargin: 36
            rightMargin: 36
            topMargin: 40
            bottomMargin: 36
        }
        radius: height / 2
        color: Qt.rgba(18 / 255, 22 / 255, 32 / 255, bar.blurred ? 0.72 : 1)
    }

    Aura {
        anchors.fill: parent
        motion: motion
        capsule: bar.pill
    }

    Rectangle {
        anchors.fill: glass
        radius: glass.radius
        color: "transparent"
        border.width: 1
        border.color: Qt.rgba(160 / 255, 210 / 255, 1, 0.28)
    }

    BarButton {
        id: add

        objectName: "add"
        anchors {
            left: glass.left
            leftMargin: 10
            verticalCenter: glass.verticalCenter
        }
        glyph: "plus"
        text: qsTr("Añadir archivos")
        enabled: bar.controller.controls.includes("add")
        onClicked: bar.controller.addPressed()
    }

    BarButton {
        id: context

        objectName: "context"
        anchors {
            left: add.right
            verticalCenter: glass.verticalCenter
        }
        glyph: "window"
        text: qsTr("Incluir la ventana activa")
        enabled: bar.controller.controls.includes("context")
        onClicked: bar.controller.contextPressed()
    }

    BarField {
        id: field

        objectName: "field"
        anchors {
            left: context.right
            leftMargin: 8
            right: microphone.left
            rightMargin: 8
            verticalCenter: glass.verticalCenter
        }
        focus: true
        readOnly: bar.controller.state === BarController.Thinking
        placeholder: {
            switch (bar.controller.state) {
            case BarController.Listening:
                return qsTr("Te escucho…");
            case BarController.Thinking:
                return qsTr("Pensando…");
            default:
                return qsTr("Pedir a Uriel…");
            }
        }
        onTextChanged: bar.unanswered = false
        onAccepted: {
            if (bar.controller.submit(text)) {
                text = "";
            } else if (text.trim().length > 0 && !bar.controller.controls.includes("ask")) {
                bar.unanswered = true;
                bar.Accessible.announce(hint.text);
            }
        }
    }

    BarButton {
        id: microphone

        objectName: "microphone"
        anchors {
            right: close.left
            verticalCenter: glass.verticalCenter
        }
        glyph: "microphone"
        text: checked ? qsTr("Dejar de escuchar") : qsTr("Hablar")
        checked: bar.controller.state === BarController.Listening
        enabled: bar.controller.controls.includes("microphone") && bar.controller.state !== BarController.Thinking
        onClicked: bar.controller.microphonePressed()
    }

    BarButton {
        id: close

        objectName: "close"
        anchors {
            right: glass.right
            rightMargin: 10
            verticalCenter: glass.verticalCenter
        }
        glyph: "cross"
        text: bar.busy ? qsTr("Cancelar") : qsTr("Cerrar")
        onClicked: bar.controller.cancel()
    }

    Hint {
        id: hint

        readonly property BarButton button: [add, context, microphone, close].find(candidate => candidate.hovered || candidate.visualFocus) ?? null

        objectName: "hint"
        target: bar.unanswered ? field : button
        text: {
            if (bar.unanswered) {
                return qsTr("Uriel todavía no responde desde aquí");
            }
            if (!button) {
                return "";
            }
            return button.enabled ? button.text : qsTr("%1 (todavía no disponible)").arg(button.text);
        }
        delay: bar.unanswered ? 0 : 500
        x: target ? Math.max(0, Math.min(bar.width - width, target.x + (target.width - width) / 2)) : 0
        y: glass.y - height - 8
    }

    Loader {
        active: bar.demo
        sourceComponent: Demo {
            controller: bar.controller
        }
    }
}
