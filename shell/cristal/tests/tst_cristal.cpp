// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "cristalstyle.h"
#include "glass.h"
#include "shadow.h"
#include "windowglass.h"

#include <QAbstractItemView>
#include <QApplication>
#include <QComboBox>
#include <QDockWidget>
#include <QLabel>
#include <QMainWindow>
#include <QMenu>
#include <QPainter>
#include <QStatusBar>
#include <QStyleFactory>
#include <QStyleOption>
#include <QTest>
#include <QToolBar>

namespace
{
/** Paints every surface in one solid colour, as the real style does with its own. */
class Solid : public QProxyStyle
{
public:
    static constexpr QRgb colour = 0xff208040;

    Solid()
        : QProxyStyle(QStringLiteral("Fusion"))
    {
    }

    void drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override
    {
        if (element == PE_PanelMenu || element == PE_PanelTipLabel) {
            painter->fillRect(option->rect, QColor(colour));
        } else if (element != PE_FrameMenu) {
            QProxyStyle::drawPrimitive(element, option, painter, widget);
        }
    }

    void drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override
    {
        if (element == CE_ToolBar || element == CE_ShapedFrame) {
            painter->fillRect(option->rect, QColor(colour));
        } else {
            QProxyStyle::drawControl(element, option, painter, widget);
        }
    }

    void polish(QWidget *widget) override
    {
        QProxyStyle::polish(widget);
        if (qobject_cast<QMenu *>(widget) || widget->inherits("QComboBoxPrivateContainer") || widget->inherits("QTipLabel")) {
            widget->setAttribute(Qt::WA_TranslucentBackground);
        }
    }
};

QPalette palette(QRgb window, QRgb base)
{
    QPalette palette;
    palette.setColor(QPalette::Window, QColor(window));
    palette.setColor(QPalette::Base, QColor(base));
    return palette;
}

const QPalette byDay = palette(0xfffaf8f4, 0xffffffff);
const QPalette byNight = palette(0xff0c1024, 0xff151b3a);

/** What a window of its own looks like, with its transparency. */
QImage picture(QWidget *widget)
{
    QImage image(widget->size(), QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    widget->render(&image, QPoint(), QRegion(), QWidget::DrawChildren);
    return image;
}

/** Within one step of 255, which is what rounding can change. */
bool near(QColor a, QColor b)
{
    return std::abs(a.alpha() - b.alpha()) <= 1 && std::abs(a.red() - b.red()) <= 2 && std::abs(a.green() - b.green()) <= 2
        && std::abs(a.blue() - b.blue()) <= 2;
}
}

class TestCristal : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void initTestCase()
    {
        m_glass = Cristal::blurs();
        QCOMPARE(m_glass, qgetenv("LUCIUS_CRISTAL") == "force");
        qApp->setStyle(new CristalStyle(new Solid, true));
        qApp->setPalette(byDay);
    }

    void onlyTheProgramsOfTheListHaveWindowsOfGlass()
    {
        QVERIFY(!WindowGlass::isForThisProgram());
        const CristalStyle style(new Solid, false);
        QVERIFY(!style.findChild<WindowGlass *>());
    }

    void theMaterialFollowsTheColours()
    {
        QCOMPARE(&Cristal::materialFor(byDay), &Cristal::day);
        QCOMPARE(&Cristal::materialFor(byNight), &Cristal::night);
        QCOMPARE(Cristal::tint(byNight).rgb(), 0xff151b3a);
        QVERIFY(std::abs(Cristal::tint(byNight).alphaF() - Cristal::night.tint) < 0.01);
    }

