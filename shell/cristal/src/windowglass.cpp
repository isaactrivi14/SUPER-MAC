// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "windowglass.h"

#include "glass.h"

#include <KWindowEffects>

#include <QAbstractItemView>
#include <QCoreApplication>
#include <QDockWidget>
#include <QFileInfo>
#include <QMainWindow>
#include <QMenuBar>
#include <QPainter>
#include <QStatusBar>
#include <QTabBar>
#include <QTabWidget>
#include <QToolBar>
#include <QWindow>

namespace
{
/** The programs whose windows have been looked at with glass, one by one. */
constexpr QLatin1StringView programs[] = {
    QLatin1StringView("dolphin"),
    QLatin1StringView("konsole"),
    QLatin1StringView("kwrite"),
};

/** Where a widget is in its window. */
QRect placeIn(const QMainWindow *window, const QWidget *widget)
{
    return QRect(widget->mapTo(window, QPoint()), widget->size());
}

/**
 * The list of places of KDE writes its titles with 60 % of the colour of the text and 40 % of the
 * one of the window, which is too faint on glass. This gives it another colour of the window, the
 * one that makes the titles come out as the design wants. The list uses it for nothing else.
 */
void makeTitlesReadable(const QMainWindow *window, QRgb title)
{
    for (auto list : window->findChildren<QAbstractItemView *>()) {
        if (!list->inherits("KFilePlacesView")) {
            continue;
        }
        QPalette palette = list->palette();
        const QRgb text = palette.color(QPalette::WindowText).rgb();
        const auto rest = [](int title, int text) { return std::clamp(qRound((title - 0.6 * text) / 0.4), 0, 255); };
        palette.setColor(QPalette::Window, QColor(rest(qRed(title), qRed(text)), rest(qGreen(title), qGreen(text)),
                                                  rest(qBlue(title), qBlue(text))));
        list->setPalette(palette);
    }
}
}

bool WindowGlass::isForThisProgram()
{
    const QString name = QFileInfo(QCoreApplication::applicationFilePath()).fileName();
    return std::ranges::find(programs, name) != std::end(programs);
}

bool WindowGlass::isBehind(const QWidget *bar) const
{
    if (!bar || bar->isWindow()) {
        return false;
    }
    const auto found = m_windows.constFind(bar->parentWidget());
    return found != m_windows.cend() && std::ranges::any_of(found->areas, [bar](const QRect &area) {
        return area.contains(bar->geometry().center());
    });
}

QList<QRect> WindowGlass::areasOf(const QMainWindow *window)
{
    const QRect whole = window->rect();
    const auto shows = [window](const QWidget *part) { return part && !part->isWindow() && part->isVisibleTo(window); };

    // The bars above are one strip, from side to side.
    int top = 0;
    if (const QWidget *menuBar = window->menuWidget(); shows(menuBar)) {
        top = menuBar->geometry().bottom() + 1;
    }
    for (const QToolBar *bar : window->findChildren<QToolBar *>(Qt::FindDirectChildrenOnly)) {
        if (shows(bar) && window->toolBarArea(bar) == Qt::TopToolBarArea) {
            top = std::max(top, bar->geometry().bottom() + 1);
        }
    }
    int bottom = whole.height();
    if (const auto statusBar = window->findChild<QStatusBar *>(Qt::FindDirectChildrenOnly); shows(statusBar)) {
        bottom = statusBar->geometry().top();
    }

    // The panels of each side are another one, down to the status bar.
    QRect left;
    QRect right;
    for (QDockWidget *panel : window->findChildren<QDockWidget *>(Qt::FindDirectChildrenOnly)) {
        const Qt::DockWidgetArea area = window->dockWidgetArea(panel);
        // The panels that are behind another one in a stack are kept outside the window.
        if (!shows(panel) || !whole.intersects(panel->geometry())
            || (area != Qt::LeftDockWidgetArea && area != Qt::RightDockWidgetArea)) {
            continue;
        }
        QRect &side = panel->geometry().center().x() < whole.center().x() ? left : right;
        side |= panel->geometry();
    }

    QList<QRect> areas;
    if (top > 0) {
        areas.append(QRect(0, 0, whole.width(), top));
    }
    if (!left.isEmpty()) {
        areas.append(QRect(QPoint(0, left.top()), left.bottomRight()));
    }
    if (!right.isEmpty()) {
        areas.append(QRect(right.topLeft(), QPoint(whole.right(), right.bottom())));
    }
    if (const QWidget *contents = window->centralWidget()) {
        for (const QTabBar *tabs : contents->findChildren<QTabBar *>()) {
            const auto pages = qobject_cast<const QTabWidget *>(tabs->parentWidget());
            if (!pages || !shows(tabs)) {
                continue;
            }
            const QRect row = placeIn(window, tabs);
            const QRect side = placeIn(window, pages);
            if (top > 0 && row.top() == top) {
                areas.append(QRect(side.left(), row.top(), side.width(), row.height()));
            }
        }
    }
    if (bottom < whole.height()) {
        areas.append(QRect(0, bottom, whole.width(), whole.height() - bottom));
    }
    return areas;
}

