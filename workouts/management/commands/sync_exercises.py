from django.core.management.base import BaseCommand

from workouts.services import sync_core_exercises


class Command(BaseCommand):
    help = "Sync repo-managed core exercises from workouts/data/core_exercises.json into the database."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            dest="json_path",
            default=None,
            help="Optional path to a custom exercises JSON file.",
        )

    def handle(self, *args, **options):
        result = sync_core_exercises(json_path=options.get("json_path"))
        self.stdout.write(
            self.style.SUCCESS(
                f"Core exercises synced: {result['created']} created, "
                f"{result['updated']} updated ({result['total']} total)."
            )
        )
