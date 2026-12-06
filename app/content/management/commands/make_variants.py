"""Create the image sizes that are missing (content.models.SIZES), for example after a new size was added.

Safe to run on every deploy: images that already have every size are skipped. --all rebuilds every image.
"""
from django.core.management.base import BaseCommand

from content.models import SIZES, MediaAsset


class Command(BaseCommand):
    help = "Bildgrößen erzeugen, die noch fehlen (z. B. nach einer neuen Größe)."

    def add_arguments(self, parser):
        parser.add_argument("--all", action="store_true", help="alle Bilder neu erzeugen")

    def handle(self, *args, **opts):
        done = 0
        for a in MediaAsset.objects.exclude(image="").iterator():
            if not opts["all"] and all(k in (a.variants or {}) for k in SIZES):
                continue
            try:
                a.make_variants()
            except (OSError, ValueError) as e:
                self.stderr.write(f"{a.key}: {e}")
                continue
            MediaAsset.objects.filter(pk=a.pk).update(variants=a.variants)
            done += 1
        if done:
            from core.cache import bump

            bump()
        self.stdout.write(self.style.SUCCESS(f"images updated: {done}"))
