// Áurea Noche: panel inferior flotante, 56 px. Día/Noche comparten geometría a propósito:
// cambiar de tema no debe mover la interfaz (transición atómica).
var panel = new Panel;
panel.location = "bottom"; panel.height = 56; panel.floating = true; panel.alignment = "center";
panel.addWidget("org.kde.plasma.kickoff");
panel.addWidget("org.kde.plasma.icontasks");
panel.addWidget("org.kde.plasma.systemtray");
panel.addWidget("org.kde.plasma.digitalclock");
panel.addWidget("org.kde.plasma.showdesktop");
