// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QQuickView>

class BarController;

/**
 * The surface of the bar: a layer of Wayland above every window, at the bottom of the screen
 * in use. It is only on screen while the state is not hidden, and when it leaves it drops
 * its scene and its graphics context.
 */
class BarWindow : public QQuickView
{
    Q_OBJECT

public:
    BarWindow(BarController *controller, bool demo);

private:
    void follow();
    void readBlur();
    Q_SLOT void updateRegions();

    BarController *const m_controller;
};
