import QtQuick 2.15
import QtQuick.Controls 2.15
// Login SDDM Áurea Noche: valores de theme.conf con respaldo del token
// (si la config falta, el greeter sigue legible). Sin red, sin tamaño fijo.
Rectangle {
    id: root
    anchors.fill: parent
    color: "#141126"
    property string variant: (typeof config !== "undefined" && config.variant) ? config.variant : "noche"
    property color glassColor: (typeof config !== "undefined" && config.glassColor) ? config.glassColor : "#1B1826"
    property real glassOpacity: (typeof config !== "undefined" && config.glassOpacity) ? parseFloat(config.glassOpacity) : 0.82
    Image { anchors.fill: parent; source: "cielo.svg"; fillMode: Image.PreserveAspectCrop }
    function doLogin() {
        var idx = sessionModel.lastIndex;
        if (idx < 0) idx = 0;
        sddm.login(user.text, pass.text, idx);
    }
    Connections {
        target: sddm
        function onLoginFailed() { error.text = "Usuario o contraseña incorrectos"; pass.text = ""; pass.forceActiveFocus(); }
        function onLoginSucceeded() { error.text = ""; }
    }
    Rectangle {
        anchors.centerIn: parent; width: 420; height: 360; radius: 24
        color: Qt.rgba(root.glassColor.r, root.glassColor.g, root.glassColor.b, root.glassOpacity)
        border.color: "#6E7699"; border.width: 1
        Column {
            anchors.centerIn: parent; spacing: 16; width: 320
            Text { text: "LUCIUS"; color: "#F4F2FB"; font.pixelSize: 32; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Áurea Noche"; color: "#B9B5CC"; font.pixelSize: 14; anchors.horizontalCenter: parent.horizontalCenter }
            TextField { id: user; width: parent.width; placeholderText: "Usuario"; color: "#F4F2FB"; placeholderTextColor: "#B9B5CC"; focus: true
                Keys.onReturnPressed: pass.forceActiveFocus() }
            TextField { id: pass; width: parent.width; placeholderText: "Contraseña"; echoMode: TextInput.Password; color: "#F4F2FB"; placeholderTextColor: "#B9B5CC"
                Keys.onReturnPressed: root.doLogin() }
            Text { id: error; color: "#FF95A5"; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }
            Button { text: "Entrar"; width: parent.width; onClicked: root.doLogin() }
        }
    }
}
