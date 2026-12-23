// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "glass.h"

#include <KWindowEffects>

#include <QPainter>
#include <QPainterPath>
#include <QPalette>

namespace
{
/** What is between two shapes. */
QPainterPath between(const QPainterPath &a, const QPainterPath &b)
{
    QPainterPath path = a;
    path.addPath(b);
    path.setFillRule(Qt::OddEvenFill);
    return path;
}

QPainterPath rounded(const QRectF &rect, qreal radius)
{
    QPainterPath path;
    path.addRoundedRect(rect, radius, radius);
    return path;
}
}

const Cristal::Material &Cristal::materialFor(const QPalette &palette)
{
    return palette.color(QPalette::Window).lightnessF() < 0.5 ? night : day;
}

QColor Cristal::tint(const QPalette &palette)
{
    QColor colour = palette.color(QPalette::Base);
    colour.setAlphaF(materialFor(palette).tint);
    return colour;
}

bool Cristal::blurs()
{
    static const QByteArray asked = qgetenv("LUCIUS_CRISTAL");
    if (asked == "0") {
        return false;
    }
    return asked == "force" || KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind);
}

QRegion Cristal::roundedRegion(const QRect &rect, int radius)
{
    const int r = radius + 1;
    const int d = 2 * r;
    if (rect.width() < d || rect.height() < d) {
        return rect;
    }
    QRegion region = QRegion(rect.adjusted(r, 0, -r, 0)) + QRegion(rect.adjusted(0, r, 0, -r));
    const int right = rect.right() - d + 1;
    const int bottom = rect.bottom() - d + 1;
    for (const QPoint corner : {rect.topLeft(), QPoint(right, rect.top()), QPoint(rect.left(), bottom), QPoint(right, bottom)}) {
        region += QRegion(QRect(corner, QSize(d, d)), QRegion::Ellipse);
    }
    return region;
}

void Cristal::paintPopup(QPainter *painter, const QRect &rect, int radius, const QPalette &palette)
{
    const Material &material = materialFor(palette);
    const QRectF area(rect);
    const QPainterPath shape = rounded(area, radius);

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->fillPath(shape, tint(palette));
    painter->fillPath(between(shape, rounded(area.adjusted(1, 1, -1, -1), radius - 1)), QColor::fromRgba(material.rim));
    // One pixel of light that follows the corners, as an inset shadow of CSS does.
    painter->setClipRect(QRectF(area.left(), area.top(), area.width(), radius), Qt::IntersectClip);
    painter->fillPath(between(shape, shape.translated(0, 1)), QColor::fromRgba(material.highlight));
    painter->restore();

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setClipRect(QRectF(area.left(), area.bottom() - radius, area.width(), radius), Qt::IntersectClip);
    painter->fillPath(between(shape, shape.translated(0, -1)), QColor::fromRgba(material.reflection));
    painter->restore();
}
