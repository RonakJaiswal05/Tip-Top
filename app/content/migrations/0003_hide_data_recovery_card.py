"""Hide the "Datenrettung" workshop card (owner, call of 9 Dec 2026).

The card is found by its photo (media key lab-data, the owner at his desk), not by its position or title, so the other
workshop cards and any card added in the admin stay as they are. It is switched off, not deleted: the owner can show it
again under Laden und Website > Werkstatt-Karten. The seed no longer creates it (content.seed.LAB_REMOVED).
"""
from django.db import migrations


def hide(apps, schema_editor):
    WorkshopCard = apps.get_model("content", "WorkshopCard")
    WorkshopCard.objects.filter(image__key="lab-data", active=True).update(active=False)


class Migration(migrations.Migration):
    dependencies = [("content", "0002_accessory")]

    operations = [migrations.RunPython(hide, migrations.RunPython.noop)]
