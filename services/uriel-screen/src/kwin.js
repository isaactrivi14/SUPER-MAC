// SPDX-License-Identifier: GPL-3.0-or-later
//
// Tells urield which windows there are and where (docs/asistente/PLAN.md, phase A2.3).
// urield loads this script in KWin and takes it out when it stops. It only looks: it never
// moves, closes or activates anything. After each change it sends the whole list, from the
// window at the bottom to the one on top, and changes that come together are sent once.

// The name on the session bus of the urield that loaded it, and which time it was.
const TARGET = "@TARGET@";
const VISIT = Number("@VISIT@");
const PATH = "/io/github/isaactrivi14/Uriel1/Windows";
const INTERFACE = "io.github.isaactrivi14.Uriel1.Windows";

// What can change in one window alone. Opening, closing and activating come from the workspace.
const CHANGES = [
    "captionChanged", "frameGeometryChanged", "clientGeometryChanged", "bufferGeometryChanged",
    "minimizedChanged", "hiddenChanged", "desktopsChanged", "activitiesChanged",
    "stackingOrderChanged", "windowClassChanged", "desktopFileNameChanged",
];

// Milliseconds to wait for the changes that come with another one, and between two lists while
// something does not stop changing, as a window that somebody drags. One list takes KWin less
// than half a millisecond with twenty windows.
const TOGETHER = 16;
const APART = 50;

let serial = 0;
let last = 0;
const timer = new QTimer();
timer.singleShot = true;

function area(rect) {
    return [rect.x, rect.y, rect.width, rect.height];
}

function kind(window) {
    if (window.inputMethod) {
        return "keyboard";
    }
    if (window.desktopWindow) {
        return "desktop";
    }
    if (window.dock) {
        return "panel";
    }
    if (window.popupWindow) {
        return "popup";
    }
    if (window.notification || window.criticalNotification || window.onScreenDisplay || window.splash) {
        return "notice";
    }
    return "window";
}

function visible(window) {
    const desktops = window.desktops;
    const activities = window.activities;
    return !window.minimized && !window.hidden
        && (desktops.length === 0 || desktops.indexOf(workspace.currentDesktop) >= 0)
        && (activities.length === 0 || activities.indexOf(workspace.currentActivity) >= 0);
}

function describe(window) {
    return {
        id: String(window.internalId),
        pid: window.pid,
        // Since Plasma 6.8, the title without what KWin adds to it, such as « <2>».
        title: window.captionNormal === undefined ? window.caption : window.captionNormal,
        app: window.desktopFileName || window.resourceClass,
        program: window.resourceClass,
        kind: kind(window),
        frame: area(window.frameGeometry),
        client: area(window.clientGeometry),
        buffer: area(window.bufferGeometry),
        active: window === workspace.activeWindow,
        visible: visible(window),
    };
}

function send() {
    serial += 1;
    last = Date.now();
    const windows = workspace.stackingOrder.filter(window => window && !window.deleted).map(describe);
    callDBus(TARGET, PATH, INTERFACE, "Update", JSON.stringify({visit: VISIT, serial: serial, windows: windows}));
}

function later() {
    if (!timer.active) {
        timer.interval = Math.max(TOGETHER, last + APART - Date.now());
        timer.start();
    }
}

function follow(window) {
    for (const change of CHANGES) {
        if (window[change]) {
            window[change].connect(later);
        }
    }
}

timer.timeout.connect(send);
workspace.windowAdded.connect(window => {
    follow(window);
    later();
});
workspace.windowRemoved.connect(later);
workspace.windowActivated.connect(later);
workspace.currentDesktopChanged.connect(later);
workspace.currentActivityChanged.connect(later);
workspace.stackingOrder.forEach(follow);
send();
