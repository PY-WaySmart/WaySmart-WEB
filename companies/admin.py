from django.conf import settings
from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import action

from drivers.models import Documento
from users.models import Perfil

from .models import Convenio, Empresa


class DocumentoEmpresaInline(admin.TabularInline):
    """Muestra los documentos asociados a la empresa (solo lectura)."""

    model = Documento
    extra = 0
    can_delete = False
    verbose_name = "Documento"
    verbose_name_plural = "Documentos de la empresa"
    readonly_fields = ("tipo_documento", "enlace_archivo", "estado", "fecha_subida")
    fields = ("tipo_documento", "enlace_archivo", "estado", "fecha_subida")
    fk_name = "empresa"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(entidad_tipo=Documento.EntidadTipo.EMPRESA)

    def enlace_archivo(self, obj):
        if not obj.url_archivo:
            return "—"
        return format_html(
            '<a href="{}{}" target="_blank" rel="noopener">Ver documento</a>',
            settings.MEDIA_URL,
            obj.url_archivo,
        )

    enlace_archivo.short_description = "Archivo"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Empresa)
class EmpresaAdmin(ModelAdmin):
    list_display = (
        "nombre",
        "nit",
        "usuario",
        "tipo_colaboracion",
        "estado",
        "cantidad_documentos",
        "fecha_validacion",
    )
    list_filter = ("estado", "tipo_colaboracion")
    search_fields = (
        "nombre",
        "nit",
        "usuario__username",
        "usuario__email",
        "representante_legal_nombre",
    )
    readonly_fields = ("fecha_validacion",)
    inlines = [DocumentoEmpresaInline]
    actions_row = (
        "aprobar_empresa",
        "ir_a_rechazar",
    )
    ordering = ("estado", "-pk")

    fieldsets = (
        (
            "Datos de la empresa",
            {
                "fields": (
                    "usuario",
                    "nombre",
                    "nit",
                    "direccion",
                    "telefono_contacto",
                    "tipo_colaboracion",
                )
            },
        ),
        (
            "Representante legal",
            {
                "fields": (
                    "representante_legal_nombre",
                    "representante_legal_telefono",
                    "representante_legal_correo",
                )
            },
        ),
        (
            "Validación",
            {
                "fields": (
                    "estado",
                    "observacion_rechazo",
                    "fecha_validacion",
                )
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("usuario")
            .prefetch_related("documentos")
        )

    @admin.display(description="Documentos")
    def cantidad_documentos(self, obj):
        total = obj.documentos.count()
        if total == 0:
            return format_html('<span style="color:#7f8c8d;">Sin docs</span>')
        return format_html(
            '<span style="color:#2980b9;font-weight:bold;">{} doc(s)</span>',
            total,
        )

    def has_manage_empresa_permission(self, request):
        if request.user.is_superuser:
            return True
        perfil = getattr(request.user, "perfil", None)
        return bool(
            request.user.is_staff
            and perfil
            and perfil.rol == Perfil.Rol.ADMINISTRADOR
        )

    @action(
        description="Aprobar",
        permissions=["manage_empresa"],
        dialog={
            "title": "Aprobar empresa",
            "description": (
                "La empresa pasará a estado APROBADO y podrá solicitar servicios. "
                "¿Continuar?"
            ),
            "submit_text": "Aprobar",
        },
    )
    def aprobar_empresa(self, request, form, object_id):
        try:
            empresa = Empresa.objects.get(pk=object_id)
        except Empresa.DoesNotExist:
            messages.error(request, "Empresa no encontrada.")
            return

        if empresa.estado != Empresa.Estado.PENDIENTE:
            messages.warning(
                request,
                f"La empresa «{empresa.nombre}» no está en estado PENDIENTE.",
            )
            return

        try:
            empresa.aprobar()
            messages.success(
                request,
                f"Empresa «{empresa.nombre}» aprobada. Ya puede solicitar servicios.",
            )
        except Exception as exc:
            messages.error(request, f"No se pudo aprobar: {exc}")

    @action(
        description="Rechazar",
        permissions=["manage_empresa"],
    )
    def ir_a_rechazar(self, request, form, object_id):
        url = reverse("admin:companies_empresa_change", args=[object_id])
        messages.info(
            request,
            "Indique el motivo de rechazo en el campo «Observación de rechazo», "
            "cambie el estado a RECHAZADO y guarde.",
        )
        return HttpResponseRedirect(url)

    def save_model(self, request, obj, form, change):
        # Validar motivo obligatorio al rechazar desde el formulario
        if obj.estado == Empresa.Estado.RECHAZADO:
            if not obj.observacion_rechazo or not obj.observacion_rechazo.strip():
                messages.error(
                    request,
                    "Debes indicar el motivo de rechazo en el campo "
                    "«Observación de rechazo».",
                )
                return

            try:
                obj.rechazar(obj.observacion_rechazo)
                messages.success(
                    request,
                    f"Empresa «{obj.nombre}» rechazada correctamente.",
                )
                return
            except ValueError as exc:
                messages.error(request, str(exc))
                return

        # Si se marca como APROBADO desde el formulario, usar la lógica de aprobar
        if obj.estado == Empresa.Estado.APROBADO:
            try:
                obj.aprobar()
                messages.success(
                    request,
                    f"Empresa «{obj.nombre}» aprobada correctamente.",
                )
                return
            except Exception as exc:
                messages.error(request, f"No se pudo aprobar: {exc}")
                return

        super().save_model(request, obj, form, change)


@admin.register(Convenio)
class ConvenioAdmin(ModelAdmin):
    list_display = (
        "empresa",
        "porcentaje_comision",
        "fecha_inicio",
        "fecha_termino",
        "estado",
    )
    list_filter = ("estado",)
    search_fields = ("empresa__nombre", "empresa__nit")