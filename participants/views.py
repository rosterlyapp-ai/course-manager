"""
Participant-facing views for Course Manager.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.conf import settings
from django import forms

from courses.models import Person, Question, Response
from courses.utils.email_sender import send_file_upload_notification


class DynamicParticipantForm(forms.Form):
    """Dynamically generated form based on course questions."""

    def __init__(self, *args, person=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.person = person

        if person:
            course = person.course
            questions = course.questions.filter(is_active=True).order_by('order')
            existing_responses = {r.question_id: r.answer for r in person.responses.all()}

            for question in questions:
                field_name = f'question_{question.id}'
                initial_value = existing_responses.get(question.id, '')

                if question.question_type == 'text':
                    self.fields[field_name] = forms.CharField(
                        label=question.text,
                        required=question.required,
                        initial=initial_value,
                        widget=forms.TextInput(attrs={'class': 'form-control'})
                    )

                elif question.question_type == 'textarea':
                    self.fields[field_name] = forms.CharField(
                        label=question.text,
                        required=question.required,
                        initial=initial_value,
                        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
                    )

                elif question.question_type == 'select':
                    choices = [('', '-- Select --')] + [(opt, opt) for opt in question.options]
                    self.fields[field_name] = forms.ChoiceField(
                        label=question.text,
                        required=question.required,
                        choices=choices,
                        initial=initial_value,
                        widget=forms.Select(attrs={'class': 'form-select'})
                    )

                elif question.question_type == 'radio':
                    choices = [(opt, opt) for opt in question.options]
                    self.fields[field_name] = forms.ChoiceField(
                        label=question.text,
                        required=question.required,
                        choices=choices,
                        initial=initial_value,
                        widget=forms.RadioSelect()
                    )

                elif question.question_type == 'checkbox':
                    choices = [(opt, opt) for opt in question.options]
                    initial_list = initial_value.split(',') if initial_value else []
                    self.fields[field_name] = forms.MultipleChoiceField(
                        label=question.text,
                        required=question.required,
                        choices=choices,
                        initial=initial_list,
                        widget=forms.CheckboxSelectMultiple()
                    )

    def save(self):
        """Save responses to database."""
        if not self.person:
            return

        for field_name, value in self.cleaned_data.items():
            if field_name.startswith('question_'):
                question_id = int(field_name.replace('question_', ''))
                try:
                    question = Question.objects.get(id=question_id)
                except Question.DoesNotExist:
                    continue

                if isinstance(value, list):
                    value = ','.join(value)

                Response.objects.update_or_create(
                    person=self.person,
                    question=question,
                    defaults={'answer': value}
                )


class HotelForm(forms.Form):
    """Form for hotel night selection."""

    hotel_needed = forms.ChoiceField(
        label='Do you need a hotel room?',
        choices=[('yes', 'Yes'), ('no', 'No')],
        widget=forms.RadioSelect(),
        required=True
    )

    def __init__(self, *args, person=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.person = person

        if person and person.course.hotel_nights:
            hotel_nights = sorted(person.course.hotel_nights)
            choices = [(night, night) for night in hotel_nights]

            self.fields['hotel_nights'] = forms.MultipleChoiceField(
                label='Which nights do you need?',
                choices=choices,
                required=False,
                initial=person.hotel_nights_requested,
                widget=forms.CheckboxSelectMultiple()
            )

            if person.hotel_nights_requested:
                self.fields['hotel_needed'].initial = 'yes'
            elif person.hotel_status == 'not_needed':
                self.fields['hotel_needed'].initial = 'no'

    def clean(self):
        cleaned_data = super().clean()
        hotel_needed = cleaned_data.get('hotel_needed')
        hotel_nights = cleaned_data.get('hotel_nights', [])

        if hotel_needed == 'yes' and not hotel_nights:
            raise forms.ValidationError('Please select at least one night if you need a hotel room.')

        return cleaned_data

    def save(self):
        """Save hotel preferences."""
        if not self.person:
            return

        hotel_needed = self.cleaned_data.get('hotel_needed')
        hotel_nights = self.cleaned_data.get('hotel_nights', [])

        if hotel_needed == 'yes':
            self.person.hotel_nights_requested = list(hotel_nights)
            self.person.hotel_status = 'confirmed'
        else:
            self.person.hotel_nights_requested = []
            self.person.hotel_status = 'not_needed'

        self.person.save()


class FileUploadForm(forms.Form):
    """Form for file uploads."""

    files = forms.FileField(
        widget=forms.ClearableFileInput(attrs={'multiple': True, 'class': 'form-control'}),
        required=True,
        help_text='Allowed types: PDF, DOC, DOCX, TXT, JPG, PNG. Max 10MB per file.'
    )

    def clean_files(self):
        files = self.files.getlist('files')
        allowed_extensions = settings.ALLOWED_FILE_TYPES
        max_size = settings.MAX_UPLOAD_SIZE

        for f in files:
            ext = f.name.split('.')[-1].lower()
            if ext not in allowed_extensions:
                raise forms.ValidationError(
                    f'File type .{ext} not allowed. Allowed types: {", ".join(allowed_extensions)}'
                )
            if f.size > max_size:
                raise forms.ValidationError(
                    f'File {f.name} exceeds maximum size of {max_size // (1024*1024)}MB'
                )

        return files


def respond(request, token):
    """Handle attendance confirmation (Yes/No)."""
    person = get_object_or_404(Person, token=token)

    if person.status == 'declined':
        return render(request, 'participant/already_declined.html', {'person': person})

    if request.method == 'POST':
        response = request.POST.get('response')

        if response == 'yes':
            person.status = 'confirmed'
            person.save()
            return redirect('participant_form', token=token)

        elif response == 'no':
            person.status = 'declined'
            person.save()
            return render(request, 'participant/decline.html', {'person': person})

    return render(request, 'participant/respond.html', {
        'person': person,
        'course': person.course,
    })


def participant_form(request, token):
    """Main participant form for information collection and hotel booking."""
    person = get_object_or_404(Person, token=token)

    if person.status == 'declined':
        return render(request, 'participant/already_declined.html', {'person': person})

    if person.status == 'pending':
        person.status = 'confirmed'
        person.save()

    info_form = DynamicParticipantForm(
        request.POST or None,
        person=person,
        prefix='info'
    )

    hotel_form = HotelForm(
        request.POST or None,
        person=person,
        prefix='hotel'
    ) if person.course.hotel_nights else None

    file_form = FileUploadForm(prefix='file')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save_info':
            if info_form.is_valid():
                info_form.save()
                messages.success(request, 'Your information has been saved.')
                return redirect('participant_form', token=token)

        elif action == 'save_hotel':
            if hotel_form and hotel_form.is_valid():
                hotel_form.save()
                messages.success(request, 'Your hotel preferences have been saved.')
                return redirect('participant_form', token=token)

        elif action == 'upload_files':
            file_form = FileUploadForm(request.POST, request.FILES, prefix='file')
            if file_form.is_valid():
                files = request.FILES.getlist('file-files')
                if files:
                    if send_file_upload_notification(person, files):
                        messages.success(request, f'{len(files)} file(s) uploaded successfully.')
                    else:
                        messages.error(request, 'Error sending files. Please try again.')
                return redirect('participant_form', token=token)

    questions = person.course.questions.filter(is_active=True).order_by('order')
    has_required_incomplete = person.has_incomplete_info()

    return render(request, 'participant/form.html', {
        'person': person,
        'course': person.course,
        'info_form': info_form,
        'hotel_form': hotel_form,
        'file_form': file_form,
        'questions': questions,
        'has_required_incomplete': has_required_incomplete,
    })


def confirmation(request, token):
    """Show confirmation page."""
    person = get_object_or_404(Person, token=token)
    return render(request, 'participant/confirmation.html', {'person': person})
