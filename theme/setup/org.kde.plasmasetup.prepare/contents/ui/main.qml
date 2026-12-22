// SPDX-License-Identifier: GPL-3.0-or-later
// The page «Before we get started…» of KDE's first-boot wizard, with the two looks of LUCIUS.
// The one of KDE has a switch that brings the theme of Fedora, and the new account keeps it.
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasmasetup.components as PlasmaSetupComponents

PlasmaSetupComponents.SetupModule {
    id: root

    /*! The theme that somebody has just chosen, before the colours change. */
    property string chosen

    // The account gets a copy of the settings when it is created: the theme has to be there.
    nextEnabled: applying.connectedSources.length === 0

    function choose(theme: string): void {
        root.chosen = theme;
        applying.connectSource(`plasma-apply-lookandfeel --apply ${theme}`);
    }

    P5Support.DataSource {
        id: applying
        engine: "executable"
        onNewData: source => disconnectSource(source)
    }

    contentItem: ColumnLayout {
        id: page

        readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
        readonly property string current: root.chosen || (page.dark ? "org.lucius.aurea.noche" : "org.lucius.aurea")

        ColumnLayout {
            Layout.alignment: Qt.AlignCenter
            Layout.maximumWidth: root.cardWidth
            spacing: Kirigami.Units.gridUnit

            RowLayout {
                spacing: Kirigami.Units.gridUnit

                LookCard {
                    theme: "org.lucius.aurea"
                    text: i18nd("lucius", "Day")
                }
                LookCard {
                    theme: "org.lucius.aurea.noche"
                    text: i18nd("lucius", "Night")
                }
            }

            Label {
                Layout.fillWidth: true
                text: i18nd("lucius", "You can change it at any time in System Settings.")
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
            }
        }
    }

    component LookCard: AbstractButton {
        id: card

        required property string theme
        readonly property int ring: 3
        readonly property int corner: 10

        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.maximumWidth: Kirigami.Units.gridUnit * 14

        enabled: root.nextEnabled
        padding: ring + 3
        spacing: Kirigami.Units.largeSpacing
        checkable: true
        checked: page.current === card.theme
        autoExclusive: true
        Accessible.role: Accessible.RadioButton

        onClicked: root.choose(card.theme)
        Keys.onEnterPressed: click()
        Keys.onReturnPressed: click()

        background: Item {
            Rectangle {
                width: parent.width
                height: picture.height + 2 * card.padding
                radius: card.corner + card.padding
                color: "transparent"
                border.width: card.checked || card.visualFocus || card.hovered ? card.ring : 0
                border.color: card.checked || card.visualFocus ? Kirigami.Theme.highlightColor : Qt.alpha(Kirigami.Theme.textColor, 0.2)
            }
        }

        contentItem: ColumnLayout {
            spacing: card.spacing

            Kirigami.ShadowedImage {
                id: picture
                Layout.fillWidth: true
                Layout.preferredHeight: width * 9 / 16
                radius: card.corner
                shadow.size: 16
                shadow.yOffset: 3
                shadow.color: Qt.rgba(0, 0, 0, 0.25)
                source: `file:///usr/share/plasma/look-and-feel/${card.theme}/contents/previews/preview.png`
                sourceSize: Qt.size(640, 360)
                fillMode: Image.PreserveAspectCrop
            }

            Label {
                Layout.fillWidth: true
                text: card.text
                horizontalAlignment: Text.AlignHCenter
                font.weight: card.checked ? Font.DemiBold : Font.Normal
            }
        }
    }
}