    void theBlurHasTheShapeOfThePopup()
    {
        const QRect rect(0, 0, 200, 90);
        const QRegion region = Cristal::roundedRegion(rect, 12);
        QCOMPARE(region.boundingRect(), rect);
        for (const QPoint corner : {rect.topLeft(), rect.topRight(), rect.bottomLeft(), rect.bottomRight()}) {
            QVERIFY(!region.contains(corner));
        }
        QVERIFY(region.contains(QPoint(100, 0)) && region.contains(QPoint(0, 45)) && region.contains(QPoint(199, 45)));
        // Never outside the curve, where it would show as a jagged halo.
        for (int x = 0; x < 13; ++x) {
            for (int y = 0; y < 13; ++y) {
                const double distance = std::hypot(12 - x - 0.5, 12 - y - 0.5);
                QVERIFY(!region.contains(QPoint(x, y)) || x >= 12 || y >= 12 || distance <= 12.5);
            }
        }
        QCOMPARE(Cristal::roundedRegion(QRect(0, 0, 20, 20), 12), QRegion(0, 0, 20, 20));
    }

    void theShadowLeavesTheGlassAlone()
    {
        for (const Cristal::Material *material : {&Cristal::day, &Cristal::night}) {
            const Cristal::Shadow shadow = Cristal::shadowAround(12, *material);
            using Cristal::Shadow;
            const QImage top = shadow.pieces[Shadow::Top];
            const QImage bottom = shadow.pieces[Shadow::Bottom];
            const QImage left = shadow.pieces[Shadow::Left];
            const QImage corner = shadow.pieces[Shadow::BottomLeft];
            // Nothing under the popup.
            QCOMPARE(qAlpha(top.pixel(0, top.height() - 1)), 0);
            QCOMPARE(qAlpha(left.pixel(left.width() - 1, 0)), 0);
            QCOMPARE(qAlpha(bottom.pixel(0, 0)), 0);
            // More below than above, darker beside the edge, and it ends in nothing.
            const auto alpha = [](const QImage &image, int x, int y) { return qAlpha(image.pixel(x, y)); };
            QVERIFY(shadow.reach.bottom() > shadow.reach.top());
            const int edge = bottom.height() - shadow.reach.bottom();
            QVERIFY(alpha(bottom, 0, edge) > alpha(bottom, 0, edge + 20));
            QVERIFY(alpha(bottom, 0, edge) > 30);
            QVERIFY(alpha(bottom, 0, bottom.height() - 1) <= 1);
            QVERIFY(alpha(left, 0, 0) <= 1);
            // The corner goes on where the sides begin.
            QVERIFY(std::abs(alpha(corner, corner.width() - 1, edge) - alpha(bottom, 0, edge)) <= 1);
            QVERIFY(std::abs(alpha(corner, shadow.reach.left() - 1, 0) - alpha(left, shadow.reach.left() - 1, 0)) <= 1);
        }
    }

    void aMenuIsOfGlass_data()
    {
        QTest::addColumn<QPalette>("colours");
        QTest::newRow("day") << byDay;
        QTest::newRow("night") << byNight;
    }

    void aMenuIsOfGlass()
    {
        QFETCH(QPalette, colours);
        QMenu menu;
        menu.setPalette(colours);
        menu.addAction(QStringLiteral("Abrir"));
        menu.addAction(QStringLiteral("Copiar"));
        menu.popup(QPoint(40, 40));
        const QImage image = picture(&menu);
        const QPoint middle(image.width() / 2, 2);
        const QPoint empty(image.width() - 6, image.height() / 2);
        if (!m_glass) {
            QCOMPARE(image.pixel(middle), Solid::colour);
            return;
        }
        QCOMPARE(qAlpha(image.pixel(0, 0)), 0);
        QVERIFY(near(image.pixelColor(empty), Cristal::tint(colours)));
        // The light above is clearer than the glass.
        QVERIFY(image.pixelColor(image.width() / 2, 0).alpha() > image.pixelColor(empty).alpha());
    }

    void theListOfAComboBoxIsOfGlass()
    {
        QComboBox box;
        box.addItems({QStringLiteral("Uno"), QStringLiteral("Dos"), QStringLiteral("Tres")});
        box.show();
        box.showPopup();
        QWidget *list = box.view()->parentWidget();
        QVERIFY(list->inherits("QComboBoxPrivateContainer"));
        const QImage image = picture(list);
        QCOMPARE(qAlpha(image.pixel(0, 0)), m_glass ? 0 : 255);
        box.hidePopup();
    }

