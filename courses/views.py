"""
Dashboard views for Course Manager application.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST, require_http_methods
from django.db import IntegrityError, models

from .models import Course, Person, Question, EmailTemplate, Response
from .forms import (
    CourseForm, PersonUploadForm, QuestionForm, EmailTemplateForm,
    PersonForm, SendEmailForm
)
from .utils.email_sender import send_attendance_request, send_info_reminder, send_hotel_reminder
from .utils.excel_export import export_people_to_excel, export_hotel_summary_to_excel


@login_required
def dashboard(request):
    """Main dashboard showing all courses."""
    courses = Course.objects.all()
    return render(request, 'dashboard/index.html', {'courses': courses})


@login_required
def course_create(request):
    """Create a new course."""
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save()
            create_default_email_templates(course)
            messages.success(request, f'Course "{course.name}" created successfully.')
            return redirect('course_detail', pk=course.pk)
    else:
        form = CourseForm()

    return render(request, 'dashboard/course_form.html', {
        'form': form,
        'title': 'Create Course'
    })


@login_required
def course_detail(request, pk):
    """View course details with participants and faculty."""
    course = get_object_or_404(Course, pk=pk)
    participants = course.get_participants()
    faculty = course.get_faculty()

    participant_stats = {
        'total': participants.count(),
        'pending': participants.filter(status='pending').count(),
        'confirmed': participants.filter(status='confirmed').count(),
        'declined': participants.filter(status='declined').count(),
    }

    faculty_stats = {
        'total': faculty.count(),
        'pending': faculty.filter(status='pending').count(),
        'confirmed': faculty.filter(status='confirmed').count(),
        'declined': faculty.filter(status='declined').count(),
    }

    return render(request, 'dashboard/course_detail.html', {
        'course': course,
        'participants': participants,
        'faculty': faculty,
        'participant_stats': participant_stats,
        'faculty_stats': faculty_stats,
    })


@login_required
def course_edit(request, pk):
    """Edit a course."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated successfully.')
            return redirect('course_detail', pk=course.pk)
    else:
        form = CourseForm(instance=course)

    return render(request, 'dashboard/course_form.html', {
        'form': form,
        'course': course,
        'title': 'Edit Course'
    })


@login_required
def course_delete(request, pk):
    """Delete a course."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        name = course.name
        course.delete()
        messages.success(request, f'Course "{name}" deleted successfully.')
        return redirect('dashboard')

    return render(request, 'dashboard/course_confirm_delete.html', {'course': course})


@login_required
def upload_people(request, pk):
    """Upload participants or faculty via CSV."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = PersonUploadForm(request.POST, request.FILES)
        if form.is_valid():
            rows = form.cleaned_data['file']
            person_type = form.cleaned_data['person_type']

            created_count = 0
            skipped_count = 0

            for row in rows:
                try:
                    Person.objects.create(
                        course=course,
                        email=row['email'].strip(),
                        first_name=row['first_name'].strip(),
                        last_name=row['last_name'].strip(),
                        person_type=person_type,
                    )
                    created_count += 1
                except IntegrityError:
                    skipped_count += 1

            messages.success(
                request,
                f'Uploaded {created_count} {person_type}(s). {skipped_count} skipped (duplicate emails).'
            )
            return redirect('course_detail', pk=course.pk)
    else:
        form = PersonUploadForm()

    return render(request, 'dashboard/upload_people.html', {
        'form': form,
        'course': course,
    })


@login_required
def person_add(request, pk):
    """Manually add a person to a course."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = PersonForm(request.POST)
        if form.is_valid():
            person = form.save(commit=False)
            person.course = course
            try:
                person.save()
                messages.success(request, f'{person.full_name} added successfully.')
                return redirect('course_detail', pk=course.pk)
            except IntegrityError:
                messages.error(request, 'A person with this email already exists in this course.')
    else:
        form = PersonForm()

    return render(request, 'dashboard/person_form.html', {
        'form': form,
        'course': course,
        'title': 'Add Person'
    })


@login_required
def person_edit(request, pk, person_pk):
    """Edit a person."""
    course = get_object_or_404(Course, pk=pk)
    person = get_object_or_404(Person, pk=person_pk, course=course)

    if request.method == 'POST':
        form = PersonForm(request.POST, instance=person)
        if form.is_valid():
            form.save()
            messages.success(request, f'{person.full_name} updated successfully.')
            return redirect('course_detail', pk=course.pk)
    else:
        form = PersonForm(instance=person)

    return render(request, 'dashboard/person_form.html', {
        'form': form,
        'course': course,
        'person': person,
        'title': 'Edit Person'
    })


@login_required
def person_delete(request, pk, person_pk):
    """Delete a person."""
    course = get_object_or_404(Course, pk=pk)
    person = get_object_or_404(Person, pk=person_pk, course=course)

    if request.method == 'POST':
        name = person.full_name
        person.delete()
        messages.success(request, f'{name} removed successfully.')
        return redirect('course_detail', pk=course.pk)

    return render(request, 'dashboard/person_confirm_delete.html', {
        'course': course,
        'person': person,
    })


@login_required
def questions_list(request, pk):
    """Manage questions for a course."""
    course = get_object_or_404(Course, pk=pk)
    questions = course.questions.all()

    return render(request, 'dashboard/questions.html', {
        'course': course,
        'questions': questions,
    })


@login_required
def question_add(request, pk):
    """Add a question to a course."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.course = course
            if not question.order:
                max_order = course.questions.aggregate(
                    max_order=models.Max('order')
                )['max_order'] or 0
                question.order = max_order + 1
            question.save()
            messages.success(request, 'Question added successfully.')
            return redirect('questions_list', pk=course.pk)
    else:
        form = QuestionForm()

    return render(request, 'dashboard/question_form.html', {
        'form': form,
        'course': course,
        'title': 'Add Question'
    })


