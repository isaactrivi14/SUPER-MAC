// SPDX-License-Identifier: GPL-3.0-or-later
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.config as KConfig
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.clock
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.calendar as PlasmaCalendar

// Cénit: the date and the time, with the letter of the menus, and the month with a click.
// KDE's clock turns its size into pixels with the millimetres of the monitor, so on a laptop
// it is half as big again as the menus.
PlasmoidItem {
    id: root

    /// «mar 22 dic»: the day and the month in the order of each language.
    readonly property string dateFormat: {
        const whole = Qt.locale().dateFormat(Locale.LongFormat);
        if (/[年년]/.test(whole)) {
            return whole.replace(/^.*[年년]\s*/, "").replace(/\s*dddd/, " ddd");
        }
        const dayAndMonth = whole.replace("dddd", "");
        return dayAndMonth.indexOf("M") < dayAndMonth.indexOf("d") ? "ddd MMM d" : "ddd d MMM";
    }
    readonly property string date: Qt.locale().toString(clock.dateTime, dateFormat)
    readonly property string time: Qt.locale().toString(clock.dateTime, Qt.locale().timeFormat(Locale.ShortFormat))

    preferredRepresentation: compactRepresentation
    toolTipMainText: Qt.locale().toString(clock.dateTime, Qt.locale().dateFormat(Locale.LongFormat))
    toolTipSubText: clock.timeZoneName

    // The panel marks it while it is open, as the rest of its items.
    compactRepresentation: MouseArea {
        property bool wasExpanded

        Layout.minimumWidth: Math.ceil(label.implicitWidth)
        Layout.maximumWidth: Layout.minimumWidth
        Layout.fillHeight: true
        activeFocusOnTab: true
        onPressed: wasExpanded = root.expanded
        onClicked: root.expanded = !wasExpanded

        Accessible.role: Accessible.Button
        Accessible.name: root.time
        Accessible.description: root.toolTipMainText
        Accessible.onPressAction: root.expanded = !root.expanded

        PlasmaComponents.Label {
            id: label

            anchors.fill: parent
            leftPadding: Kirigami.Units.largeSpacing
            rightPadding: Kirigami.Units.largeSpacing
            verticalAlignment: Text.AlignVCenter
            maximumLineCount: 1
            textFormat: Text.PlainText
            font.weight: Font.Medium
            font.features: ({ "tnum": 1 }) // the icons beside it stay still when the minute changes
            text: `${root.date}  ${root.time}`
        }
    }

    fullRepresentation: PlasmaCalendar.MonthView {
        id: month

        Layout.minimumWidth: Kirigami.Units.gridUnit * 18
        Layout.minimumHeight: Kirigami.Units.gridUnit * 18
        Layout.preferredWidth: Layout.minimumWidth
        Layout.preferredHeight: Layout.minimumHeight
        today: clock.dateTime
        firstDayOfWeek: Qt.locale().firstDayOfWeek
        borderOpacity: 0

        Connections {
            target: root

            function onExpandedChanged(): void {
                if (root.expanded) {
                    month.resetToToday();
                }
            }
        }
    }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: i18ndc("plasmashellprivateplugin", "applet category", "Date and Time") + "…"
            icon.name: "preferences-system-time"
            visible: KConfig.KAuthorized.authorizeControlModule("kcm_clock")
            onTriggered: KCMUtils.KCMLauncher.openSystemSettings("kcm_clock")
        }
    ]

    Clock {
        id: clock
    }
}
