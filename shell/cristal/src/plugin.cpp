// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "plugin.h"

#include "cristalstyle.h"
#include "windowglass.h"

#include <QDebug>
#include <QPluginLoader>
#include <QStyleFactory>

QStyle *CristalPlugin::create(const QString &key)
{
    if (key.compare(QLatin1StringView("union"), Qt::CaseInsensitive) != 0) {
        return nullptr;
    }
    QPluginLoader loader(QStringLiteral(CRISTAL_UNION));
    if (auto plugin = qobject_cast<QStylePlugin *>(loader.instance())) {
        if (QStyle *controls = plugin->create(key)) {
            return new CristalStyle(controls, WindowGlass::isForThisProgram());
        }
    }
    // The desktop cannot be left without a style.
    qWarning("lucius: the style of the applications is not at %s: %ls", CRISTAL_UNION, qUtf16Printable(loader.errorString()));
    QStyle *controls = QStyleFactory::create(QStringLiteral("Breeze"));
    return controls ? controls : QStyleFactory::create(QStringLiteral("Fusion"));
}
