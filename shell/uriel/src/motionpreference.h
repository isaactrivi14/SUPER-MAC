// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <KConfigWatcher>
#include <QObject>
#include <QQmlEngine>

/** Whether the person asked for less motion: the animation speed of KDE, at "instant". */
class MotionPreference : public QObject
{
    Q_OBJECT
    QML_ELEMENT
    QML_SINGLETON
    Q_PROPERTY(bool reduced READ reduced NOTIFY reducedChanged FINAL)

public:
    explicit MotionPreference(QObject *parent = nullptr);

    bool reduced() const;

Q_SIGNALS:
    void reducedChanged();

private:
    void read();

    KConfigWatcher::Ptr m_watcher;
    bool m_reduced = false;
};
