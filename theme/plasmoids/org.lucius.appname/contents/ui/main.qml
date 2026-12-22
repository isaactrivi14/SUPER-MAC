// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.ksvg as KSvg
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

// Cénit: the name of the application in use, in bold and with the margins of its menus,
// which come next.
PlasmoidItem {
    id: root

    /// Without a window in use it is the desktop, with the word that KDE has for it.
    readonly property string name: {
        const task = tasks.activeTask;
        if (!task.valid) {
            return i18ndc("kio6", "KFile System Bookmarks", "Desktop");
        }
        return tasks.data(task, TaskManager.AbstractTasksModel.AppName) || tasks.data(task, Qt.DisplayRole);
    }

    preferredRepresentation: fullRepresentation
    fullRepresentation: PlasmaComponents.Label {
        Layout.minimumWidth: Math.min(Math.ceil(implicitWidth), Kirigami.Units.gridUnit * 16)
        Layout.maximumWidth: Layout.minimumWidth
        Layout.fillHeight: true
        leftPadding: item.margins.left
        rightPadding: item.margins.right
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        maximumLineCount: 1
        textFormat: Text.PlainText
        font.weight: Font.Bold
        text: root.name
    }

    Plasmoid.status: PlasmaCore.Types.ActiveStatus

    KSvg.FrameSvgItem {
        id: item

        visible: false
        imagePath: "widgets/menubaritem"
        prefix: "normal"
    }

    TaskManager.TasksModel {
        id: tasks

        groupMode: TaskManager.TasksModel.GroupDisabled
    }
}
