// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QDBusAbstractAdaptor>
#include <QDBusContext>
#include <QObject>
#include <QStringList>
#include <QVariantMap>

class BarController;

namespace BarBus
{
inline constexpr QLatin1String Name("io.github.isaactrivi14.UrielBar1");
inline constexpr QLatin1String Path("/io/github/isaactrivi14/UrielBar1");
}

/** The object of the bar on the session bus. Its two interfaces are the classes below. */
class BarService : public QObject, protected QDBusContext
{
    Q_OBJECT

public:
    explicit BarService(BarController *controller);

    BarController *controller() const;
    /** Sets a state by its name; an unknown one is an error for whoever called. */
    void setState(const QString &name);

private:
    BarController *const m_controller;
};

/** What the assistant, the `uriel-bar` command and the tests use. */
class BarInterface : public QDBusAbstractAdaptor
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "io.github.isaactrivi14.UrielBar1")
    Q_PROPERTY(QString State READ state)
    Q_PROPERTY(double Level READ level)
    Q_PROPERTY(QStringList Controls READ controls)

public:
    explicit BarInterface(BarService *service);

    QString state() const;
    double level() const;
    QStringList controls() const;

public Q_SLOTS:
    /** hidden, idle, listening or thinking. */
    void SetState(const QString &state);
    /** From 0 to 1, as often as wanted while listening. */
    Q_NOREPLY void SetLevel(double level);
    /** What somebody answers: ask, add, context and microphone. */
    void SetControls(const QStringList &controls);
    void Toggle();

Q_SIGNALS:
    void StateChanged(const QString &state);
    void Submitted(const QString &text);
    void Cancelled();
    void MicrophonePressed();
    void AddPressed();
    void ContextPressed();

private:
    BarService *const m_service;
};

/** How KDE opens the bar with its shortcut, without starting another process. */
class ApplicationInterface : public QDBusAbstractAdaptor
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.freedesktop.Application")

public:
    explicit ApplicationInterface(BarService *service);

public Q_SLOTS:
    void Activate(const QVariantMap &platformData);
    void Open(const QStringList &uris, const QVariantMap &platformData);
    void ActivateAction(const QString &action, const QVariantList &parameter, const QVariantMap &platformData);

private:
    BarService *const m_service;
};
