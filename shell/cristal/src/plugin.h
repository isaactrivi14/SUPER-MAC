// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QStylePlugin>

/**
 * Stands in for the plugin of Union, KDE's style: it has the same name, because KDE only gives
 * the applications of Qt Quick the matching style if the widgets have the one called "Union".
 * The image keeps the real one aside, in CRISTAL_UNION, and this one loads it from there.
 */
class CristalPlugin : public QStylePlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QStyleFactoryInterface_iid FILE "cristal.json")

public:
    using QStylePlugin::QStylePlugin;

    QStyle *create(const QString &key) override;
};