@login_required
def question_edit(request, pk, question_pk):
    """Edit a question."""
    course = get_object_or_404(Course, pk=pk)
    question = get_object_or_404(Question, pk=question_pk, course=course)

    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            messages.success(request, 'Question updated successfully.')
            return redirect('questions_list', pk=course.pk)
    else:
        form = QuestionForm(instance=question)

    return render(request, 'dashboard/question_form.html', {
        'form': form,
        'course': course,
        'question': question,
        'title': 'Edit Question'
    })


@login_required
def question_delete(request, pk, question_pk):
    """Delete a question."""
    course = get_object_or_404(Course, pk=pk)
    question = get_object_or_404(Question, pk=question_pk, course=course)

    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted successfully.')
        return redirect('questions_list', pk=course.pk)

    return render(request, 'dashboard/question_confirm_delete.html', {
        'course': course,
        'question': question,
    })


@login_required
def email_templates_list(request, pk):
    """Manage email templates for a course."""
    course = get_object_or_404(Course, pk=pk)
    templates = course.email_templates.all()

    template_types = dict(EmailTemplate.TEMPLATE_TYPE_CHOICES)
    existing_types = set(templates.values_list('template_type', flat=True))
    missing_types = set(template_types.keys()) - existing_types

    return render(request, 'dashboard/email_templates.html', {
        'course': course,
        'templates': templates,
        'missing_types': [(t, template_types[t]) for t in missing_types],
    })


@login_required
def email_template_edit(request, pk, template_type):
    """Edit or create an email template."""
    course = get_object_or_404(Course, pk=pk)

    template, created = EmailTemplate.objects.get_or_create(
        course=course,
        template_type=template_type,
        defaults=get_default_template_content(template_type)
    )

    if request.method == 'POST':
        form = EmailTemplateForm(request.POST, instance=template)
        if form.is_valid():
            form.save()
            messages.success(request, 'Email template saved successfully.')
            return redirect('email_templates_list', pk=course.pk)
    else:
        form = EmailTemplateForm(instance=template)

    template_type_display = dict(EmailTemplate.TEMPLATE_TYPE_CHOICES).get(template_type, template_type)

    return render(request, 'dashboard/email_template_form.html', {
        'form': form,
        'course': course,
        'template': template,
        'template_type_display': template_type_display,
    })


@login_required
def form_preview(request, pk):
    """Preview the participant form."""
    course = get_object_or_404(Course, pk=pk)
    questions = course.questions.filter(is_active=True).order_by('order')

    return render(request, 'dashboard/form_preview.html', {
        'course': course,
        'questions': questions,
    })


@login_required
def hotel_summary(request, pk):
    """View hotel room summary."""
    course = get_object_or_404(Course, pk=pk)
    hotel_nights = sorted(course.hotel_nights)

    nights_data = []
    for night in hotel_nights:
        participant_count = course.get_participants().filter(
            status='confirmed',
            hotel_nights_requested__contains=[night]
        ).count()

        faculty_count = course.get_faculty().filter(
            status='confirmed',
            hotel_nights_requested__contains=[night]
        ).count()

        nights_data.append({
            'date': night,
            'participants': participant_count,
            'faculty': faculty_count,
            'total': participant_count + faculty_count,
        })

    from .utils.excel_export import get_hotel_sequences
    sequences = get_hotel_sequences(hotel_nights)
    confirmed_people = course.people.filter(status='confirmed')

    sequences_data = []
    for seq_name, seq_nights in sequences:
        participant_count = 0
        faculty_count = 0

        for person in confirmed_people:
            person_nights = set(person.hotel_nights_requested)
            seq_set = set(seq_nights)

            if person_nights == seq_set:
                if person.person_type == 'participant':
                    participant_count += 1
                else:
                    faculty_count += 1

        sequences_data.append({
            'name': seq_name,
            'participants': participant_count,
            'faculty': faculty_count,
            'total': participant_count + faculty_count,
        })

    return render(request, 'dashboard/hotel_summary.html', {
        'course': course,
        'nights_data': nights_data,
        'sequences_data': sequences_data,
    })


