// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <QStyleOptionButton>
#include <QStyleOptionToolButton>

#include <optional>

class QWidget;

/**
 * The last touches: what the style below and the widgets of KDE leave short of the design, and
 * the style sheet cannot reach.
 */
namespace Touches
{
/**
 * The bar that shows how full a disk is, a part that only KDE has. Its widget asks for the number
 * of the part with this hint, taking the name of the part for a moment (see KStyleExtensions). When
 * nobody answers, it paints one with the metal of twenty years ago.
 */
constexpr auto askForPart = QStyle::StyleHint(0xff000001);
constexpr auto capacityBar = QStyle::ControlElement(QStyle::CE_CustomBase + 1);

/**
 * A raised tool button of Qt Quick, told as those of QtWidgets are: they always say how their menu
 * would open, even without one. Union gives no face to the buttons that say nothing, and their
 * text ends up on whatever is behind them. Nothing for the buttons that are drawn right.
 */
std::optional<QStyleOptionToolButton> raised(const QStyleOption *option);

/**
 * A button of a dialog, without the mark that it could become the main one. All of them have it,
 * and Union paints them all as if they already were. The one that is has another mark of its own.
 */
std::optional<QStyleOptionButton> ordinary(const QStyleOption *option);

/** Whether there is nothing to scroll. The thumb would be a bar from end to end. */
bool isIdleScrollBar(const QStyleOption *option);

/** The list of places of the file manager and of the file dialogs. */
bool isPlaces(const QWidget *widget);

/** The location bar of the same ones. */
bool isLocation(const QWidget *widget);

/** Takes the places away from the edges of their panel. The one of a window gets wider for them,
 *  unless somebody has already chosen how wide it is. */
void indentPlaces(QWidget *places);

/** Takes the path away from the round end of its bar. The field to type one fills all of it. */
void indentLocation(QWidget *location);

/** Leaves either of them as KDE made it, for another style. */
void undoIndent(QWidget *widget);

/** The status of a page of the file manager. It asks the style for a background, and then covers it
 *  with the one of the box where it keeps its parts. */
bool isPageStatus(const QWidget *widget);

/** Lets the background of the style be seen, or covers it again. */
void uncover(QWidget *pageStatus, bool uncovered = true);
}
