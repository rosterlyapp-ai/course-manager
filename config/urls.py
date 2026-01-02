"""
URL configuration for Course Manager application.
"""

from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path('dashboard/', include('courses.urls')),
    path('', include('participants.urls')),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
]
