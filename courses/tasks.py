"""
Background tasks for automated email reminders.
"""

from datetime import timedelta
from django.utils import timezone
from django.conf import settings

from courses.models import Course, Person
from courses.utils.email_sender import (
    send_info_reminder,
    send_hotel_reminder,
    send_hotel_cutoff,
)


class MockRequest:
    """Mock request object for building absolute URIs in background tasks."""

    def __init__(self):
        self.scheme = 'https'
        self.host = settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else 'localhost'

    def build_absolute_uri(self, path):
        return f"{self.scheme}://{self.host}{path}"


def process_weekly_reminders():
    """
    Process all weekly reminders for active courses.
    Should be run weekly via Django-Q scheduler or cron.
    """
    request = MockRequest()
    results = {
        'info_reminders_sent': 0,
        'hotel_reminders_sent': 0,
        'hotel_cutoffs_sent': 0,
        'errors': [],
    }

    active_courses = Course.objects.filter(is_active=True)

    for course in active_courses:
        confirmed_people = course.people.filter(status='confirmed')

        for person in confirmed_people:
            try:
                if should_send_info_reminder(person, course):
                    if send_info_reminder(person, request):
                        results['info_reminders_sent'] += 1

                if should_send_hotel_reminder(person, course):
                    if send_hotel_reminder(person, request):
                        results['hotel_reminders_sent'] += 1

                if should_send_hotel_cutoff(person, course):
                    if send_hotel_cutoff(person):
                        results['hotel_cutoffs_sent'] += 1

            except Exception as e:
                results['errors'].append(f"Error processing {person.email}: {str(e)}")

    return results


def should_send_info_reminder(person, course):
    """Check if an info reminder should be sent to this person."""
    if person.info_reminders_sent >= course.info_reminder_max:
        return False

    if not person.has_incomplete_info():
        return False

    if person.last_reminder_date:
        days_since_last = (timezone.now() - person.last_reminder_date).days
        if days_since_last < 7:
            return False

    return True


def should_send_hotel_reminder(person, course):
    """Check if a hotel reminder should be sent to this person."""
    if not course.hotel_nights:
        return False

    if person.hotel_status in ['confirmed', 'not_needed', 'cutoff']:
        return False

    if person.hotel_reminders_sent >= course.hotel_reminder_weeks:
        return False

    if person.last_reminder_date:
        days_since_last = (timezone.now() - person.last_reminder_date).days
        if days_since_last < 7:
            return False

    return True


def should_send_hotel_cutoff(person, course):
    """Check if a hotel cutoff notice should be sent."""
    if not course.hotel_nights:
        return False

    if person.hotel_status in ['confirmed', 'not_needed', 'cutoff']:
        return False

    if person.hotel_reminders_sent >= course.hotel_reminder_weeks:
        return True

    return False


def schedule_weekly_reminders():
    """
    Schedule the weekly reminder task using Django-Q.
    Run this once to set up the recurring task.
    """
    from django_q.tasks import schedule
    from django_q.models import Schedule

    Schedule.objects.filter(name='weekly_reminders').delete()

    schedule(
        'courses.tasks.process_weekly_reminders',
        name='weekly_reminders',
        schedule_type=Schedule.WEEKLY,
        repeats=-1,
    )

    return "Weekly reminders scheduled successfully"