@login_required
def send_emails(request, pk):
    """Send attendance request emails."""
    course = get_object_or_404(Course, pk=pk)

    if request.method == 'POST':
        form = SendEmailForm(request.POST)
        if form.is_valid():
            recipients = form.cleaned_data['recipients']
            include_participants = form.cleaned_data['include_participants']
            include_faculty = form.cleaned_data['include_faculty']

            people = course.people.all()

            if recipients == 'pending':
                people = people.filter(status='pending')
            elif recipients == 'confirmed':
                people = people.filter(status='confirmed')

            if include_participants and not include_faculty:
                people = people.filter(person_type='participant')
            elif include_faculty and not include_participants:
                people = people.filter(person_type='faculty')
            elif not include_participants and not include_faculty:
                messages.error(request, 'Please select at least one group to send emails to.')
                return redirect('course_detail', pk=course.pk)

            sent_count = 0
            for person in people:
                if send_attendance_request(person, request):
                    sent_count += 1

            messages.success(request, f'Sent attendance emails to {sent_count} people.')
            return redirect('course_detail', pk=course.pk)
    else:
        form = SendEmailForm()

    return render(request, 'dashboard/send_emails.html', {
        'form': form,
        'course': course,
    })


@login_required
def export_participants(request, pk):
    """Export participants to Excel."""
    course = get_object_or_404(Course, pk=pk)
    output = export_people_to_excel(course, person_type='participant')

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{course.name}_participants.xlsx"'
    return response


@login_required
def export_faculty(request, pk):
    """Export faculty to Excel."""
    course = get_object_or_404(Course, pk=pk)
    output = export_people_to_excel(course, person_type='faculty')

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{course.name}_faculty.xlsx"'
    return response


@login_required
def export_all(request, pk):
    """Export all people to Excel."""
    course = get_object_or_404(Course, pk=pk)
    output = export_people_to_excel(course)

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{course.name}_all_people.xlsx"'
    return response


@login_required
def export_hotel_summary(request, pk):
    """Export hotel summary to Excel."""
    course = get_object_or_404(Course, pk=pk)
    output = export_hotel_summary_to_excel(course)

    response = HttpResponse(
        output.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{course.name}_hotel_summary.xlsx"'
    return response


def create_default_email_templates(course):
    """Create default email templates for a new course."""
    for template_type, _ in EmailTemplate.TEMPLATE_TYPE_CHOICES:
        defaults = get_default_template_content(template_type)
        EmailTemplate.objects.get_or_create(
            course=course,
            template_type=template_type,
            defaults=defaults
        )


def get_default_template_content(template_type):
    """Get default content for an email template type."""
    defaults = {
        'attendance': {
            'subject': 'Attendance Confirmation: {{ course_name }}',
            'body': '''<p>Dear {{ first_name }},</p>
<p>You are invited to attend <strong>{{ course_name }}</strong>.</p>
<p>Please confirm your attendance by clicking the link below:</p>
<p><a href="{{ form_link }}">Confirm Attendance</a></p>
<p>If you cannot attend, please use the same link to let us know.</p>
<p>Thank you!</p>'''
        },
        'info_reminder': {
            'subject': 'Reminder: Complete Your Information - {{ course_name }}',
            'body': '''<p>Dear {{ first_name }},</p>
<p>This is a friendly reminder to complete your information for <strong>{{ course_name }}</strong>.</p>
<p>Please click the link below to complete your form:</p>
<p><a href="{{ form_link }}">Complete Form</a></p>
<p>Thank you!</p>'''
        },
        'hotel_reminder': {
            'subject': 'Hotel Booking Reminder - {{ course_name }}',
            'body': '''<p>Dear {{ first_name }},</p>
<p>This is a reminder to indicate your hotel room needs for <strong>{{ course_name }}</strong>.</p>
<p>Available nights: {{ hotel_dates }}</p>
<p>Please click the link below to update your preferences:</p>
<p><a href="{{ form_link }}">Update Hotel Preferences</a></p>
<p>If you do not respond, we may not be able to book a room for you.</p>
<p>Thank you!</p>'''
        },
        'hotel_cutoff': {
            'subject': 'Hotel Booking Closed - {{ course_name }}',
            'body': '''<p>Dear {{ first_name }},</p>
<p>The deadline to request a hotel room for <strong>{{ course_name }}</strong> has passed.</p>
<p>Unfortunately, we will not be able to book a hotel room for you.</p>
<p>If you have any questions, please contact us.</p>
<p>Thank you!</p>'''
        },
        'file_notification': {
            'subject': '{{ last_name }}, {{ first_name }} - Files',
            'body': '''<p>Files uploaded by: {{ full_name }}</p>
<p>Email: {{ email }}</p>
<p>Course: {{ course_name }}</p>'''
        },
    }
    return defaults.get(template_type, {'subject': '', 'body': ''})
