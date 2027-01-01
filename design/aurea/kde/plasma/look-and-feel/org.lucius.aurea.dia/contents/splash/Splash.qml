import QtQuick 2.15
// Splash Áurea Día (contents/splash/Splash.qml del Look-and-Feel).
Rectangle {
    id: root
    property int stage: 0
    color: "#F7F8FC"
    Text {
        anchors.centerIn: parent
        text: "LUCIUS"
        color: "#151824"
        font.pixelSize: 48
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 160 } }
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.verticalCenter
        anchors.topMargin: 40
        text: "Áurea Día"
        color: "#545968"
        font.pixelSize: 16
    }
}
