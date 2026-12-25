// SPDX-License-Identifier: GPL-3.0-or-later
#include "frostedstyle.h"

#include <KWindowEffects>
#include <KWindowShadow>
#include <QMenu>
#include <QMenuBar>
#include <QGraphicsObject>
#include <QGraphicsView>
#include <QLibrary>
#include <QPainter>
#include <QPainterPath>
#include <QStyleFactory>
#include <QStyleOption>
#include <QWindow>
#include <cmath>

namespace
{
constexpr qreal MenuAlpha = 0.94;
constexpr int RowRadius = 9; // --row-radius
constexpr int TileRoom = 6;
constexpr int AddressRadius = 11;
constexpr int CheckGap = 8; // between a list row's check mark and its label
constexpr int MenuRadius = 10;
constexpr int MenuPadding = 5;
constexpr int MenuMinimumWidth = 190;
constexpr int SeparatorHeight = 9;
constexpr int SeparatorInset = 10;
constexpr int ShadowSize = 26;
constexpr int ShadowOffset = 5;
constexpr qreal ShadowStrength = 0.30;

const QMenu *popupMenu(const QWidget *widget)
{
    const auto menu = qobject_cast<const QMenu *>(widget);
    return menu && menu->isWindow() ? menu : nullptr;
}

/** A soft shadow around a rounded rectangle, with the rectangle itself cut out. */
QImage menuShadow(int corner)
{
    const int middle = 1;
    const int side = 2 * (ShadowSize + corner) + middle;
    const QSizeF box(2 * corner + middle, 2 * corner + middle);
    // Signed distance from a pixel to the rounded rectangle, moved down by dy.
    const auto distance = [&](int x, int y, qreal dy) {
        const qreal qx = std::abs(x + 0.5 - side / 2.0) - box.width() / 2 + MenuRadius;
        const qreal qy = std::abs(y + 0.5 - side / 2.0 - dy) - box.height() / 2 + MenuRadius;
        return std::hypot(std::max(qx, 0.0), std::max(qy, 0.0)) + std::min(std::max(qx, qy), 0.0) - MenuRadius;
    };
    QImage image(side, side + ShadowOffset, QImage::Format_ARGB32_Premultiplied);
    for (int y = 0; y < image.height(); ++y) {
        for (int x = 0; x < image.width(); ++x) {
            const qreal fade = 1.0 - std::clamp(distance(x, y, ShadowOffset) / ShadowSize, 0.0, 1.0);
            const qreal outside = std::clamp(distance(x, y, 0) + 0.5, 0.0, 1.0);
            image.setPixelColor(x, y, QColor::fromRgbF(0.04, 0.07, 0.15, ShadowStrength * std::pow(fade, 2.4) * outside));
        }
    }
    return image;
}

void installMenuShadow(QWindow *window)
{
    // Straight edges only start below the offset shadow's own corners.
    constexpr int corner = MenuRadius + ShadowOffset;
    static const QImage image = menuShadow(corner);
    const int size = ShadowSize + corner;
    const int bottom = size + ShadowOffset;
    const int right = image.width() - size;
    const int low = image.height() - bottom;
    const auto tile = [](const QRect &rect) {
        auto result = KWindowShadowTile::Ptr::create();
        result->setImage(image.copy(rect));
        return result;
    };
    // The surface is recreated each time a menu opens, so the shadow is too.
    qDeleteAll(window->findChildren<KWindowShadow *>(Qt::FindDirectChildrenOnly));
    auto shadow = new KWindowShadow(window);
    shadow->setTopLeftTile(tile(QRect(0, 0, size, size)));
    shadow->setTopTile(tile(QRect(size, 0, 1, ShadowSize)));
    shadow->setTopRightTile(tile(QRect(right, 0, size, size)));
    shadow->setRightTile(tile(QRect(image.width() - ShadowSize, size, ShadowSize, 1)));
    shadow->setBottomRightTile(tile(QRect(right, low, size, bottom)));
    shadow->setBottomTile(tile(QRect(size, image.height() - ShadowSize - ShadowOffset, 1, ShadowSize + ShadowOffset)));
    shadow->setBottomLeftTile(tile(QRect(0, low, size, bottom)));
    shadow->setLeftTile(tile(QRect(0, size, ShadowSize, 1)));
    shadow->setPadding(QMargins(ShadowSize, ShadowSize, ShadowSize, ShadowSize + ShadowOffset));
    shadow->setWindow(window);
    shadow->create();
}

/** One filled shape with its outline inside it, so no see-through rim is left. */
void drawMenuPanel(QPainter *painter, const QMenu *menu)
{
    QColor fill = menu->palette().color(QPalette::Base);
    const bool light = fill.lightnessF() > 0.5;
    if (KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind)) {
        fill.setAlphaF(MenuAlpha);
    }
    QColor line = light ? QColor(20, 28, 43) : QColor(Qt::white);
    line.setAlphaF(light ? 0.08 : 0.12);
    const QRectF rect(menu->rect());
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(Qt::NoPen);
    painter->setBrush(fill);
    painter->drawRoundedRect(rect, MenuRadius, MenuRadius);
    painter->setBrush(Qt::NoBrush);
    painter->setPen(QPen(line, 1));
    painter->drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), MenuRadius - 0.5, MenuRadius - 0.5);
    painter->restore();
}

