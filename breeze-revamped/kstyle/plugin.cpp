// SPDX-License-Identifier: GPL-3.0-or-later
#include "frostedstyle.h"
#include <QStylePlugin>

class BreezeRevampedPlugin : public QStylePlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QStyleFactoryInterface_iid FILE "breezerevamped.json")
public:
    QStyle *create(const QString &key) override
    {
        return key.compare(QLatin1String("BreezeRevamped"), Qt::CaseInsensitive) == 0 ? FrostedStyle::create() : nullptr;
    }
};

#include "plugin.moc"
