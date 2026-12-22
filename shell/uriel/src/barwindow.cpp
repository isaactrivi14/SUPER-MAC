// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "barwindow.h"

#include "barcontroller.h"

#include <KWindowEffects>
#include <LayerShellQt/Window>

#include <QGuiApplication>
#include <QQuickItem>
#include <QScreen>

namespace
{
constexpr int AboveDock = 72;

bool onWayland()
{
    return QGuiApplication::platformName().startsWith(QLatin1String("wayland"));
}

/** A capsule as a region, one pixel inside its edge: a region has no soft border. */
QRegion capsule(const QRect &rect)
{
    const QRect r = rect.adjusted(1, 1, -1, -1);
    const int d = r.height();
    return QRegion(r.left(), r.top(), d, d, QRegion::Ellipse)
        + QRegion(r.right() - d + 1, r.top(), d, d, QRegion::Ellipse)
        + QRegion(r.left() + d / 2, r.top(), r.width() - d, d);
}
}

BarWindow::BarWindow(BarController *controller, bool demo)
    : m_controller(controller)
{
    setTitle(QStringLiteral("Uriel"));
    setColor(Qt::transparent);
    setFlags(Qt::FramelessWindowHint);
    setResizeMode(QQuickView::SizeViewToRootObject);
    // Hidden means nothing left on the graphics card.
    setPersistentGraphics(false);
    setPersistentSceneGraph(false);

    if (onWayland()) {
        auto layer = LayerShellQt::Window::get(this);
        layer->setScope(QStringLiteral("uriel-bar"));
        layer->setLayer(LayerShellQt::Window::LayerOverlay);
        layer->setAnchors(LayerShellQt::Window::AnchorBottom);
        // Above Nimbo: the dock steps aside for the windows, so it does not reserve its space.
        layer->setMargins({0, 0, 0, AboveDock});
        layer->setKeyboardInteractivity(LayerShellQt::Window::KeyboardInteractivityOnDemand);
        layer->setWantsToBeOnActiveScreen(true);
    }

    setInitialProperties({
        {QStringLiteral("controller"), QVariant::fromValue(controller)},
        {QStringLiteral("demo"), demo},
    });
    loadFromModule("Lucius.UrielBar", "Bar");
    if (!rootObject()) {
        return;
    }
    connect(rootObject(), SIGNAL(pillChanged()), this, SLOT(updateRegions()));
    connect(controller, &BarController::stateChanged, this, &BarWindow::follow);
    // The compositor can close it too, for example when its screen is unplugged.
    connect(this, &QWindow::visibleChanged, this, [this](bool visible) {
        if (!visible) {
            m_controller->setState(BarController::Hidden);
        }
    });
    follow();
}

void BarWindow::follow()
{
    if (m_controller->state() == BarController::Hidden) {
        hide();
        return;
    }
    if (isVisible()) {
        return;
    }
    if (!onWayland()) {
        const QRect area = screen()->availableGeometry();
        setPosition(area.center().x() - width() / 2, area.bottom() - height() - AboveDock);
    }
    updateRegions();
    // KWin says whether it can blur after it is asked for the first time, and nothing tells us
    // when. By the first picture the answer is always here.
    connect(this, &QQuickWindow::frameSwapped, this, &BarWindow::readBlur,
            static_cast<Qt::ConnectionType>(Qt::QueuedConnection | Qt::SingleShotConnection));
    show();
    requestActivate();
}

void BarWindow::readBlur()
{
    rootObject()->setProperty("blurred", KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind));
}

void BarWindow::updateRegions()
{
    if (!onWayland() || !rootObject()) {
        return;
    }
    const QRegion region = capsule(rootObject()->property("pill").toRectF().toAlignedRect());
    KWindowEffects::enableBlurBehind(this, true, region);
    // Clicks outside the capsule go to whatever is behind.
    setMask(region);
}
