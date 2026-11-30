from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db import transaction

from companies.models import Empresa
from drivers.models import Documento, Repartidor

from .models import Perfil

User = get_user_model()


@transaction.atomic
def crear_registro(cleaned_data):
    user = User.objects.create_user(
        username=cleaned_data["username"],
        email=cleaned_data["email"],
        password=cleaned_data["password"],
        first_name=cleaned_data["first_name"].strip(),
        last_name=cleaned_data["last_name"].strip(),
        is_active=False,
    )
    perfil, _ = Perfil.objects.get_or_create(usuario=user)
    perfil.rol = cleaned_data["role"]
    perfil.estado = Perfil.Estado.PENDIENTE
    perfil.save(update_fields=["rol", "estado", "fecha_actualizacion"])

    if perfil.rol == Perfil.Rol.EMPRESA:
        empresa = Empresa.objects.create(
            usuario=user,
            nombre=cleaned_data["business_name"],
            nit=cleaned_data["nit"],
            direccion=cleaned_data["business_address"],
            telefono_contacto=cleaned_data["business_phone"],
            representante_legal_nombre=cleaned_data["legal_name"],
            representante_legal_telefono=cleaned_data["legal_phone"],
            representante_legal_correo=cleaned_data["legal_email"],
            tipo_colaboracion=cleaned_data["tipo_colaboracion"],
            estado=Empresa.Estado.PENDIENTE,
        )

        for tipo_doc, archivo in (
            ("rut", cleaned_data.get("archivo_rut")),
            ("camara_comercio", cleaned_data.get("archivo_camara_comercio")),
        ):
            if archivo:
                ruta = default_storage.save(
                    f"empresas/documentos/{cleaned_data['nit']}_{tipo_doc}_{archivo.name}",
                    archivo,
                )
                Documento.objects.create(
                    tipo_documento=tipo_doc,
                    url_archivo=ruta,
                    estado=Documento.Estado.VIGENTE,
                    usuario=user,
                    empresa=empresa,
                    entidad_tipo=Documento.EntidadTipo.EMPRESA,
                )
    else:
        Repartidor.objects.create(
            usuario=user,
            nombres=user.first_name,
            apellidos=user.last_name,
            nro_identificacion=cleaned_data["identification"],
            telefono=cleaned_data["phone"],
            estado=Repartidor.Estado.PENDIENTE,
        )

    return user, perfil


def enviar_correo_estado_registro(email, nombres, apellidos, rol_display):
    asunto = "WaySmart – Confirmación de registro y estado de cuenta"
    mensaje = (
        f"Hola {nombres} {apellidos},\n\n"
        f"Tu solicitud de registro como {rol_display} en WaySmart se recibió correctamente.\n\n"
        "Estado de tu cuenta: PENDIENTE\n\n"
        "Un administrador revisará tus datos. Cuando tu cuenta sea aprobada "
        "podrás iniciar sesión y operar en la plataforma.\n\n"
        "Si no solicitaste este mensaje, ignóralo.\n\n"
        "— Equipo WaySmart"
    )
    send_mail(
        subject=asunto,
        message=mensaje,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[email],
        fail_silently=False,
    )
