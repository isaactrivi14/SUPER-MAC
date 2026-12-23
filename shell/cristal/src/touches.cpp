// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "touches.h"

#include <QAbstractScrollArea>
#include <QComboBox>
#include <QDockWidget>
#include <QLayout>
#include <QMainWindow>
#include <QScrollArea>
#include <QStyleOptionSlider>
#include <QTimer>

namespace
{
constexpr int besidePlaces = 10;
constexpr int beforeLocation = 8;

/** The margins of a scroll area are only for the classes made from it. */
struct ScrollArea : QAbstractScrollArea
{
    static void setMargins(QAbstractScrollArea *area, const QMargins &margins)
    {
        constexpr void (QAbstractScrollArea::*set)(const QMargins &) = &ScrollArea::setViewportMargins;
        (area->*set)(margins);
    }
};
}

std::optional<QStyleOptionToolButton> Touches::raised(const QStyleOption *option)
{
    const auto button = qstyleoption_cast<const QStyleOptionToolButton *>(option);
    if (!button || button->features != QStyleOptionToolButton::None || button->state.testFlag(QStyle::State_AutoRaise)) {
        return std::nullopt;
    }
    QStyleOptionToolButton told(*button);
    told.features = QStyleOptionToolButton::PopupDelay;
    return told;
}

std::optional<QStyleOptionButton> Touches::ordinary(const QStyleOption *option)
{
    const auto button = qstyleoption_cast<const QStyleOptionButton *>(option);
    if (!button || !button->features.testFlag(QStyleOptionButton::AutoDefaultButton)) {
        return std::nullopt;
    }
    QStyleOptionButton told(*button);
    told.features.setFlag(QStyleOptionButton::AutoDefaultButton, false);
    return told;
}

bool Touches::isIdleScrollBar(const QStyleOption *option)
{
    const auto bar = qstyleoption_cast<const QStyleOptionSlider *>(option);
    return bar && bar->minimum >= bar->maximum;
}

bool Touches::isPlaces(const QWidget *widget)
{
    return widget->inherits("KFilePlacesView");
}

bool Touches::isLocation(const QWidget *widget)
{
    return widget->inherits("KUrlNavigator") && widget->layout();
}

void Touches::indentPlaces(QWidget *places)
{
    ScrollArea::setMargins(static_cast<QAbstractScrollArea *>(places), QMargins(besidePlaces, 0, besidePlaces, 0));
    // The width that the list asks for leaves them out. Any other one is the one that somebody gave it.
    const int asked = places->sizeHint().width();
    QTimer::singleShot(0, places, [places, asked] {
        const auto panel = qobject_cast<QDockWidget *>(places->parentWidget());
        const auto window = panel ? qobject_cast<QMainWindow *>(panel->parentWidget()) : nullptr;
        if (window && places->width() == asked) {
            window->resizeDocks({panel}, {asked + 2 * besidePlaces}, Qt::Horizontal);
        }
    });
}

void Touches::indentLocation(QWidget *location)
{
    const auto field = location->findChild<QComboBox *>(Qt::FindDirectChildrenOnly);
    const int start = field && field->isVisibleTo(location) ? 0 : beforeLocation;
    const bool mirrored = location->layoutDirection() == Qt::RightToLeft;
    location->layout()->setContentsMargins(mirrored ? 0 : start, 0, mirrored ? start : 0, 0);
}

void Touches::undoIndent(QWidget *widget)
{
    if (isPlaces(widget)) {
        ScrollArea::setMargins(static_cast<QAbstractScrollArea *>(widget), QMargins());
    } else if (isLocation(widget)) {
        widget->layout()->setContentsMargins(0, 0, 0, 0);
    }
}

bool Touches::isPageStatus(const QWidget *widget)
{
    return widget->inherits("DolphinStatusBar");
}

void Touches::uncover(QWidget *pageStatus, bool uncovered)
{
    for (const auto box : pageStatus->findChildren<QScrollArea *>(Qt::FindDirectChildrenOnly)) {
        box->viewport()->setAutoFillBackground(!uncovered);
        if (QWidget *parts = box->widget()) {
            parts->setAutoFillBackground(!uncovered);
        }
    }
}
