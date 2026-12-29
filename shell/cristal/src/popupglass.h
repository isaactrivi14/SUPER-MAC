// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "shadow.h"

#include <KWindowShadow>

#include <QHash>
#include <QObject>
#include <QPointer>
#include <QRect>

class QWidget;
class QWindow;

/**
 * The menus, the lists of the combo boxes and the tooltips. Each one is a window of its own, and
 * this asks KWin for what a window of glass needs: the blur behind it and the shadow around it.
 */
class PopupGlass : public QObject
{
    Q_OBJECT

public:
    using QObject::QObject;

    void add(QWidget *popup, int radius);
    void remove(QWidget *popup);

    /** The radius of a popup that is of glass right now, or 0. */
    int radiusOfGlass(const QWidget *popup) const;

    bool eventFilter(QObject *watched, QEvent *event) override;

private:
    struct Popup
    {
        int radius = 0;
        bool glass = false;
        bool blurApplied = false;
        bool lastGlass = false;
        QRect lastRect;
        QPointer<QWindow> lastWindow;
        QPointer<KWindowShadow> shadow;
        const Cristal::Material *material = nullptr; // the one that the shadow was drawn for
    };

    void dress(QWidget *widget, Popup &popup);
    void castShadow(QWidget *widget, Popup &popup);

    QHash<const QObject *, Popup> m_popups;
    QHash<std::pair<const Cristal::Material *, int>, std::pair<QMargins, QList<KWindowShadowTile::Ptr>>> m_shadows;
};
