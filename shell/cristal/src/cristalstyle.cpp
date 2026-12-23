// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "cristalstyle.h"

#include "glass.h"
#include "popupglass.h"
#include "windowglass.h"

#include <QApplication>
#include <QMainWindow>
#include <QMenu>
#include <QStyleOption>

CristalStyle::CristalStyle(QStyle *controls, bool windowsOfGlass)
    : QProxyStyle(controls)
    , m_popups(new PopupGlass(this))
    , m_windows(windowsOfGlass ? new WindowGlass(this) : nullptr)
{
}

void CristalStyle::polish(QPalette &palette)
{
    QProxyStyle::polish(palette);
    // KDE paints the icons of the places in the accent colour, and takes it from the background of
    // what is selected. Áurea Noche has a lighter one for what goes over a dark surface.
    for (const auto group : {QPalette::Active, QPalette::Inactive, QPalette::Disabled}) {
        palette.setColor(group, QPalette::Accent, palette.color(group, QPalette::Link));
    }
}

void CristalStyle::polish(QApplication *application)
{
    QProxyStyle::polish(application);
    // KWin says that it can blur a moment after the first question, so that the first menu of the
    // program does not find out too late, it is asked now.
    Cristal::blurs();
    if (m_windows) {
        application->installEventFilter(m_windows);
    }
}

void CristalStyle::unpolish(QApplication *application)
{
    if (m_windows) {
        application->removeEventFilter(m_windows);
    }
    QProxyStyle::unpolish(application);
}

void CristalStyle::polish(QWidget *widget)
{
    QProxyStyle::polish(widget);
    if (qobject_cast<QMenu *>(widget) || widget->inherits("QComboBoxPrivateContainer")) {
        m_popups->add(widget, Cristal::menuRadius);
    } else if (widget->inherits("QTipLabel")) {
        m_popups->add(widget, Cristal::tooltipRadius);
    } else if (auto window = qobject_cast<QMainWindow *>(widget); window && m_windows) {
        m_windows->adopt(window);
    }
}

void CristalStyle::unpolish(QWidget *widget)
{
    m_popups->remove(widget);
    if (m_windows) {
        m_windows->release(widget);
    }
    QProxyStyle::unpolish(widget);
}

int CristalStyle::pixelMetric(PixelMetric metric, const QStyleOption *option, const QWidget *widget) const
{
    // The text of a tooltip needs room beside the rounded corners.
    return metric == PM_ToolTipLabelFrameWidth ? 6 : QProxyStyle::pixelMetric(metric, option, widget);
}

void CristalStyle::drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const
{
    switch (element) {
    case PE_PanelMenu:
    case PE_PanelTipLabel:
        if (const int radius = m_popups->radiusOfGlass(widget)) {
            Cristal::paintPopup(painter, option->rect, radius, option->palette);
            return;
        }
        break;
    case PE_FrameMenu: // the rim is a part of the glass
        if (m_popups->radiusOfGlass(widget)) {
            return;
        }
        break;
    case PE_PanelMenuBar:
    case PE_PanelToolBar:
    case PE_PanelStatusBar:
        if (m_windows && m_windows->isBehind(widget)) {
            return;
        }
        break;
    default:
        break;
    }
    QProxyStyle::drawPrimitive(element, option, painter, widget);
}

void CristalStyle::drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const
{
    switch (element) {
    case CE_ShapedFrame: // the list of a combo box is a frame
        if (const int radius = m_popups->radiusOfGlass(widget)) {
            Cristal::paintPopup(painter, option->rect, radius, option->palette);
            return;
        }
        break;
    case CE_ToolBar:
    case CE_MenuBarEmptyArea:
        if (m_windows && m_windows->isBehind(widget)) {
            return;
        }
        break;
    default:
        break;
    }
    QProxyStyle::drawControl(element, option, painter, widget);
}
