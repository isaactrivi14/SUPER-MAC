import QtQuick 2.15
// Splash Áurea Noche (contents/splash/Splash.qml del Look-and-Feel).
Rectangle {
    id: root
    property int stage: 0
    color: "#1E1B2E"
    Text {
        anchors.centerIn: parent
        text: "LUCIUS"
        color: "#F4F2FB"
        font.pixelSize: 48
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 160 } }
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.verticalCenter
        anchors.topMargin: 40
        text: "Áurea Noche"
        color: "#B9B5CC"
        font.pixelSize: 16
    }
}
