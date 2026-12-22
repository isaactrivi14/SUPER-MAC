// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
//
// uriel-bar: the bar where people talk to Uriel. The first one to start stays; the others
// pass it what they were asked for and leave.
#include "barcontroller.h"
#include "barservice.h"
#include "barwindow.h"

#include <QCommandLineParser>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QGuiApplication>
#include <QTextStream>

using namespace Qt::StringLiterals;

namespace
{
struct Order {
    QString method;
    QVariantList arguments;
};

int fail(const QString &message)
{
    QTextStream(stderr) << "uriel-bar: " << message << Qt::endl;
    return 1;
}

/** Passes the orders to the bar that has the name on the bus. */
int obey(const QList<Order> &orders)
{
    for (const Order &order : orders) {
        QDBusMessage message = QDBusMessage::createMethodCall(BarBus::Name, BarBus::Path, BarBus::Name, order.method);
        message.setArguments(order.arguments);
        const QDBusMessage reply = QDBusConnection::sessionBus().call(message);
        if (reply.type() == QDBusMessage::ErrorMessage) {
            return fail(reply.errorMessage());
        }
    }
    return 0;
}
}

int main(int argc, char *argv[])
{
    QQuickWindow::setDefaultAlphaBuffer(true);
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(u"uriel-bar"_s);
    QGuiApplication::setApplicationVersion(QStringLiteral(URIELBAR_VERSION));
    QGuiApplication::setDesktopFileName(BarBus::Name);
    QGuiApplication::setQuitOnLastWindowClosed(false);

    QCommandLineParser parser;
    parser.setApplicationDescription(u"La barra de Uriel. Sin opciones, la abre."_s);
    const QCommandLineOption help({u"h"_s, u"help"_s}, u"Enseña esta ayuda."_s);
    const QCommandLineOption version({u"v"_s, u"version"_s}, u"Enseña la versión."_s);
    const QCommandLineOption toggle(u"toggle"_s, u"La abre o la cierra, como Super + U."_s);
    const QCommandLineOption state(u"state"_s, u"Cambia el estado: hidden, idle, listening o thinking."_s, u"estado"_s);
    const QCommandLineOption level(u"level"_s, u"Nivel de la voz mientras escucha, de 0 a 1."_s, u"nivel"_s);
    const QCommandLineOption hidden(u"hidden"_s, u"Arranca sin enseñarla."_s);
    const QCommandLineOption demo(u"demo"_s, u"Prueba sin asistente: el micrófono oye una voz inventada e Intro la pone a pensar."_s);
    parser.addOptions({help, version, toggle, state, level, hidden, demo});
    parser.process(app);
    if (parser.isSet(help)) {
        parser.showHelp();
    }
    if (parser.isSet(version)) {
        parser.showVersion();
    }

    QList<Order> orders;
    if (parser.isSet(toggle)) {
        orders.append({u"Toggle"_s, {}});
    } else if (parser.isSet(state)) {
        orders.append({u"SetState"_s, {parser.value(state)}});
    } else if (!parser.isSet(level) && !parser.isSet(hidden)) {
        orders.append({u"SetState"_s, {u"idle"_s}});
    }
    if (parser.isSet(level)) {
        bool ok = false;
        const double value = parser.value(level).toDouble(&ok);
        if (!ok || value < 0 || value > 1) {
            return fail(u"el nivel va de 0 a 1"_s);
        }
        orders.append({u"SetLevel"_s, {value}});
    }

    QDBusConnection bus = QDBusConnection::sessionBus();
    if (!bus.isConnected()) {
        return fail(u"no hay un bus de sesión (D-Bus)"_s);
    }
    BarController controller;
    BarService service(&controller);
    // The object goes first: whoever finds the name can already use it.
    bus.registerObject(BarBus::Path, &service);
    if (!bus.registerService(BarBus::Name)) {
        bus.unregisterObject(BarBus::Path);
        if (parser.isSet(demo)) {
            return fail(u"ya hay una barra en marcha; ciérrala antes con: pkill -x uriel-bar"_s);
        }
        return obey(orders);
    }
    if (parser.isSet(level) && orders.size() == 1) {
        return fail(u"la barra no está en marcha; ábrela con --state listening"_s);
    }

    if (parser.isSet(demo)) {
        controller.setControls({u"ask"_s, u"add"_s, u"context"_s, u"microphone"_s});
    }
    BarWindow window(&controller, parser.isSet(demo));
    if (!window.rootObject()) {
        return fail(u"no pude cargar la interfaz"_s);
    }
    // Qt sees that the name is ours and calls the object without leaving the process.
    const int result = obey(orders);
    return result ? result : QGuiApplication::exec();
}
