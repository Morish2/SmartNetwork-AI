# backend/agent/urls.py
from django.urls import path

from . import views

app_name = "agent"

urlpatterns = [
    path("", views.analyze_config, name="analyze"),
]