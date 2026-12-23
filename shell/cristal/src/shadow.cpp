// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#include "shadow.h"

#include <QPoint>

#include <algorithm>
#include <cmath>
#include <iterator>
#include <numbers>
#include <vector>

namespace
{
/** How much of a straight edge, blurred, there is at this distance outside it. */
double fade(double distance, double sigma)
{
    return 0.5 * std::erfc(distance / (sigma * std::numbers::sqrt2));
}

/** How far a point is from a rounded square that goes from `near` to `far`; negative inside. */
double outside(QPointF point, double near, double far, double radius)
{
    const double half = (far - near) / 2 - radius;
    const double x = std::abs(point.x() - (near + far) / 2) - half;
    const double y = std::abs(point.y() - (near + far) / 2) - half;
    return std::hypot(std::max(x, 0.0), std::max(y, 0.0)) + std::min(std::max(x, y), 0.0) - radius;
}

/** How much of a pixel is inside a shape whose edge is at this distance. */
double cover(double distance)
{
    return std::clamp(0.5 - distance, 0.0, 1.0);
}

/** A colour of the design, in parts of one. */
struct Ink
{
    explicit Ink(QRgb colour)
        : red(qRed(colour) / 255.0)
        , green(qGreen(colour) / 255.0)
        , blue(qBlue(colour) / 255.0)
        , alpha(qAlpha(colour) / 255.0)
    {
    }

    double red;
    double green;
    double blue;
    double alpha;
};

/** What there is in a pixel, with the colour multiplied by the alpha. */
struct Pixel
{
    double red = 0;
    double green = 0;
    double blue = 0;
    double alpha = 0;

    void addBelow(const Ink &ink, double strength)
    {
        const double part = ink.alpha * strength * (1 - alpha);
        red += ink.red * part;
        green += ink.green * part;
        blue += ink.blue * part;
        alpha += part;
    }

    QRgb seenThrough(double strength) const
    {
        const auto level = [strength](double value) { return int(255 * value * strength + 0.5); };
        return qRgba(level(red), level(green), level(blue), level(alpha));
    }
};
}

Cristal::Shadow Cristal::shadowAround(int radius, const Material &material)
{
    // A small thing throws a small shadow: the tooltips do without the widest layer.
    std::vector<ShadowLayer> layers;
    std::ranges::copy_if(material.shadow, std::back_inserter(layers), [radius](const ShadowLayer &layer) {
        return layer.sigma <= 2.5 * radius;
    });

    // The shape is as large as it takes for the middle of its sides to know nothing of the corners.
    int inner = radius;
    QMargins reach(1, 1, 1, 1);
    for (const ShadowLayer &layer : layers) {
        const double blur = 2.5 * layer.sigma; // what is left beyond is less than one step of colour
        inner = std::max(inner, int(std::ceil(blur - layer.spread + layer.y)));
        const int side = int(std::ceil(blur + layer.spread));
        const int down = int(std::ceil(layer.y));
        reach = QMargins(std::max(reach.left(), side), std::max(reach.top(), side - down),
                         std::max(reach.right(), side), std::max(reach.bottom(), side + down));
    }
    const int size = 2 * inner + 1;
    const QSize whole(reach.left() + size + reach.right(), reach.top() + size + reach.bottom());

    // A blurred square is one fade across times another one down. That is enough for the wide
    // layers, which are too soft to show a rounded corner. The narrow ones follow the edge.
    struct Layer
    {
        ShadowLayer shape;
        Ink ink;
        std::vector<double> across;
        std::vector<double> down;
    };
    std::vector<Layer> drawn;
    for (const ShadowLayer &layer : layers) {
        const auto profile = [&layer, size](int count, int start, double offset) {
            std::vector<double> values(count);
            for (int i = 0; i < count; ++i) {
                const double at = i - start + 0.5 - offset;
                values[i] = fade(-layer.spread - at, layer.sigma) * fade(at - size - layer.spread, layer.sigma);
            }
            return values;
        };
        const bool narrow = layer.sigma < radius / 4.0;
        drawn.push_back({layer, Ink(layer.colour), narrow ? std::vector<double>() : profile(whole.width(), reach.left(), 0),
                         narrow ? std::vector<double>() : profile(whole.height(), reach.top(), layer.y)});
    }

    const Ink edge(material.edge);
    QImage image(whole, QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    for (int row = 0; row < whole.height(); ++row) {
        QRgb *line = reinterpret_cast<QRgb *>(image.scanLine(row));
        for (int column = 0; column <= reach.left() + inner; ++column) {
            const QPointF at(column - reach.left() + 0.5, row - reach.top() + 0.5);
            const double distance = outside(at, 0, size, radius);
            if (distance <= -0.5) {
                continue; // under the popup
            }
            Pixel pixel;
            // Half a pixel of line around the shape, over the shadow.
            pixel.addBelow(edge, cover(distance - 0.5) - cover(distance));
            for (const Layer &layer : drawn) {
                const ShadowLayer &shape = layer.shape;
                if (!layer.across.empty()) {
                    pixel.addBelow(layer.ink, layer.across[column] * layer.down[row]);
                } else if (distance < 3 * shape.sigma + shape.spread + shape.y) {
                    const double corner = std::max(0.0, radius + shape.spread);
                    pixel.addBelow(layer.ink, fade(outside(at - QPointF(0, shape.y), -shape.spread, size + shape.spread, corner), shape.sigma));
                }
            }
            // Both sides are the same one.
            line[column] = line[whole.width() - 1 - column] = pixel.seenThrough(1 - cover(distance));
        }
    }

    const int left = reach.left() + inner;
    const int top = reach.top() + inner;
    const int right = whole.width() - left - 1;
    const int bottom = whole.height() - top - 1;
    Shadow shadow{reach, QList<QImage>(Shadow::Pieces)};
    shadow.pieces[Shadow::TopLeft] = image.copy(0, 0, left, top);
    shadow.pieces[Shadow::Top] = image.copy(left, 0, 1, top);
    shadow.pieces[Shadow::TopRight] = image.copy(left + 1, 0, right, top);
    shadow.pieces[Shadow::Left] = image.copy(0, top, left, 1);
    shadow.pieces[Shadow::Right] = image.copy(left + 1, top, right, 1);
    shadow.pieces[Shadow::BottomLeft] = image.copy(0, top + 1, left, bottom);
    shadow.pieces[Shadow::Bottom] = image.copy(left, top + 1, 1, bottom);
    shadow.pieces[Shadow::BottomRight] = image.copy(left + 1, top + 1, right, bottom);
    return shadow;
}
