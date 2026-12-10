"""Attach a new film from app/seed/film (or prototype/img) without touching anything else.

`seed_site --refresh-media` does the same for films but also refreshes every photo, which on the live site could
replace a photo the owner uploaded in the admin. This command only swaps the two films (under a new file name, so
browsers fetch the new one) and, with --frame, the first frame `hero-film`.
"""
from django.core.files import File
from django.core.management import BaseCommand, call_command

from content import seed as content_seed
from core.models import SiteSettings


def _same(f, path) -> bool:
    try:
        return f.size == path.stat().st_size and f.open("rb").read() == path.read_bytes()
    except (OSError, ValueError):
        return False
    finally:
        f.close()


class Command(BaseCommand):
    help = "Replace the hero film and the phone film with the files in app/seed/film (new file names)."

    def add_arguments(self, parser):
        parser.add_argument("--frame", action="store_true", help="Also replace the first frame (media key hero-film).")

    def handle(self, *args, **opts):
        S = SiteSettings.load()
        for field, name in (("hero_video", "hero-loop.mp4"), ("hero_video_mobile", "tiptop-film-m.mp4")):
            film, f = content_seed.film_source(name), getattr(S, field)
            if not film.is_file():
                self.stdout.write(f"{field}: no source file {film}")
                continue
            if f and _same(f, film):
                self.stdout.write(f"{field}: unchanged ({f.name})")
                continue
            old = f.name if f else ""
            with film.open("rb") as fh:
                f.save(name, File(fh), save=True)
            if old and old != f.name:
                f.storage.delete(old)
            self.stdout.write(self.style.SUCCESS(f"{field} attached: {f.name}"))
        if opts["frame"]:
            call_command("refresh_media", "hero-film", stdout=self.stdout)
