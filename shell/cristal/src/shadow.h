// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include "material.h"

#include <QImage>
#include <QList>
#include <QMargins>

namespace Cristal
{
/** The shadow of a popup of any size, in the eight pieces that KWin puts around it. */
struct Shadow
{
    enum Piece { Top, TopRight, Right, BottomRight, Bottom, BottomLeft, Left, TopLeft, Pieces };

    QMargins reach; // how far it goes on each side
    QList<QImage> pieces;
};

/**
 * Draws the shadow of the design around a rounded rectangle, and leaves out what is under it,
 * because the glass would show it.
 */
Shadow shadowAround(int radius, const Material &material);
}
