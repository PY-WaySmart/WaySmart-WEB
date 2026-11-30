from datetime import timedelta

from django.utils import timezone

MAX_INTENTOS_FALLIDOS = 5
BLOQUEO_MINUTOS = 15


def esta_bloqueado_por_intentos(perfil):
    if not perfil or not perfil.bloqueado_hasta:
        return False
    return perfil.bloqueado_hasta > timezone.now()


def registrar_intento_fallido(perfil):
    if not perfil:
        return
    perfil.intentos_fallidos = (perfil.intentos_fallidos or 0) + 1
    if perfil.intentos_fallidos >= MAX_INTENTOS_FALLIDOS:
        perfil.bloqueado_hasta = timezone.now() + timedelta(minutes=BLOQUEO_MINUTOS)
        perfil.intentos_fallidos = 0
    perfil.save(
        update_fields=["intentos_fallidos", "bloqueado_hasta", "fecha_actualizacion"]
    )


def limpiar_intentos_fallidos(perfil):
    if not perfil:
        return
    if perfil.intentos_fallidos or perfil.bloqueado_hasta:
        perfil.intentos_fallidos = 0
        perfil.bloqueado_hasta = None
        perfil.save(
            update_fields=["intentos_fallidos", "bloqueado_hasta", "fecha_actualizacion"]
        )
