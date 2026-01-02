"""
Email sending utilities for Course Manager.
"""

import os
import re
from email.mime.base import MIMEBase
from email import encoders
from django.core.mail import EmailMessage
from django.template import Template, Context
from django.conf import settings

from courses.models import EmailTemplate


def get_email_template(course, template_type):
    """Get email template for a course, falling back to default."""
    try:
        template = EmailTemplate.objects.get(course=course, template_type=template_type)
    except EmailTemplate.DoesNotExist:
        try:
            template = EmailTemplate.objects.get(course=None, template_type=template_type)
        except EmailTemplate.DoesNotExist:
            template = None
    return template


def render_email_template(template, context_dict):
    """Render email template with context variables."""
    if not template:
        return None, None

    subject_template = Template(template.subject)
    body_template = Template(template.body)

    context = Context(context_dict)

    return (
        subject_template.render(context),
        body_template.render(context)
    )


def get_template_context(person, form_link=None):
    """Build context dictionary for email template rendering."""
    course = person.course

    hotel_dates = ''
    if course.hotel_nights:
        hotel_dates = ', '.join(course.hotel_nights)

    return {
        'first_name': person.first_name,
        'last_name': person.last_name,
        'full_name': person.full_name,
        'email': person.email,
        'course_name': course.name,
        'course_description': course.description,
        'form_link': form_link or '',
        'hotel_dates': hotel_dates,
        'start_date': course.start_date.strftime('%B %d, %Y') if course.start_date else '',
    }


def send_email(to_email, subject, body, attachments=None):
    """Send an email via Gmail SMTP."""
    email = EmailMessage(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email] if isinstance(to_email, str) else to_email,
    )
    email.content_subtype = 'html'

    if attachments:
        for filename, content, content_type in attachments:
            email.attach(filename, content, content_type)

    try:
        email.send(fail_silently=False)
        return True
    except Exception as e:
        print(f"Error sending email to {to_email}: {e}")
        return False


def send_attendance_request(person, request):
    """Send attendance confirmation email to a person."""
    from django.urls import reverse

    form_url = request.build_absolute_uri(
        reverse('respond', kwargs={'token': str(person.token)})
    )

    template = get_email_template(person.course, 'attendance')
    context = get_template_context(person, form_link=form_url)

    if template:
        subject, body = render_email_template(template, context)
    else:
        subject = f"Attendance Confirmation: {person.course.name}"
        body = f"""
        <html>
        <body>
        <p>Dear {person.first_name},</p>
        <p>You are invited to attend <strong>{person.course.name}</strong>.</p>
        <p>Please confirm your attendance by clicking the link below:</p>
        <p><a href="{form_url}">Confirm Attendance</a></p>
        <p>Thank you!</p>
        </body>
        </html>
        """

    success = send_email(person.email, subject, body)
    if success:
        person.attendance_email_sent = True
        person.save(update_fields=['attendance_email_sent'])
    return success


def send_info_reminder(person, request):
    """Send reminder for incomplete information."""
    from django.urls import reverse

    form_url = request.build_absolute_uri(
        reverse('participant_form', kwargs={'token': str(person.token)})
    )

    template = get_email_template(person.course, 'info_reminder')
    context = get_template_context(person, form_link=form_url)

    if template:
        subject, body = render_email_template(template, context)
    else:
        subject = f"Reminder: Complete Your Information - {person.course.name}"
        body = f"""
        <html>
        <body>
        <p>Dear {person.first_name},</p>
        <p>This is a reminder to complete your information for <strong>{person.course.name}</strong>.</p>
        <p>Please click the link below to complete your form:</p>
        <p><a href="{form_url}">Complete Form</a></p>
        <p>Thank you!</p>
        </body>
        </html>
        """

    success = send_email(person.email, subject, body)
    if success:
        from django.utils import timezone
        person.info_reminders_sent += 1
        person.last_reminder_date = timezone.now()
        person.save(update_fields=['info_reminders_sent', 'last_reminder_date'])
    return success


def send_hotel_reminder(person, request):
    """Send reminder for hotel booking."""
    from django.urls import reverse

    form_url = request.build_absolute_uri(
        reverse('participant_form', kwargs={'token': str(person.token)})
    )

    template = get_email_template(person.course, 'hotel_reminder')
    context = get_template_context(person, form_link=form_url)

    if template:
        subject, body = render_email_template(template, context)
    else:
        subject = f"Hotel Booking Reminder - {person.course.name}"
        body = f"""
        <html>
        <body>
        <p>Dear {person.first_name},</p>
        <p>This is a reminder to indicate your hotel room needs for <strong>{person.course.name}</strong>.</p>
        <p>Available nights: {context['hotel_dates']}</p>
        <p>Please click the link below to update your preferences:</p>
        <p><a href="{form_url}">Update Hotel Preferences</a></p>
        <p>Thank you!</p>
        </body>
        </html>
        """

    success = send_email(person.email, subject, body)
    if success:
        from django.utils import timezone
        person.hotel_reminders_sent += 1
        person.last_reminder_date = timezone.now()
        person.save(update_fields=['hotel_reminders_sent', 'last_reminder_date'])
    return success


def send_hotel_cutoff(person):
    """Send hotel cutoff notification."""
    template = get_email_template(person.course, 'hotel_cutoff')
    context = get_template_context(person)

    if template:
        subject, body = render_email_template(template, context)
    else:
        subject = f"Hotel Booking Closed - {person.course.name}"
        body = f"""
        <html>
        <body>
        <p>Dear {person.first_name},</p>
        <p>The deadline to request a hotel room for <strong>{person.course.name}</strong> has passed.</p>
        <p>Unfortunately, we will not be able to book a hotel room for you.</p>
        <p>If you have any questions, please contact us.</p>
        <p>Thank you!</p>
        </body>
        </html>
        """

    success = send_email(person.email, subject, body)
    if success:
        person.hotel_status = 'cutoff'
        person.save(update_fields=['hotel_status'])
    return success


def send_file_upload_notification(person, files):
    """Send email with uploaded files as attachments."""
    admin_email = settings.ADMIN_EMAIL
    if not admin_email:
        return False

    subject = f"{person.last_name}, {person.first_name} - Files"

    body = f"""
    <html>
    <body>
    <p>Files uploaded by: {person.full_name}</p>
    <p>Email: {person.email}</p>
    <p>Course: {person.course.name}</p>
    <p>Type: {person.get_person_type_display()}</p>
    <p>Number of files: {len(files)}</p>
    </body>
    </html>
    """

    attachments = []
    for f in files:
        content = f.read()
        attachments.append((f.name, content, f.content_type))

    return send_email(admin_email, subject, body, attachments=attachments)
