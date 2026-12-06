"""Client, 6 Dec 2026: the most asked-for repairs first (display, battery, charging port, diagnosis) and the diagnosis
("Fehlerdiagnose") in the repair menu of every device. Reorders every device type's list (and each console type's),
adds the diagnosis where it is missing and makes it a big card. Same rule as catalog.services.prioritise, copied here
so the migration does not depend on code that may change later."""

from django.db import migrations

PRIORITY = ("display", "battery", "port", "cport")
DIAGNOSIS_AT = 3


def _order(keys):
    first = [k for k in PRIORITY if k in keys]
    rest = [k for k in keys if k not in first and k != "diagnosis"]
    out = first + rest
    out.insert(min(DIAGNOSIS_AT, len(out)), "diagnosis")
    return out


def forwards(apps, schema_editor):
    RepairType = apps.get_model("catalog", "RepairType")
    RepairOption = apps.get_model("catalog", "RepairOption")
    FeaturedRepair = apps.get_model("catalog", "FeaturedRepair")
    Category = apps.get_model("catalog", "Category")
    diag = RepairType.objects.filter(key="diagnosis").first()
    if diag is None:  # fresh database (the seed applies the rule) or the owner deleted the diagnosis
        return
    for cat in Category.objects.all():
        types = set(RepairOption.objects.filter(category=cat).values_list("console_type", flat=True))
        for ct in types:
            opts = list(RepairOption.objects.filter(category=cat, console_type=ct).select_related("repair").order_by("order", "id"))
            by_key = {o.repair.key: o for o in opts}
            if "diagnosis" not in by_key:
                by_key["diagnosis"] = RepairOption.objects.create(category=cat, console_type=ct, repair=diag, order=0)
            for i, key in enumerate(_order([o.repair.key for o in opts])):
                o = by_key[key]
                if o.order != i:
                    o.order = i
                    o.save(update_fields=["order"])
        featured = list(FeaturedRepair.objects.filter(category=cat).select_related("repair").order_by("order", "id"))
        if not featured:
            continue
        by_key = {f.repair.key: f for f in featured}
        if "diagnosis" not in by_key:
            by_key["diagnosis"] = FeaturedRepair.objects.create(category=cat, repair=diag, order=0)
        for i, key in enumerate(_order([f.repair.key for f in featured])):
            f = by_key[key]
            if f.order != i:
                f.order = i
                f.save(update_fields=["order"])


class Migration(migrations.Migration):
    dependencies = [("catalog", "0005_repair_key_auto")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