/**
 * Rows in QtQuick apps (System Settings' sidebar) arrive without a widget and
 * already spaced, so fill them; Union would inset them again, leaving a thin bar.
 */
void drawQuickRow(QPainter *painter, const QStyleOption *option)
{
    const bool selected = option->state & QStyle::State_Selected;
    if (!selected && !(option->state & QStyle::State_MouseOver)) {
        return;
    }
    QColor fill = option->palette.color(QPalette::Highlight);
    fill.setAlphaF(selected ? 1.0 : 0.15);
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(Qt::NoPen);
    painter->setBrush(fill);
    painter->drawRoundedRect(QRectF(option->rect).adjusted(4, 0, -4, 0), RowRadius, RowRadius);
    painter->restore();
}

/** The Dolphin file being painted, if any. */
const QGraphicsObject *dolphinItem(const QPainter *painter, const QRect &tile, const QGraphicsView *view)
{
    const auto items = view->items(painter->transform().map(QPointF(tile.center())).toPoint());
    for (QGraphicsItem *item : items) {
        const QGraphicsObject *object = item->toGraphicsObject();
        if (object && object->inherits("KStandardItemListWidget")) {
            return object;
        }
    }
    return nullptr;
}

/** Dolphin's tile ends right at the caption; use the free space around it in the icon view. */
QRectF roomyTile(const QRect &tile, const QRectF &bounds)
{
    constexpr int iconViewHeight = 56;
    if (tile.height() < iconViewHeight || !bounds.contains(tile)) {
        return tile;
    }
    return QRectF(tile).adjusted(-TileRoom, -TileRoom, TileRoom, TileRoom).intersected(bounds);
}

/** Where Dolphin will draw an item's caption, in item coordinates; empty if unknown. */
QRectF dolphinCaption(const QGraphicsObject *item)
{
    // Not public API, so resolved at run time: without it, selections are simply solid.
    using TextRect = QRectF (*)(const void *);
    static const auto textRect = reinterpret_cast<TextRect>(QLibrary(QStringLiteral("dolphinprivate"), 6).resolve("_ZNK23KStandardItemListWidget8textRectEv"));
    return textRect && item ? textRect(static_cast<const QObject *>(item)) : QRectF();
}

/** Files in Dolphin. Selected: a pale tile, with the accent only behind the caption. */
bool drawDolphinFile(QPainter *painter, const QStyleOption *option, const QWidget *widget)
{
    const auto view = widget ? qobject_cast<const QGraphicsView *>(widget->parentWidget()) : nullptr;
    if (!view || !view->scene()) {
        return false;
    }
    const bool selected = option->state & QStyle::State_Selected;
    const bool overlay = painter->device()->devType() == QInternal::Pixmap; // hover, faded in on top
    if (selected == overlay) {
        return selected; // nothing to add on a selected file; Union handles the rest
    }
    const QGraphicsObject *item = overlay ? nullptr : dolphinItem(painter, option->rect, view);
    const QRectF bounds = overlay ? QRectF(QPointF(), QSizeF(painter->device()->width(), painter->device()->height()) / painter->device()->devicePixelRatio())
        : item                    ? item->boundingRect()
                                  : QRectF(option->rect);
    const QRectF tile = roomyTile(option->rect, bounds);
    const QRectF caption = dolphinCaption(item);
    const QColor accent = option->palette.color(QPalette::Highlight);
    const auto tint = [&](qreal alpha) {
        QColor color = accent;
        color.setAlphaF(alpha);
        return color;
    };
    // Beside the icon (compact and details views) the accent fills the whole row.
    const bool below = caption.isValid() && caption.center().y() - tile.center().y() > 0.15 * tile.height();
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    if (overlay) {
        painter->setPen(Qt::NoPen);
        painter->setBrush(tint(0.12));
        painter->drawRoundedRect(tile, RowRadius, RowRadius);
        painter->restore();
        return true;
    }
    if (below) {
        painter->setPen(QPen(tint(0.45), 1));
        painter->setBrush(tint(0.16));
        painter->drawRoundedRect(tile.adjusted(0.5, 0.5, -0.5, -0.5), RowRadius, RowRadius);
    }
    painter->setPen(Qt::NoPen);
    painter->setBrush(accent);
    const QRectF pill = below ? caption.adjusted(-6, 0, 6, 2).intersected(tile.adjusted(3, 3, -3, -3)) : tile;
    painter->drawRoundedRect(pill, below ? 6 : RowRadius, below ? 6 : RowRadius);
    painter->restore();
    return true;
}

