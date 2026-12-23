// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "material.h"

#include <QColor>
#include <QRect>
#include <QRegion>

class QPainter;
class QPalette;

namespace Cristal
{
/** Áurea has one glass by day and another by night: the colours of the window tell which. */
const Material &materialFor(const QPalette &palette);

/** The colour of the glass: the one of the lists of the colour scheme, seen through. */
QColor tint(const QPalette &palette);

/**
 * Whether KWin blurs what is behind the windows. It does not without a graphics card, and then
 * everything stays solid: text over a sharp picture is hard to read.
 *
 * LUCIUS_CRISTAL=0 turns the glass off. LUCIUS_CRISTAL=force draws it without any blur, to
 * look at its shapes where there is no graphics card.
 */
bool blurs();

/** A rounded rectangle for KWin to blur. A region has no soft edge, so it never reaches the curve. */
QRegion roundedRegion(const QRect &rect, int radius);

/** The surface of a popup: tint, rim, the light above and its reflection below. */
void paintPopup(QPainter *painter, const QRect &rect, int radius, const QPalette &palette);
}
