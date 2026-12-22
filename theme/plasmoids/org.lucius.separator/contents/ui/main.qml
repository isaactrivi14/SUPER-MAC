// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

// Nimbo: a thin line, across the panel, between the applications and the trash.
PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property int thickness: 11

    preferredRepresentation: fullRepresentation
    fullRepresentation: Item {
        id: slot

        Layout.minimumWidth: root.vertical ? 0 : root.thickness
        Layout.maximumWidth: root.vertical ? Infinity : root.thickness
        Layout.minimumHeight: root.vertical ? root.thickness : 0
        Layout.maximumHeight: root.vertical ? root.thickness : Infinity
        Layout.fillWidth: root.vertical
        Layout.fillHeight: !root.vertical

        Rectangle {
            anchors.centerIn: parent
            width: root.vertical ? Math.round(slot.width * 0.7) : 1
            height: root.vertical ? 1 : Math.round(slot.height * 0.7)
            color: Qt.alpha(Kirigami.Theme.textColor, 0.16)
            Accessible.role: Accessible.Separator
        }
    }
}