QRegion WindowGlass::terminalsOf(const QMainWindow *window)
{
    QRegion region;
    for (const QWidget *widget : window->findChildren<QWidget *>()) {
        if (widget->inherits("Konsole::TerminalDisplay") && widget->isVisibleTo(window)) {
            region += placeIn(window, widget);
        }
    }
    return region;
}

bool WindowGlass::eventFilter(QObject *watched, QEvent *event)
{
    const QEvent::Type type = event->type();
    if (type == QEvent::ChildAdded) {
        // The first child of a window is its layout, which comes with it.
        if (auto window = qobject_cast<QMainWindow *>(watched)) {
            adopt(window);
            // A child says which one it is some time after it has been added.
            for (QObject *child : window->children()) {
                if (child->inherits("Konsole::ViewManager")) {
                    connect(child, SIGNAL(blurSettingChanged(bool)), this, SLOT(askAgain(bool)), Qt::UniqueConnection);
                }
            }
        }
        if (auto found = m_windows.find(watched); found != m_windows.end()) {
            found->dirty = true;
        }
    } else if (type == QEvent::ChildRemoved || type == QEvent::Resize || type == QEvent::LayoutRequest
               || type == QEvent::Show || type == QEvent::Hide || type == QEvent::PaletteChange
               || type == QEvent::StyleChange) {
        if (auto found = m_windows.find(watched); found != m_windows.end()) {
            found->dirty = true;
        }
    } else if (type == QEvent::Paint) {
        const auto found = m_windows.find(watched);
        if (found != m_windows.end()) {
            auto window = static_cast<QMainWindow *>(watched);
            if (found->dirty || !found->material) {
                refresh(window, *found);
            }
            paint(window, *found);
        }
    }
    return false;
}

void WindowGlass::adopt(QMainWindow *window)
{
    // A window with a parent can be a part of another one. One that is already on the screen keeps
    // the surface that it has: it can be of glass if it already was, before the style changed.
    const QWindow *surface = window->windowHandle();
    if (m_windows.contains(window) || window->parentWidget()
        || (window->testAttribute(Qt::WA_WState_Created) && !(surface && surface->format().hasAlpha()))) {
        return;
    }
    window->setAttribute(Qt::WA_TranslucentBackground);
    m_windows.insert(window, {});
    connect(window, &QObject::destroyed, this, [this](QObject *gone) { m_windows.remove(gone); });
}

void WindowGlass::release(QWidget *window)
{
    if (!m_windows.remove(window)) {
        return;
    }
    disconnect(window, nullptr, this, nullptr);
    window->setAttribute(Qt::WA_TranslucentBackground, false);
    window->setAttribute(Qt::WA_NoSystemBackground, false);
    if (window->windowHandle()) {
        KWindowEffects::enableBlurBehind(window->windowHandle(), false);
    }
}

void WindowGlass::askAgain(bool blurBehindTerminals)
{
    auto window = qobject_cast<QMainWindow *>(sender()->parent());
    const auto found = m_windows.find(window);
    if (found != m_windows.end()) {
        found->blurBehindTerminals = blurBehindTerminals;
        found->material = nullptr;
        found->dirty = true;
        window->update();
    }
}

void WindowGlass::refresh(QMainWindow *window, Window &state)
{
    const bool glass = window->isWindow() && Cristal::blurs();
    const QList<QRect> areas = glass ? areasOf(window) : QList<QRect>();
    QRegion blurred = glass && state.blurBehindTerminals ? terminalsOf(window) : QRegion();
    for (const QRect &area : areas) {
        blurred += area;
    }
    const Cristal::Material *material = &Cristal::materialFor(window->palette());
    if (!window->windowHandle()) {
        return;
    }
    state.dirty = false;
    if (state.areas == areas && state.blurred == blurred && state.material == material) {
        return;
    }
    const bool sameParts = state.areas.size() == areas.size() && state.material == material;
    state.areas = areas;
    state.blurred = blurred;
    state.material = material;
    if (!areas.isEmpty() && !sameParts) {
        makeTitlesReadable(window, material->textOnGlass);
    }
    // An empty region would be the whole window.
    KWindowEffects::enableBlurBehind(window->windowHandle(), !blurred.isEmpty(), blurred);
    window->update();
}

void WindowGlass::paint(QMainWindow *window, const Window &state) const
{
    const QPalette palette = window->palette();
    QPainter painter(window);
    painter.setCompositionMode(QPainter::CompositionMode_Source);
    painter.fillRect(window->rect(), palette.color(QPalette::Window));
    for (const QRect &area : state.areas) {
        painter.fillRect(area, Cristal::tint(palette));
    }
}
