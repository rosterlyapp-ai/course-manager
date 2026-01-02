"""
Management command to manually trigger reminder processing.
"""

from django.core.management.base import BaseCommand
from courses.tasks import process_weekly_reminders


class Command(BaseCommand):
    help = 'Manually process and send reminders'

    def handle(self, *args, **options):
        self.stdout.write('Processing reminders...')
        results = process_weekly_reminders()

        self.stdout.write(self.style.SUCCESS(
            f"Info reminders sent: {results['info_reminders_sent']}"
        ))
        self.stdout.write(self.style.SUCCESS(
            f"Hotel reminders sent: {results['hotel_reminders_sent']}"
        ))
        self.stdout.write(self.style.SUCCESS(
            f"Hotel cutoffs sent: {results['hotel_cutoffs_sent']}"
        ))

        if results['errors']:
            self.stdout.write(self.style.WARNING('Errors:'))
            for error in results['errors']:
                self.stdout.write(self.style.WARNING(f"  - {error}"))
