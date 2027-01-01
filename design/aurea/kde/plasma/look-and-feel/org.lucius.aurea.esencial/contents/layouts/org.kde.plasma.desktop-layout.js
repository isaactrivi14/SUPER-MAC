// Áurea Esencial: panel inferior fijo (Esencial: opaco, sin blur), 64 px. Día/Noche comparten geometría a propósito:
// cambiar de tema no debe mover la interfaz (transición atómica).
var panel = new Panel;
panel.location = "bottom"; panel.height = 64; panel.floating = false; panel.alignment = "center";
panel.addWidget("org.kde.plasma.kickoff");
panel.addWidget("org.kde.plasma.icontasks");
panel.addWidget("org.kde.plasma.systemtray");
panel.addWidget("org.kde.plasma.digitalclock");
