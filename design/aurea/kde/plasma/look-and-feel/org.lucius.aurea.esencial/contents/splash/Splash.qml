import QtQuick 2.15
// Splash Áurea Esencial (contents/splash/Splash.qml del Look-and-Feel).
Rectangle {
    id: root
    property int stage: 0
    color: "#F7F7F2"
    Text {
        anchors.centerIn: parent
        text: "LUCIUS"
        color: "#000000"
        font.pixelSize: 48
        opacity: root.stage >= 1 ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 160 } }
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.verticalCenter
        anchors.topMargin: 40
        text: "Áurea Esencial"
        color: "#333333"
        font.pixelSize: 16
    }
}