bool isPlainSeparator(const QStyleOption *option)
{
    const auto item = qstyleoption_cast<const QStyleOptionMenuItem *>(option);
    return item && item->menuItemType == QStyleOptionMenuItem::Separator && item->text.isEmpty() && item->icon.isNull();
}
}

FrostedStyle::FrostedStyle(QStyle *base)
    : QProxyStyle(base)
{
}

QStyle *FrostedStyle::create()
{
    // Pick our CSS without requiring a separate unionStyle setting.
    if (!qEnvironmentVariableIsSet("UNION_STYLE_NAME")) {
        qputenv("UNION_STYLE_NAME", "breeze-revamped");
    }
    QStyle *base = QStyleFactory::create(QStringLiteral("Union"));
    if (!base) {
        base = QStyleFactory::create(QStringLiteral("Breeze"));
    }
    return new FrostedStyle(base); // a null base makes QProxyStyle use the platform default
}

/** Is this Dolphin's address bar, or a part of it? CSS cannot tell it from other fields. */
static const QWidget *addressBar(const QWidget *widget)
{
    while (widget && !widget->inherits("KUrlNavigator")) {
        widget = widget->parentWidget();
    }
    return widget;
}

/** A pane of glass, faintly tinted with the accent. */
static void drawGlass(QPainter *painter, const QStyleOption *option, bool focused, int radius = AddressRadius)
{
    const auto tint = [option](qreal alpha) {
        QColor colour = option->palette.color(QPalette::Active, QPalette::Highlight);
        colour.setAlphaF(alpha);
        return colour;
    };
    const QRectF rect = QRectF(option->rect).adjusted(0.5, 0.5, -0.5, -0.5);
    QLinearGradient glass(rect.topLeft(), rect.bottomLeft());
    glass.setColorAt(0, tint(0.10));
    glass.setColorAt(1, tint(0.05));
    painter->save();
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(QPen(tint(focused ? 0.7 : 0.16), 1));
    painter->setBrush(glass);
    painter->drawRoundedRect(rect, radius, radius);
    painter->restore();
}

static bool hasCheckMark(const QStyleOption *option)
{
    const auto item = qstyleoption_cast<const QStyleOptionViewItem *>(option);
    return item && (item->features & QStyleOptionViewItem::HasCheckIndicator);
}

int FrostedStyle::pixelMetric(PixelMetric metric, const QStyleOption *option, const QWidget *widget) const
{
    if (popupMenu(widget)) {
        if (metric == PM_MenuHMargin || metric == PM_MenuVMargin) {
            return MenuPadding;
        }
        if (metric == PM_MenuPanelWidth) {
            return 0;
        }
    }
    return QProxyStyle::pixelMetric(metric, option, widget);
}

QSize FrostedStyle::sizeFromContents(ContentsType type, const QStyleOption *option, const QSize &size, const QWidget *widget) const
{
    if (type == CT_MenuItem && popupMenu(widget)) {
        if (isPlainSeparator(option)) {
            return QSize(size.width(), SeparatorHeight);
        }
        return QProxyStyle::sizeFromContents(type, option, size, widget).expandedTo(QSize(MenuMinimumWidth, 0));
    }
    if (type == CT_ItemViewItem && hasCheckMark(option)) {
        return QProxyStyle::sizeFromContents(type, option, size, widget) + QSize(CheckGap, 0);
    }
    return QProxyStyle::sizeFromContents(type, option, size, widget);
}

QRect FrostedStyle::subElementRect(SubElement element, const QStyleOption *option, const QWidget *widget) const
{
    const QRect rect = QProxyStyle::subElementRect(element, option, widget);
    if ((element == SE_ItemViewItemText || element == SE_ItemViewItemDecoration) && hasCheckMark(option)) {
        return option->direction == Qt::RightToLeft ? rect.adjusted(0, 0, -CheckGap, 0) : rect.adjusted(CheckGap, 0, 0, 0);
    }
    return rect;
}

void FrostedStyle::polish(QWidget *widget)
{
    QProxyStyle::polish(widget);
    if (qobject_cast<QMenu *>(widget)) {
        widget->installEventFilter(this);
    }
}

void FrostedStyle::unpolish(QWidget *widget)
{
    widget->removeEventFilter(this);
    QProxyStyle::unpolish(widget);
}

