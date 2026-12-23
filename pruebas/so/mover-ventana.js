// SPDX-License-Identifier: GPL-3.0-or-later
// Moves the window of the graphics test, because on Wayland a program cannot move its own one.
// KWin runs it only while the test lasts. The same path as window_move() of window_win32.c.
const id = "io.github.isaactrivi14.pruebas";
const start = Date.now();
const timer = new QTimer();
timer.interval = 8;  // more often than any usual screen, so each frame finds a new place
timer.timeout.connect(() => {
    const window = workspace.windowList().find((one) => one.resourceClass === id);
    if (!window) {
        return;
    }
    const seconds = (Date.now() - start) / 1000;
    const screen = workspace.clientArea(KWin.ScreenArea, window);
    const place = window.frameGeometry;
    const left = (screen.width - place.width) / 2;
    const top = (screen.height - place.height) / 2;
    place.x = Math.round(screen.x + left + left * 0.75 * Math.sin(seconds * 1.7));
    place.y = Math.round(screen.y + top + top * 0.75 * Math.sin(seconds * 2.3));
    window.frameGeometry = place;
});
timer.start();
