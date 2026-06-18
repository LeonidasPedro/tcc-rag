"""Views administrativas do módulo de documentos.

Mantidas finas: nenhum trabalho de negócio é feito aqui — toda lógica é
delegada para ``RepositorioDocumentos`` e demais serviços.
"""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from core.models import LogEntry

from .forms import EditarDocumentoForm, UploadDocumentoForm
from .models import RepositorioDocumentos


@login_required
def dashboard(request: HttpRequest) -> HttpResponse:
    termo = request.GET.get("q", "").strip()
    repositorio = RepositorioDocumentos()
    documentos = (
        repositorio.buscar_documento_por_termo(termo)
        if termo
        else repositorio.listar_documentos()
    )
    contexto = {"documentos": documentos, "termo": termo}
    return render(request, "documents/dashboard.html", contexto)


@login_required
def upload(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = UploadDocumentoForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                documento = RepositorioDocumentos().adicionar_documento(
                    arquivo=form.cleaned_data["arquivo"],
                    nome_original=form.cleaned_data["nome_original"],
                    tipo_conteudo=form.tipo_conteudo_inferido(),
                    metadados=form.metadados_extraidos(),
                )
            except Exception as exc:  # noqa: BLE001 — feedback amigável ao admin
                messages.error(
                    request, f"Falha ao processar o documento: {exc}"
                )
            else:
                _registrar_log_admin(
                    request,
                    LogEntry.TipoInteracao.UPLOAD,
                    f"upload documento={documento.id} nome={documento.nome_original}",
                )
                messages.success(
                    request, f"Documento '{documento.nome_original}' indexado com sucesso."
                )
                return redirect("dashboard")
    else:
        form = UploadDocumentoForm()
    return render(request, "documents/upload.html", {"form": form})


@login_required
def remover(request: HttpRequest, doc_id: str) -> HttpResponse:
    repositorio = RepositorioDocumentos()
    documento = get_object_or_404(repositorio.listar_documentos(), pk=doc_id)
    if request.method == "POST":
        nome = documento.nome_original
        try:
            repositorio.remover_documento(str(documento.id))
        except Exception as exc:  # noqa: BLE001
            messages.error(request, f"Falha ao remover documento: {exc}")
        else:
            _registrar_log_admin(
                request,
                LogEntry.TipoInteracao.REMOCAO,
                f"remocao documento={doc_id} nome={nome}",
            )
            messages.success(request, f"Documento '{nome}' removido.")
        return redirect("dashboard")
    return render(request, "documents/remover.html", {"documento": documento})


@login_required
def editar(request: HttpRequest, doc_id: str) -> HttpResponse:
    repositorio = RepositorioDocumentos()
    documento = repositorio.obter_documento_por_id(doc_id)

    if request.method == "POST":
        form = EditarDocumentoForm(request.POST)
        if form.is_valid():
            repositorio.atualizar_documento(
                documento,
                nome_original=form.cleaned_data["nome_original"],
                metadados=form.metadados_atualizados(),
            )
            _registrar_log_admin(
                request,
                LogEntry.TipoInteracao.ADMIN,
                f"editar documento={doc_id}",
            )
            messages.success(request, "Documento atualizado.")
            return redirect("dashboard")
    else:
        metadados = documento.metadados or {}
        form = EditarDocumentoForm(
            initial={
                "nome_original": documento.nome_original,
                "tags": ", ".join(metadados.get("tags", [])),
                "departamento": metadados.get("departamento", ""),
            }
        )
    return render(
        request, "documents/editar.html", {"form": form, "documento": documento}
    )


def _registrar_log_admin(request: HttpRequest, tipo: str, dados: str) -> None:
    """Registra ação administrativa via LogManager (importação tardia)."""
    from logs.models import LogManager

    LogManager.registrar_entrada_log(
        usuario_id=request.user.username,
        tipo_interacao=tipo,
        dados_relevantes=dados,
    )
