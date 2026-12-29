// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "material.h"

#include <QHash>
#include <QList>
#include <QObject>
#include <QRect>
#include <QRegion>

class QMainWindow;
class QPainter;
class QWidget;

/**
 * The windows of the applications whose bars are of glass: the tool bars above, the tabs that are
 * right under them, the side panels and the status bar. The glass goes on from the one of the title
 * bar, which KWin paints.
 *
 * The window becomes translucent and this paints its background: the usual colour under the
 * contents, so that nothing changes there, and glass under the bars. The bars themselves paint
 * no background of their own (see CristalStyle).
 *
 * The terminals of KDE paint their own glass as soon as the window lets them, so KWin has to blur
 * what is behind them too.
 */
class WindowGlass : public QObject
{
    Q_OBJECT

public:
    using QObject::QObject;

    /** Whether this program is one of those whose windows have been tried with glass. */
    static bool isForThisProgram();

    /** Makes a window translucent, if it can still be. */
    void adopt(QMainWindow *window);

    /** Leaves a window as it was, for another style. */
    void release(QWidget *window);

    /** Whether the window paints glass behind this bar. */
    bool isBehind(const QWidget *bar) const;

    /** The parts of a window that are of glass, from its bars and its side panels. */
    static QList<QRect> areasOf(const QMainWindow *window);

    /** The terminals of a window. */
    static QRegion terminalsOf(const QMainWindow *window);

    /** Watches the whole program: it is the only way to know of a window before it exists on the
     *  screen, and later it cannot become translucent. */
    bool eventFilter(QObject *watched, QEvent *event) override;

private Q_SLOTS:
    /** The terminal has asked KWin for a blur of its own, or for none, and has undone this one. */
    void askAgain(bool blurBehindTerminals);

private:
    struct Window
    {
        QList<QRect> areas; // none while there is no blur
        QRegion blurred;
        const Cristal::Material *material = nullptr; // none until KWin has been asked
        bool blurBehindTerminals = true;
        bool dirty = true;
    };

    void refresh(QMainWindow *window, Window &state);
    void paint(QMainWindow *window, const Window &state) const;

    QHash<const QObject *, Window> m_windows;
};
