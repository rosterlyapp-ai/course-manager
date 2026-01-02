"""
URL patterns for participant-facing views.
"""

from django.urls import path
from . import views

urlpatterns = [
    path('respond/<uuid:token>/', views.respond, name='respond'),
    path('form/<uuid:token>/', views.participant_form, name='participant_form'),
    path('confirmation/<uuid:token>/', views.confirmation, name='confirmation'),
]
