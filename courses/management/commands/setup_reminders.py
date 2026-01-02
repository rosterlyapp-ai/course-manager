"""
Management command to set up weekly reminder schedule.
"""

from django.core.management.base import BaseCommand
from courses.tasks import schedule_weekly_reminders


class Command(BaseCommand):
    help = 'Set up the weekly reminder schedule using Django-Q'

    def handle(self, *args, **options):
        result = schedule_weekly_reminders()
        self.stdout.write(self.style.SUCCESS(result))
