// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QProxyStyle>

/**
 * Wraps Union, which draws every control from our CSS, and paints what CSS
 * cannot express: context menus with a shadow and blur, Dolphin's selected
 * files and address bar, and evenly filled rows in QtQuick apps.
 */
class FrostedStyle : public QProxyStyle
{
    Q_OBJECT
public:
    static QStyle *create();

    void polish(QWidget *widget) override;
    void unpolish(QWidget *widget) override;
    using QProxyStyle::polish;
    using QProxyStyle::unpolish;

    void drawControl(ControlElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;
    void drawPrimitive(PrimitiveElement element, const QStyleOption *option, QPainter *painter, const QWidget *widget) const override;
    void drawComplexControl(ComplexControl control, const QStyleOptionComplex *option, QPainter *painter, const QWidget *widget) const override;
    int pixelMetric(PixelMetric metric, const QStyleOption *option = nullptr, const QWidget *widget = nullptr) const override;
    QSize sizeFromContents(ContentsType type, const QStyleOption *option, const QSize &size, const QWidget *widget) const override;
    QRect subElementRect(SubElement element, const QStyleOption *option, const QWidget *widget = nullptr) const override;
    bool eventFilter(QObject *object, QEvent *event) override;

private:
    explicit FrostedStyle(QStyle *base);
};