bool FrostedStyle::eventFilter(QObject *object, QEvent *event)
{
    if (auto menu = qobject_cast<QMenu *>(object); menu && menu->isWindow() && menu->windowHandle()) {
        if (event->type() == QEvent::Show || event->type() == QEvent::Resize) {
            // A region has no smooth edges, so keep it just inside the panel.
            QPainterPath path;
            path.addRoundedRect(QRectF(menu->rect()).adjusted(1, 1, -1, -1), MenuRadius, MenuRadius);
            KWindowEffects::enableBlurBehind(menu->windowHandle(), true, QRegion(path.toFillPolygon().toPolygon()));
        }
        if (event->type() == QEvent::Show) {
            installMenuShadow(menu->windowHandle());
        }
    }
    return QProxyStyle::eventFilter(object, event);
}

void FrostedStyle::drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const
{
    if (element == CE_ItemViewItem && !widget) {
        const auto item = qstyleoption_cast<const QStyleOptionViewItem *>(option);
        if (item && item->text.isEmpty() && item->icon.isNull()) {
            drawQuickRow(painter, option);
            return;
        }
    }
    if (element == CE_ItemViewItem && hasCheckMark(option)) {
        // Union puts the label right against the check mark; Qt's own painting asks subElementRect()
        QCommonStyle::drawControl(element, option, painter, widget);
        return;
    }
    if (element == CE_MenuItem && popupMenu(widget) && isPlainSeparator(option)) {
        QColor line = option->palette.color(QPalette::WindowText);
        line.setAlphaF(0.20);
        const QRect rect = option->rect;
        painter->fillRect(QRect(rect.x() + SeparatorInset, rect.center().y(), rect.width() - 2 * SeparatorInset, 1), line);
        return;
    }
    QProxyStyle::drawControl(element, option, painter, widget);
}

void FrostedStyle::drawComplexControl(ComplexControl control, const QStyleOptionComplex *option, QPainter *painter, const QWidget *widget) const
{
    if (control == CC_ComboBox && addressBar(widget)) {
        // The address bar while typing a path
        drawGlass(painter, option, option->state & State_HasFocus);
        QStyleOption arrow(*option);
        arrow.rect = subControlRect(CC_ComboBox, option, SC_ComboBoxArrow, widget);
        const int size = pixelMetric(PM_SmallIconSize, option, widget);
        arrow.rect = alignedRect(option->direction, Qt::AlignCenter, QSize(size, size), arrow.rect);
        drawPrimitive(PE_IndicatorArrowDown, &arrow, painter, widget);
        return;
    }
    QProxyStyle::drawComplexControl(control, option, painter, widget);
}

void FrostedStyle::drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const
{
    if (element == PE_PanelLineEdit && !widget) {
        // Text fields in QtQuick apps, for which Union paints nothing
        painter->save();
        painter->setOpacity(painter->opacity() * (option->state & State_Enabled ? 1.0 : 0.5));
        drawGlass(painter, option, option->state & State_HasFocus, RowRadius);
        painter->restore();
        return;
    }
    if (element == PE_PanelLineEdit || element == PE_FrameLineEdit) {
        if (const QWidget *bar = addressBar(widget)) {
            // Nothing for the text field inside it, nor for the frame of what was just painted
            if (bar == widget && element == PE_PanelLineEdit) {
                drawGlass(painter, option, option->state & State_HasFocus);
            }
            return;
        }
    }
    if (element == PE_IndicatorItemViewItemCheck) {
        // Union only knows the check mark of a check box
        QStyleOptionButton box;
        box.QStyleOption::operator=(*option);
        box.state &= ~(State_HasFocus | State_Selected);
        QProxyStyle::drawPrimitive(PE_IndicatorCheckBox, &box, painter, nullptr);
        return;
    }
    if (element == PE_PanelItemViewItem && drawDolphinFile(painter, option, widget)) {
        return;
    }
    if (element == PE_FrameFocusRect && widget) {
        if (const auto view = qobject_cast<const QGraphicsView *>(widget->parentWidget())) {
            // A selected file already has an outline; the current one gets the same tile, unfilled.
            const QGraphicsObject *item = option->state & State_Selected ? nullptr : dolphinItem(painter, option->rect, view);
            if (item) {
                QColor line = option->palette.color(QPalette::Highlight);
                line.setAlphaF(0.45);
                painter->save();
                painter->setRenderHint(QPainter::Antialiasing);
                painter->setPen(QPen(line, 1));
                painter->setBrush(Qt::NoBrush);
                painter->drawRoundedRect(roomyTile(option->rect, item->boundingRect()).adjusted(0.5, 0.5, -0.5, -0.5), RowRadius, RowRadius);
                painter->restore();
            }
            return;
        }
    }
    if (const QMenu *menu = popupMenu(widget); menu && (element == PE_PanelMenu || element == PE_FrameMenu)) {
        if (element == PE_PanelMenu) {
            drawMenuPanel(painter, menu);
        }
        return;
    }
    QProxyStyle::drawPrimitive(element, option, painter, widget);
}
