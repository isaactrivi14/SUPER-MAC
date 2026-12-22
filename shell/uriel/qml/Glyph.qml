// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Shapes

/// One of the line glyphs of Áurea (tools/aurea_kit.py and tools/aurea_glyphs.py), drawn on
/// their grid of 16 px.
Item {
    id: glyph

    property string name
    property color color: "white"
    readonly property var paths: ({
        "plus": "M8 3.25v9.5M3.25 8h9.5",
        "window": "M4 2.75h8a2.25 2.25 0 0 1 2.25 2.25v6A2.25 2.25 0 0 1 12 13.25H4A2.25 2.25 0 0 1 1.75 11V5"
            + "A2.25 2.25 0 0 1 4 2.75ZM1.75 6h12.5",
        "microphone": "M8 1.75a2.5 2.5 0 0 1 2.5 2.5v3a2.5 2.5 0 0 1-5 0v-3a2.5 2.5 0 0 1 2.5-2.5Z"
            + "M3.25 7.75a4.75 4.75 0 0 0 9.5 0M8 12.5v1.75",
        "cross": "M4.25 4.25l7.5 7.5M11.75 4.25l-7.5 7.5"
    })

    readonly property real size: 20

    implicitWidth: size
    implicitHeight: size
    Accessible.ignored: true

    // The window leaves the graphics card when it hides, and then Qt does not draw a Shape
    // again: every time that the window shows, the glyph is a new one.
    Loader {
        anchors.fill: parent
        active: glyph.Window.visibility !== Window.Hidden
        sourceComponent: Shape {
            preferredRendererType: Shape.CurveRenderer

            ShapePath {
                fillColor: "transparent"
                strokeColor: glyph.color
                strokeWidth: 1.5
                capStyle: ShapePath.RoundCap
                joinStyle: ShapePath.RoundJoin
                scale: Qt.size(glyph.size / 16, glyph.size / 16)

                PathSvg {
                    path: glyph.paths[glyph.name] ?? ""
                }
            }
        }
    }
}
