from django.core.management.base import BaseCommand

from core.cache import bump


class Command(BaseCommand):
    help = "Rebuild cached catalogue data and page fragments on the next request (run after migrations that change data)."

    def handle(self, *args, **options):
        bump()
        self.stdout.write("site cache version bumped")
