"""Rotas do painel analítico de logs."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.analytics, name="analytics"),
    path("exportar/", views.exportar_csv, name="exportar_logs"),
]
