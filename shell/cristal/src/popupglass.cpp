// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "popupglass.h"

#include "glass.h"

#include <KWindowEffects>

#include <QEvent>
#include <QWidget>
#include <QWindow>

void PopupGlass::add(QWidget *popup, int radius)
{
    if (m_popups.contains(popup)) {
        return;
    }
    Popup &added = m_popups[popup];
    added.radius = radius;
    popup->installEventFilter(this);
    connect(popup, &QObject::destroyed, this, [this](QObject *gone) { m_popups.remove(gone); });
    if (popup->isVisible()) {
        dress(popup, added); // the style has changed with the popup open
    }
}

void PopupGlass::remove(QWidget *popup)
{
    const auto found = m_popups.constFind(popup);
    if (found == m_popups.cend()) {
        return;
    }
    delete found->shadow;
    m_popups.erase(found);
    popup->removeEventFilter(this);
    disconnect(popup, nullptr, this, nullptr);
    if (popup->windowHandle()) {
        KWindowEffects::enableBlurBehind(popup->windowHandle(), false);
    }
}

int PopupGlass::radiusOfGlass(const QWidget *popup) const
{
    const auto found = m_popups.constFind(popup);
    return found != m_popups.cend() && found->glass ? found->radius : 0;
}

bool PopupGlass::eventFilter(QObject *watched, QEvent *event)
{
    if (event->type() == QEvent::Show || event->type() == QEvent::Resize) {
        const auto found = m_popups.find(watched);
        if (found != m_popups.end()) {
            dress(static_cast<QWidget *>(watched), *found);
        }
    }
    return false;
}

void PopupGlass::dress(QWidget *widget, Popup &popup)
{
    // A menu can also be a part of another window.
    QWindow *window = widget->isWindow() ? widget->windowHandle() : nullptr;
    if (!window) {
        popup.glass = false;
        return;
    }
    popup.glass = widget->testAttribute(Qt::WA_TranslucentBackground) && Cristal::blurs();
    const QRect rect = widget->rect();
    if (!popup.blurApplied || popup.lastWindow != window || popup.lastGlass != popup.glass || popup.lastRect != rect) {
        KWindowEffects::enableBlurBehind(window, popup.glass, Cristal::roundedRegion(rect, popup.radius));
        popup.blurApplied = true;
        popup.lastWindow = window;
        popup.lastGlass = popup.glass;
        popup.lastRect = rect;
    }
    castShadow(widget, popup);
}

void PopupGlass::castShadow(QWidget *widget, Popup &popup)
{
    const Cristal::Material *material = &Cristal::materialFor(widget->palette());
    QWindow *window = widget->windowHandle();
    if (popup.shadow && popup.shadow->window() == window && popup.material == material) {
        return;
    }
    auto &[reach, tiles] = m_shadows[{material, popup.radius}];
    if (tiles.isEmpty()) {
        const Cristal::Shadow shadow = Cristal::shadowAround(popup.radius, *material);
        reach = shadow.reach;
        for (const QImage &piece : shadow.pieces) {
            auto tile = KWindowShadowTile::Ptr::create();
            tile->setImage(piece);
            tiles.append(tile);
        }
    }
    delete popup.shadow;
    using Cristal::Shadow;
    // The window owns it. It puts the shadow back by itself each time the window is shown again.
    auto shadow = new KWindowShadow(window);
    shadow->setPadding(reach);
    shadow->setTopTile(tiles[Shadow::Top]);
    shadow->setTopRightTile(tiles[Shadow::TopRight]);
    shadow->setRightTile(tiles[Shadow::Right]);
    shadow->setBottomRightTile(tiles[Shadow::BottomRight]);
    shadow->setBottomTile(tiles[Shadow::Bottom]);
    shadow->setBottomLeftTile(tiles[Shadow::BottomLeft]);
    shadow->setLeftTile(tiles[Shadow::Left]);
    shadow->setTopLeftTile(tiles[Shadow::TopLeft]);
    shadow->setWindow(window);
    if (!shadow->create()) {
        delete shadow;
        return;
    }
    popup.shadow = shadow;
    popup.material = material;
}
