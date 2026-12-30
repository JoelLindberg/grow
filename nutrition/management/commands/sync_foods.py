from django.core.management.base import BaseCommand

from nutrition.services import sync_core_foods


class Command(BaseCommand):
    help = "Sync repo-managed core foods from nutrition/data/core_foods.json into the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            dest="json_path",
            default=None,
            help="Optional path to a custom foods JSON file.",
        )

    def handle(self, *args, **options):
        result = sync_core_foods(json_path=options.get("json_path"))
        self.stdout.write(
            self.style.SUCCESS(
                f"Core foods synced: {result['created']} created, "
                f"{result['updated']} updated ({result['total']} total)."
            )
        )
