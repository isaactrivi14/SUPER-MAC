// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "motionpreference.h"

#include <KConfigGroup>
#include <KSharedConfig>

MotionPreference::MotionPreference(QObject *parent)
    : QObject(parent)
    , m_watcher(KConfigWatcher::create(KSharedConfig::openConfig(QStringLiteral("kdeglobals"))))
{
    connect(m_watcher.data(), &KConfigWatcher::configChanged, this, &MotionPreference::read);
    read();
}

bool MotionPreference::reduced() const
{
    return m_reduced;
}

void MotionPreference::read()
{
    const KConfigGroup group = m_watcher->config()->group(QStringLiteral("KDE"));
    const bool reduced = group.readEntry("AnimationDurationFactor", 1.0) <= 0;
    if (reduced == m_reduced) {
        return;
    }
    m_reduced = reduced;
    Q_EMIT reducedChanged();
}
