// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QProxyStyle>

class PopupGlass;
class WindowGlass;

/**
 * The style of the applications, with glass: another style draws everything, and this one only
 * changes what is behind the menus, the lists, the tooltips and the bars.
 *
 * Without blur it changes nothing but the shadow of the popups, so the other style has to look
 * right on its own.
 */
class CristalStyle : public QProxyStyle
{
    Q_OBJECT

public:
    /** Takes the style that draws the controls, and owns it from now on. */
    explicit CristalStyle(QStyle *controls, bool windowsOfGlass);

    using QProxyStyle::polish;
    using QProxyStyle::unpolish;
    void polish(QPalette &palette) override;
    void polish(QApplication *application) override;
    void polish(QWidget *widget) override;
    void unpolish(QApplication *application) override;
    void unpolish(QWidget *widget) override;

    int pixelMetric(PixelMetric metric, const QStyleOption *option, const QWidget *widget) const override;
    void drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;
    void drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;

private:
    PopupGlass *m_popups;
    WindowGlass *m_windows; // none in the programs whose windows stay solid
};
