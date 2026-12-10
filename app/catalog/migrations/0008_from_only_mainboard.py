"""Only the mainboard repair keeps an "ab" price (owner, call of 9 Dec 2026: "nur Mainboard-Reparatur ab, alles andere
Festpreis"). Every other price becomes a fixed price; the client sets the amounts himself in the admin."""
from django.db import migrations

KEEP = {"mainboard"}


def fixed_prices(apps, schema_editor):
    RepairType = apps.get_model("catalog", "RepairType")
    RepairType.objects.exclude(key__in=KEEP).update(default_from=False)
    for name in ("Price", "ScheduledPriceChange"):
        Model = apps.get_model("catalog", name)
        Model.objects.filter(is_from=True).exclude(repair__key__in=KEEP).update(is_from=False)


class Migration(migrations.Migration):
    dependencies = [("catalog", "0007_offered_parts")]
    operations = [migrations.RunPython(fixed_prices, migrations.RunPython.noop)]
