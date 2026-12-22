// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "barcontroller.h"
#include "barwindow.h"

#include <QQuickItem>
#include <QtTest>

/** The window of the bar: what only shows when it is a real one that comes and goes. */
class BarWindowTest : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    /** Hidden, it leaves the graphics card, so everything has to be drawn again. */
    void theGlyphsComeBack()
    {
        BarController controller;
        BarWindow window(&controller, false);
        QVERIFY(window.rootObject());

        for (int i = 0; i < 3; ++i) {
            controller.setState(BarController::Idle);
            QVERIFY(QTest::qWaitForWindowExposed(&window));
            const int lines = strokes(window);
            QVERIFY2(lines > 10, qPrintable(QStringLiteral("opening %1: %2 pixels").arg(i + 1).arg(lines)));
            controller.setState(BarController::Hidden);
            QTRY_VERIFY(!window.isExposed());
        }
    }

private:
    /** Bright pixels in the button that closes the bar: the lines of its cross. */
    static int strokes(BarWindow &window)
    {
        const auto button = window.rootObject()->findChild<QQuickItem *>(QStringLiteral("close"));
        const QRect area = button->mapRectToScene(button->boundingRect()).toRect();
        const QImage picture = window.grabWindow().copy(area);
        int count = 0;
        for (int y = 0; y < picture.height(); ++y) {
            for (int x = 0; x < picture.width(); ++x) {
                count += picture.pixelColor(x, y).lightness() > 160;
            }
        }
        return count;
    }
};

QTEST_MAIN(BarWindowTest)

#include "tst_barwindow.moc"
