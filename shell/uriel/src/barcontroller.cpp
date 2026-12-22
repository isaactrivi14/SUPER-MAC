// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "barcontroller.h"

#include <QMetaEnum>

#include <algorithm>
#include <cmath>

BarController::State BarController::state() const
{
    return m_state;
}

void BarController::setState(State state)
{
    if (state == m_state) {
        return;
    }
    m_state = state;
    if (state != Listening) {
        setLevel(0);
    }
    Q_EMIT stateChanged();
}

QString BarController::nameOf(State state)
{
    return QString::fromLatin1(QMetaEnum::fromType<State>().valueToKey(state)).toLower();
}

std::optional<BarController::State> BarController::fromName(const QString &name)
{
    for (const State state : {Hidden, Idle, Listening, Thinking}) {
        if (nameOf(state) == name) {
            return state;
        }
    }
    return std::nullopt;
}

qreal BarController::level() const
{
    return m_level;
}

void BarController::setLevel(qreal level)
{
    level = m_state == Listening && std::isfinite(level) ? std::clamp(level, 0.0, 1.0) : 0.0;
    if (level == m_level) {
        return;
    }
    m_level = level;
    Q_EMIT levelChanged();
}

QStringList BarController::controls() const
{
    return m_controls;
}

void BarController::setControls(const QStringList &controls)
{
    if (controls == m_controls) {
        return;
    }
    m_controls = controls;
    Q_EMIT controlsChanged();
}

void BarController::toggle()
{
    switch (m_state) {
    case Hidden:
        setState(Idle);
        break;
    case Listening:
        setState(Hidden);
        Q_EMIT cancelled();
        break;
    case Idle:
        setState(Hidden);
        break;
    case Thinking:
        break;
    }
}

void BarController::cancel()
{
    switch (m_state) {
    case Hidden:
        break;
    case Idle:
        setState(Hidden);
        break;
    case Listening:
    case Thinking:
        setState(Idle);
        Q_EMIT cancelled();
        break;
    }
}

bool BarController::submit(const QString &text)
{
    const QString question = text.trimmed();
    const bool answered = m_controls.contains(QLatin1String("ask"));
    if (question.isEmpty() || !answered || m_state == Hidden || m_state == Thinking) {
        return false;
    }
    Q_EMIT submitted(question);
    return true;
}
