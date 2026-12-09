from django.core.management.base import BaseCommand, CommandError

from content import seed as content_seed


class Command(BaseCommand):
    help = (
        "Replace the named photos in the media library with their seed files (app/seed/img first, then the chat's "
        "prototype/img), e.g. after a new photo was made: manage.py refresh_media rep-battery rep-back. Other photos, "
        "including ones changed in the admin, stay as they are."
    )

    def add_arguments(self, parser):
        parser.add_argument("keys", nargs="+", help="media keys, e.g. rep-battery")

    def handle(self, *args, **opts):
        n = content_seed.seed_media(log=self.stdout.write, refresh=True, keys=set(opts["keys"]))
        if not n:
            raise CommandError("nothing replaced: no seed file for these keys, or it is the same as the current photo")
        self.stdout.write(self.style.SUCCESS(f"photos replaced: {n}"))
