// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include <QApplication>
#include <QProxyStyle>
#include <QTextStream>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    const QStyle *style = QApplication::style();
    QTextStream out(stdout);
    out << style->metaObject()->className();
    if (const auto proxy = qobject_cast<const QProxyStyle *>(style)) {
        out << " over " << proxy->baseStyle()->metaObject()->className();
    }
    out << Qt::endl;
    return 0;
}
