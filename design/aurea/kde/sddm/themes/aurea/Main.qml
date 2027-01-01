import QtQuick 2.15
import QtQuick.Controls 2.15
// Áurea login: cristal denso 88% Día (224/255), foco inicial en contraseña, sin red.
Rectangle { width: 1920; height: 1080; color: "#DCE7F5"
  Image { anchors.fill: parent; source: "cielo-dia.svg" }
  Rectangle { anchors.centerIn: parent; width: 420; height: 320; radius: 24
    color: Qt.rgba(1,1,1,0.88); border.color: "#8A889F"; border.width: 1
    Column { anchors.centerIn: parent; spacing: 16
      Text { text: "LUCIUS"; color: "#151824"; font.pixelSize: 32 }
      TextField { id: user; placeholderText: "Usuario" }
      TextField { id: pass; placeholderText: "Contraseña"; echoMode: TextInput.Password; focus: true }
      Button { text: "Entrar"; onClicked: sddm.login(user.text, pass.text, sessionModel.lastIndex) }
    } } }
