"""
Database models for Course Manager application.
"""

import uuid
from django.db import models
from django.utils import timezone


class Course(models.Model):
    """Represents a course with its settings."""

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    hotel_nights = models.JSONField(
        default=list,
        help_text="List of date strings (YYYY-MM-DD) for available hotel nights"
    )
    hotel_reminder_weeks = models.PositiveIntegerField(
        default=4,
        help_text="Number of weekly reminders before hotel cutoff"
    )
    info_reminder_max = models.PositiveIntegerField(
        default=4,
        help_text="Maximum number of info reminders to send"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_participants(self):
        return self.people.filter(person_type='participant')

    def get_faculty(self):
        return self.people.filter(person_type='faculty')

    def get_confirmed_participants(self):
        return self.get_participants().filter(status='confirmed')

    def get_confirmed_faculty(self):
        return self.get_faculty().filter(status='confirmed')


class Person(models.Model):
    """Represents a participant or faculty member."""

    PERSON_TYPE_CHOICES = [
        ('participant', 'Participant'),
        ('faculty', 'Faculty'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('declined', 'Declined'),
    ]

    HOTEL_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('not_needed', 'Not Needed'),
        ('cutoff', 'Cutoff - No Room'),
    ]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='people'
    )
    email = models.EmailField()
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    person_type = models.CharField(
        max_length=20,
        choices=PERSON_TYPE_CHOICES,
        default='participant'
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    hotel_nights_requested = models.JSONField(
        default=list,
        help_text="List of date strings for requested hotel nights"
    )
    hotel_status = models.CharField(
        max_length=20,
        choices=HOTEL_STATUS_CHOICES,
        default='pending'
    )
    info_reminders_sent = models.PositiveIntegerField(default=0)
    hotel_reminders_sent = models.PositiveIntegerField(default=0)
    last_reminder_date = models.DateTimeField(null=True, blank=True)
    attendance_email_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['last_name', 'first_name']
        unique_together = ['course', 'email']
        verbose_name_plural = 'People'

    def __str__(self):
        return f"{self.last_name}, {self.first_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def has_incomplete_info(self):
        """Check if person has unanswered required questions."""
        required_questions = self.course.questions.filter(is_active=True, required=True)
        answered_question_ids = self.responses.values_list('question_id', flat=True)
        return required_questions.exclude(id__in=answered_question_ids).exists()

    def get_responses_dict(self):
        """Return responses as a dictionary {question_id: answer}."""
        return {r.question_id: r.answer for r in self.responses.all()}


class Question(models.Model):
    """Represents a question for information collection."""

    QUESTION_TYPE_CHOICES = [
        ('text', 'Short Text'),
        ('textarea', 'Long Text'),
        ('select', 'Dropdown'),
        ('checkbox', 'Checkboxes'),
        ('radio', 'Radio Buttons'),
    ]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='questions'
    )
    text = models.CharField(max_length=500)
    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPE_CHOICES,
        default='text'
    )
    options = models.JSONField(
        default=list,
        blank=True,
        help_text="List of options for select/checkbox/radio types"
    )
    required = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return self.text[:50]


class Response(models.Model):
    """Stores answers to questions."""

    person = models.ForeignKey(
        Person,
        on_delete=models.CASCADE,
        related_name='responses'
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='responses'
    )
    answer = models.TextField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['person', 'question']

    def __str__(self):
        return f"{self.person} - {self.question.text[:30]}"


class EmailTemplate(models.Model):
    """Stores editable email templates."""

    TEMPLATE_TYPE_CHOICES = [
        ('attendance', 'Attendance Request'),
        ('info_reminder', 'Information Reminder'),
        ('hotel_reminder', 'Hotel Reminder'),
        ('hotel_cutoff', 'Hotel Cutoff Notice'),
        ('file_notification', 'File Upload Notification'),
    ]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='email_templates',
        null=True,
        blank=True,
        help_text="Leave blank for default templates"
    )
    template_type = models.CharField(
        max_length=30,
        choices=TEMPLATE_TYPE_CHOICES
    )
    subject = models.CharField(max_length=255)
    body = models.TextField(
        help_text="HTML content. Available variables: {{first_name}}, {{last_name}}, "
                  "{{course_name}}, {{form_link}}, {{hotel_dates}}"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['course', 'template_type']

    def __str__(self):
        course_name = self.course.name if self.course else "Default"
        return f"{course_name} - {self.get_template_type_display()}"
