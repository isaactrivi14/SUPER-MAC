// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QProxyStyle>

class PopupGlass;
class WindowGlass;

/**
 * The style of the applications, with glass: another style draws everything, and this one only
 * changes what is behind the menus, the lists, the tooltips and the bars, besides some touches
 * that the other one cannot give (see Touches).
 *
 * Without blur there is no glass, and the other style has to look right on its own.
 */
class CristalStyle : public QProxyStyle
{
    Q_OBJECT
    Q_CLASSINFO("X-KDE-CustomElements", "true") // or the widgets of KDE do not ask for their own parts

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

    int styleHint(StyleHint hint, const QStyleOption *option, const QWidget *widget, QStyleHintReturn *more) const override;
    int pixelMetric(PixelMetric metric, const QStyleOption *option, const QWidget *widget) const override;
    QSize sizeFromContents(ContentsType type, const QStyleOption *option, const QSize &contents, const QWidget *widget) const override;
    QRect subControlRect(ComplexControl control, const QStyleOptionComplex *option, SubControl part, const QWidget *widget) const override;
    void drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;
    void drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;
    void drawComplexControl(ComplexControl control, const QStyleOptionComplex *option, QPainter *painter, const QWidget *widget) const override;

private Q_SLOTS:
    /** A location bar became a field to type in, or stopped being one. */
    void indentLocation();

private:
    PopupGlass *m_popups;
    WindowGlass *m_windows; // none in the programs whose windows stay solid
};
