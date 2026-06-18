"""Rotas do módulo de documentos."""
from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("upload/", views.upload, name="upload_documento"),
    path("<uuid:doc_id>/remover/", views.remover, name="remover_documento"),
    path("<uuid:doc_id>/editar/", views.editar, name="editar_documento"),
]
