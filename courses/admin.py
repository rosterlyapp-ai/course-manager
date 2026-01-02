"""
Django admin configuration for Course Manager.
"""

from django.contrib import admin
from .models import Course, Person, Question, Response, EmailTemplate


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['name', 'start_date', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'description']


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ['last_name', 'first_name', 'email', 'person_type', 'status', 'course']
    list_filter = ['person_type', 'status', 'course']
    search_fields = ['first_name', 'last_name', 'email']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'course', 'question_type', 'required', 'order', 'is_active']
    list_filter = ['course', 'question_type', 'required', 'is_active']
    search_fields = ['text']


@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ['person', 'question', 'updated_at']
    list_filter = ['question__course']
    search_fields = ['person__first_name', 'person__last_name', 'answer']


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ['template_type', 'course', 'subject', 'updated_at']
    list_filter = ['template_type', 'course']
    search_fields = ['subject', 'body']
