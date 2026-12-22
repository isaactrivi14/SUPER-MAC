// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include <QQuickWindow>
#include <QtQuickTest>

class Setup : public QObject
{
    Q_OBJECT

public Q_SLOTS:
    void applicationAvailable()
    {
        QQuickWindow::setDefaultAlphaBuffer(true);
    }
};

QUICK_TEST_MAIN_WITH_SETUP(urielbar, Setup)

#include "tst_urielbar.moc"
