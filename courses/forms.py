"""
Forms for Course Manager application.
"""

import csv
import io
from django import forms
from django.core.validators import FileExtensionValidator
from .models import Course, Person, Question, EmailTemplate


class CourseForm(forms.ModelForm):
    """Form for creating/editing courses."""

    hotel_nights_input = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Enter dates, one per line (YYYY-MM-DD format)\nExample:\n2025-06-15\n2025-06-16\n2025-06-17'
        }),
        help_text="Enter hotel night dates, one per line in YYYY-MM-DD format"
    )

    class Meta:
        model = Course
        fields = ['name', 'description', 'start_date', 'hotel_reminder_weeks', 'info_reminder_max', 'is_active']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['hotel_nights_input'].initial = '\n'.join(self.instance.hotel_nights)

    def clean_hotel_nights_input(self):
        data = self.cleaned_data.get('hotel_nights_input', '')
        if not data.strip():
            return []

        dates = []
        for line in data.strip().split('\n'):
            line = line.strip()
            if line:
                try:
                    from datetime import datetime
                    datetime.strptime(line, '%Y-%m-%d')
                    dates.append(line)
                except ValueError:
                    raise forms.ValidationError(f"Invalid date format: {line}. Use YYYY-MM-DD format.")
        return dates

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.hotel_nights = self.cleaned_data.get('hotel_nights_input', [])
        if commit:
            instance.save()
        return instance


class PersonUploadForm(forms.Form):
    """Form for uploading participants/faculty via CSV."""

    PERSON_TYPE_CHOICES = [
        ('participant', 'Participants'),
        ('faculty', 'Faculty'),
    ]

    file = forms.FileField(
        validators=[FileExtensionValidator(allowed_extensions=['csv'])],
        help_text="Upload a CSV file with columns: email, first_name, last_name"
    )
    person_type = forms.ChoiceField(choices=PERSON_TYPE_CHOICES)

    def clean_file(self):
        uploaded_file = self.cleaned_data['file']
        try:
            content = uploaded_file.read().decode('utf-8')
            uploaded_file.seek(0)
            reader = csv.DictReader(io.StringIO(content))

            required_columns = {'email', 'first_name', 'last_name'}
            if not required_columns.issubset(set(reader.fieldnames or [])):
                missing = required_columns - set(reader.fieldnames or [])
                raise forms.ValidationError(f"Missing required columns: {', '.join(missing)}")

            rows = list(reader)
            if not rows:
                raise forms.ValidationError("CSV file is empty")

            return rows
        except csv.Error as e:
            raise forms.ValidationError(f"Invalid CSV file: {e}")
        except UnicodeDecodeError:
            raise forms.ValidationError("File must be UTF-8 encoded")


class QuestionForm(forms.ModelForm):
    """Form for creating/editing questions."""

    options_input = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Enter options, one per line (for dropdown, checkbox, or radio types)'
        }),
        help_text="Enter options, one per line (only for dropdown, checkbox, or radio types)"
    )

    class Meta:
        model = Question
        fields = ['text', 'question_type', 'required', 'order', 'is_active']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['options_input'].initial = '\n'.join(self.instance.options)

    def clean_options_input(self):
        data = self.cleaned_data.get('options_input', '')
        if not data.strip():
            return []
        return [line.strip() for line in data.strip().split('\n') if line.strip()]

    def clean(self):
        cleaned_data = super().clean()
        question_type = cleaned_data.get('question_type')
        options = cleaned_data.get('options_input', [])

        if question_type in ['select', 'checkbox', 'radio'] and not options:
            raise forms.ValidationError(
                f"Options are required for {question_type} type questions"
            )
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.options = self.cleaned_data.get('options_input', [])
        if commit:
            instance.save()
        return instance


class EmailTemplateForm(forms.ModelForm):
    """Form for editing email templates."""

    class Meta:
        model = EmailTemplate
        fields = ['subject', 'body']
        widgets = {
            'body': forms.Textarea(attrs={'rows': 15}),
        }


class PersonForm(forms.ModelForm):
    """Form for manually adding/editing a person."""

    class Meta:
        model = Person
        fields = ['email', 'first_name', 'last_name', 'person_type', 'status']


class SendEmailForm(forms.Form):
    """Form for selecting recipients when sending emails."""

    RECIPIENT_CHOICES = [
        ('all', 'All (Pending + Confirmed)'),
        ('pending', 'Pending Only'),
        ('confirmed', 'Confirmed Only'),
    ]

    recipients = forms.ChoiceField(
        choices=RECIPIENT_CHOICES,
        initial='pending',
        widget=forms.RadioSelect
    )
    include_participants = forms.BooleanField(initial=True, required=False)
    include_faculty = forms.BooleanField(initial=True, required=False)
