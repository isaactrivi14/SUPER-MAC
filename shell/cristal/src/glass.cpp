// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "glass.h"

#include <KWindowEffects>

#include <QHash>
#include <QHashFunctions>
#include <QPaintDevice>
#include <QPainter>
#include <QPainterPath>
#include <QPalette>
#include <QPixmap>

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

struct PopupKey
{
    const Cristal::Material *material;
    int radius;
    QRgb tint;
    int dprKey;

    bool operator==(const PopupKey &other) const = default;
};

size_t qHash(const PopupKey &key, size_t seed = 0) noexcept
{
    return qHashMulti(seed, key.material, key.radius, key.tint, key.dprKey);
}

void drawPopupDirect(QPainter *painter, const QRect &rect, int radius, const Cristal::Material &material, const QColor &fill)
{
    const QRectF area(rect);
    const QPainterPath shape = rounded(area, radius);

    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->fillPath(shape, fill);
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

QPixmap popupNineSlice(const Cristal::Material &material, int radius, const QColor &tint, qreal dpr)
{
    static QHash<PopupKey, QPixmap> cache;
    const int dprKey = qRound(dpr * 100.0);
    const PopupKey key{&material, radius, tint.rgba(), dprKey};
    if (const auto it = cache.constFind(key); it != cache.cend()) {
        return it.value();
    }

    // Minimal square large enough for four untouched corners plus a 2 px stretchable centre.
    const int side = 2 * radius + 2;
    QPixmap sheet(qRound(side * dpr), qRound(side * dpr));
    sheet.setDevicePixelRatio(dpr);
    sheet.fill(Qt::transparent);

    QPainter p(&sheet);
    drawPopupDirect(&p, QRect(0, 0, side, side), radius, material, tint);

    if (cache.size() >= 16) {
        cache.clear();
    }
    return cache.insert(key, sheet).value();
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
    const QColor fill = tint(palette);
    const int minSide = 2 * radius + 2;
    const QPaintDevice *device = painter->device();
    const qreal dpr = device ? device->devicePixelRatioF() : 0.0;
    const bool aligned = dpr > 0.0 && qAbs(radius * dpr - qRound(radius * dpr)) < 0.01
        && qAbs(2.0 * dpr - qRound(2.0 * dpr)) < 0.01;
    if (radius <= 0 || rect.width() < minSide || rect.height() < minSide || !aligned) {
        drawPopupDirect(painter, rect, radius, material, fill);
        return;
    }

    const QPixmap sheet = popupNineSlice(material, radius, fill, dpr);
    const int r = radius;
    const int sr = qRound(r * dpr);
    const int sm = sheet.width() - 2 * sr;
    if (sm < 1) {
        drawPopupDirect(painter, rect, radius, material, fill);
        return;
    }
    const int x0 = rect.left();
    const int x1 = rect.left() + r;
    const int x2 = rect.right() + 1 - r;
    const int y0 = rect.top();
    const int y1 = rect.top() + r;
    const int y2 = rect.bottom() + 1 - r;
    const int cw = x2 - x1;
    const int ch = y2 - y1;

    // 9-slice blit: untouched corners, stretched straight edges and centre.
    painter->drawPixmap(QRect(x0, y0, r, r), sheet, QRect(0, 0, sr, sr));
    painter->drawPixmap(QRect(x1, y0, cw, r), sheet, QRect(sr, 0, sm, sr));
    painter->drawPixmap(QRect(x2, y0, r, r), sheet, QRect(sr + sm, 0, sr, sr));
    painter->drawPixmap(QRect(x0, y1, r, ch), sheet, QRect(0, sr, sr, sm));
    painter->drawPixmap(QRect(x1, y1, cw, ch), sheet, QRect(sr, sr, sm, sm));
    painter->drawPixmap(QRect(x2, y1, r, ch), sheet, QRect(sr + sm, sr, sr, sm));
    painter->drawPixmap(QRect(x0, y2, r, r), sheet, QRect(0, sr + sm, sr, sr));
    painter->drawPixmap(QRect(x1, y2, cw, r), sheet, QRect(sr, sr + sm, sm, sr));
    painter->drawPixmap(QRect(x2, y2, r, r), sheet, QRect(sr + sm, sr + sm, sr, sr));
}
