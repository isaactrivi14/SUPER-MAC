// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QObject>
#include <QQmlEngine>
#include <QStringList>

#include <optional>

/**
 * The states of the bar and what can change them.
 *
 * It knows nothing about models, microphones or the network. The assistant says what it is
 * doing with setState() and setLevel(); what the person does comes out as signals.
 */
class BarController : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    Q_PROPERTY(State state READ state WRITE setState NOTIFY stateChanged FINAL)
    Q_PROPERTY(qreal level READ level WRITE setLevel NOTIFY levelChanged FINAL)
    Q_PROPERTY(QStringList controls READ controls WRITE setControls NOTIFY controlsChanged FINAL)

public:
    enum State {
        Hidden,
        Idle,
        Listening,
        Thinking,
    };
    Q_ENUM(State)

    using QObject::QObject;

    State state() const;
    void setState(State state);
    static QString nameOf(State state);
    static std::optional<State> fromName(const QString &name);

    /** How loud the voice is, from 0 to 1. It only counts while listening. */
    qreal level() const;
    void setLevel(qreal level);

    /** What somebody answers: "ask", "add", "context" and "microphone". The rest is shown as
     *  not available yet. */
    QStringList controls() const;
    void setControls(const QStringList &controls);

    /** Opens the bar, or closes it. While Uriel thinks it stays, with its cancel button. */
    Q_INVOKABLE void toggle();
    /** The cross and Esc: stops what is under way or, if there is nothing, closes the bar. */
    Q_INVOKABLE void cancel();
    /** Enter. Returns false, and sends nothing, if there is no question, nobody answers them
     *  or one is under way. */
    Q_INVOKABLE bool submit(const QString &text);

Q_SIGNALS:
    void stateChanged();
    void levelChanged();
    void controlsChanged();

    void submitted(const QString &text);
    void cancelled();
    void microphonePressed();
    void addPressed();
    void contextPressed();

private:
    State m_state = Hidden;
    qreal m_level = 0;
    QStringList m_controls;
};
