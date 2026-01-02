"""
URL patterns for dashboard views.
"""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    # Course management
    path('course/create/', views.course_create, name='course_create'),
    path('course/<int:pk>/', views.course_detail, name='course_detail'),
    path('course/<int:pk>/edit/', views.course_edit, name='course_edit'),
    path('course/<int:pk>/delete/', views.course_delete, name='course_delete'),

    # People management
    path('course/<int:pk>/upload/', views.upload_people, name='upload_people'),
    path('course/<int:pk>/person/add/', views.person_add, name='person_add'),
    path('course/<int:pk>/person/<int:person_pk>/edit/', views.person_edit, name='person_edit'),
    path('course/<int:pk>/person/<int:person_pk>/delete/', views.person_delete, name='person_delete'),

    # Questions management
    path('course/<int:pk>/questions/', views.questions_list, name='questions_list'),
    path('course/<int:pk>/questions/add/', views.question_add, name='question_add'),
    path('course/<int:pk>/questions/<int:question_pk>/edit/', views.question_edit, name='question_edit'),
    path('course/<int:pk>/questions/<int:question_pk>/delete/', views.question_delete, name='question_delete'),

    # Email templates
    path('course/<int:pk>/email-templates/', views.email_templates_list, name='email_templates_list'),
    path('course/<int:pk>/email-templates/<str:template_type>/', views.email_template_edit, name='email_template_edit'),

    # Form preview
    path('course/<int:pk>/form-preview/', views.form_preview, name='form_preview'),

    # Hotel summary
    path('course/<int:pk>/hotel-summary/', views.hotel_summary, name='hotel_summary'),

    # Send emails
    path('course/<int:pk>/send-emails/', views.send_emails, name='send_emails'),

    # Exports
    path('course/<int:pk>/export/participants/', views.export_participants, name='export_participants'),
    path('course/<int:pk>/export/faculty/', views.export_faculty, name='export_faculty'),
    path('course/<int:pk>/export/all/', views.export_all, name='export_all'),
    path('course/<int:pk>/export/hotel/', views.export_hotel_summary, name='export_hotel_summary'),
]
