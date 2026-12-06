from django.core.management.base import BaseCommand

from content.seed import seed_texts


class Command(BaseCommand):
    help = "Add page texts that are new in this version. Texts edited in the admin are never overwritten."

    def handle(self, *args, **options):
        self.stdout.write(f"texts added: {seed_texts()}")
