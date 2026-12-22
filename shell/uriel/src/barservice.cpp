// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "barservice.h"

#include "barcontroller.h"

BarService::BarService(BarController *controller)
    : m_controller(controller)
{
    new BarInterface(this);
    new ApplicationInterface(this);
}

BarController *BarService::controller() const
{
    return m_controller;
}

void BarService::setState(const QString &name)
{
    if (const auto state = BarController::fromName(name)) {
        m_controller->setState(*state);
    } else if (calledFromDBus()) {
        sendErrorReply(QDBusError::InvalidArgs, QStringLiteral("los estados son hidden, idle, listening y thinking"));
    }
}

BarInterface::BarInterface(BarService *service)
    : QDBusAbstractAdaptor(service)
    , m_service(service)
{
    BarController *bar = service->controller();
    connect(bar, &BarController::stateChanged, this, [this] {
        Q_EMIT StateChanged(state());
    });
    connect(bar, &BarController::submitted, this, &BarInterface::Submitted);
    connect(bar, &BarController::cancelled, this, &BarInterface::Cancelled);
    connect(bar, &BarController::microphonePressed, this, &BarInterface::MicrophonePressed);
    connect(bar, &BarController::addPressed, this, &BarInterface::AddPressed);
    connect(bar, &BarController::contextPressed, this, &BarInterface::ContextPressed);
}

QString BarInterface::state() const
{
    return BarController::nameOf(m_service->controller()->state());
}

double BarInterface::level() const
{
    return m_service->controller()->level();
}

QStringList BarInterface::controls() const
{
    return m_service->controller()->controls();
}

void BarInterface::SetState(const QString &state)
{
    m_service->setState(state);
}

void BarInterface::SetLevel(double level)
{
    m_service->controller()->setLevel(level);
}

void BarInterface::SetControls(const QStringList &controls)
{
    m_service->controller()->setControls(controls);
}

void BarInterface::Toggle()
{
    m_service->controller()->toggle();
}

ApplicationInterface::ApplicationInterface(BarService *service)
    : QDBusAbstractAdaptor(service)
    , m_service(service)
{
}

void ApplicationInterface::Activate(const QVariantMap &)
{
    m_service->controller()->toggle();
}

void ApplicationInterface::Open(const QStringList &, const QVariantMap &)
{
    m_service->controller()->toggle();
}

void ApplicationInterface::ActivateAction(const QString &, const QVariantList &, const QVariantMap &)
{
    m_service->controller()->toggle();
}