    void theBarsOfAWindow()
    {
        QMainWindow window;
        QVERIFY(window.testAttribute(Qt::WA_TranslucentBackground));
        window.resize(640, 480);
        QToolBar *bar = window.addToolBar(QStringLiteral("Principal"));
        bar->addAction(QStringLiteral("Atrás"));
        auto panel = new QDockWidget(&window);
        panel->setTitleBarWidget(new QWidget);
        panel->setWidget(new QWidget);
        panel->setMinimumWidth(180);
        window.addDockWidget(Qt::LeftDockWidgetArea, panel);
        auto contents = new QWidget;
        window.setCentralWidget(contents);
        window.statusBar()->showMessage(QStringLiteral("3 elementos"));
        window.show();
        QVERIFY(QTest::qWaitForWindowExposed(&window));

        const QList<QRect> areas = WindowGlass::areasOf(&window);
        QCOMPARE(areas.size(), 3);
        QCOMPARE(areas[0], QRect(0, 0, 640, bar->geometry().bottom() + 1));
        QCOMPARE(areas[1], QRect(QPoint(0, areas[0].bottom() + 1), panel->geometry().bottomRight()));
        QCOMPARE(areas[2].bottomRight(), window.rect().bottomRight());

        const QImage image = window.grab().toImage();
        const QColor inside = image.pixelColor(contents->geometry().center());
        QCOMPARE(inside, byDay.color(QPalette::Window));
        const QColor onBar = image.pixelColor(QPoint(600, areas[0].center().y()));
        const QColor onPanel = image.pixelColor(panel->geometry().center());
        if (m_glass) {
            QVERIFY(near(onBar, Cristal::tint(byDay)));
            QVERIFY(near(onPanel, Cristal::tint(byDay)));
        } else {
            QCOMPARE(onBar.rgba(), Solid::colour);
            QCOMPARE(onPanel, byDay.color(QPalette::Window));
        }

        // The glass follows the panels: one that is on its own, or closed, leaves nothing behind.
        panel->setFloating(true);
        QCOMPARE(WindowGlass::areasOf(&window).size(), 2);
        panel->close();
        bar->hide();
        QCOMPARE(WindowGlass::areasOf(&window).size(), 1);
        QTRY_COMPARE(window.grab().toImage().pixelColor(20, 20), byDay.color(QPalette::Window));
    }

    void theGlassOutlivesTheStyle()
    {
        QMainWindow window;
        window.resize(400, 300);
        window.addToolBar(QStringLiteral("Principal"))->addAction(QStringLiteral("Atrás"));
        window.setCentralWidget(new QWidget);
        window.show();
        QMenu menu;
        menu.addAction(QStringLiteral("Abrir"));
        menu.popup(QPoint(10, 10));
        QVERIFY(QTest::qWaitForWindowExposed(&window));
        const QImage before = window.grab().toImage();
        const QImage menuBefore = picture(&menu);

        // KDE makes the style again when the theme changes from day to night.
        qApp->setStyle(new CristalStyle(new Solid, true));
        QCOMPARE(window.grab().toImage(), before);
        QCOMPARE(picture(&menu), menuBefore);

        // With another style the window is as solid as any.
        qApp->setStyle(new Solid);
        const QImage solid = window.grab().toImage();
        QCOMPARE(solid.pixelColor(380, 10).alpha(), 255);
        QCOMPARE(solid.pixelColor(200, 200), byDay.color(QPalette::Window));
        QCOMPARE(picture(&menu).pixel(menu.width() / 2, 2), Solid::colour);
        qApp->setStyle(new CristalStyle(new Solid, true));
        QCOMPARE(window.grab().toImage(), before);
    }

    void aWindowInsideAnotherStaysAsItWas()
    {
        QMainWindow window;
        QMainWindow part(&window);
        QVERIFY(!part.testAttribute(Qt::WA_TranslucentBackground));
    }

private:
    bool m_glass = false;
};

QTEST_MAIN(TestCristal)
#include "tst_cristal.moc"
