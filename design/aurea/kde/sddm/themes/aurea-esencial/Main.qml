import QtQuick 2.15
import QtQuick.Controls 2.15
// Login SDDM Áurea Esencial: valores de theme.conf con respaldo del token
// (si la config falta, el greeter sigue legible). Sin red, sin tamaño fijo.
Rectangle {
    id: root
    anchors.fill: parent
    color: "#EDEDE6"
    property string variant: (typeof config !== "undefined" && config.variant) ? config.variant : "esencial"
    property color glassColor: (typeof config !== "undefined" && config.glassColor) ? config.glassColor : "#F2F2ED"
    property real glassOpacity: (typeof config !== "undefined" && config.glassOpacity) ? parseFloat(config.glassOpacity) : 1.0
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
        border.color: "#1A1A1A"; border.width: 1
        Column {
            anchors.centerIn: parent; spacing: 16; width: 320
            Text { text: "LUCIUS"; color: "#000000"; font.pixelSize: 32; anchors.horizontalCenter: parent.horizontalCenter }
            Text { text: "Áurea Esencial"; color: "#333333"; font.pixelSize: 14; anchors.horizontalCenter: parent.horizontalCenter }
            TextField { id: user; width: parent.width; placeholderText: "Usuario"; color: "#000000"; placeholderTextColor: "#333333"; focus: true
                Keys.onReturnPressed: pass.forceActiveFocus() }
            TextField { id: pass; width: parent.width; placeholderText: "Contraseña"; echoMode: TextInput.Password; color: "#000000"; placeholderTextColor: "#333333"
                Keys.onReturnPressed: root.doLogin() }
            Text { id: error; color: "#7A0030"; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }
            Button { text: "Entrar"; width: parent.width; onClicked: root.doLogin() }
        }
    }
}
