from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.db.models import Q, Sum
from django.shortcuts import render
from django.utils import timezone

from companies.models import Empresa
from drivers.models import Repartidor, Vehiculo
from payments.models import PagoRepartidor
from routes.models import Asignacion, SeguimientoGeolocalizacion
from services.models import Destino, Servicio
from users.models import Perfil


@login_required
def dashboard(request):
    perfil = getattr(request.user, "perfil", None)
    rol = perfil.rol if perfil else None
    if request.user.is_staff or request.user.is_superuser:
        rol = Perfil.Rol.ADMINISTRADOR
    context = {
        "rol": rol,
        "dashboard_variant": (
            "admin"
            if rol == Perfil.Rol.ADMINISTRADOR or not rol
            else rol
        ),
        "perfil": perfil,
        "empresas_count": Empresa.objects.count(),
        "repartidores_count": Repartidor.objects.count(),
        "servicios_count": Servicio.objects.count(),
        "asignaciones_count": Asignacion.objects.count(),
        "pagos_count": PagoRepartidor.objects.count(),
    }

    if rol == Perfil.Rol.EMPRESA:
        empresas = Empresa.objects.filter(usuario=request.user)
        context["mis_empresas"] = empresas
        mis_servicios = Servicio.objects.filter(
            empresa__usuario=request.user
        ).select_related("empresa")
        context["servicios_count"] = mis_servicios.count()
        context["mis_servicios"] = mis_servicios.order_by("-pk")[:5]
        context["servicios_solicitados"] = mis_servicios.filter(
            estado=Servicio.Estado.SOLICITADO
        ).count()
        context["servicios_en_proceso"] = mis_servicios.filter(
            estado=Servicio.Estado.EN_PROCESO
        ).count()
        context["servicios_completados"] = mis_servicios.filter(
            estado=Servicio.Estado.COMPLETADO
        ).count()
        context["servicios_cancelados"] = mis_servicios.filter(
            estado=Servicio.Estado.CANCELADO
        ).count()
        mis_destinos = Destino.objects.filter(
            Q(servicio__empresa__usuario=request.user)
            | Q(asignacion__servicio__empresa__usuario=request.user)
        ).distinct()
        context["entregas_count"] = mis_destinos.count()
        context["entregas_completadas"] = mis_destinos.filter(
            estado_entrega=Destino.EstadoEntrega.ENTREGADO
        ).count()
        context["entregas_pendientes"] = mis_destinos.filter(
            estado_entrega=Destino.EstadoEntrega.PENDIENTE
        ).count()
        context["entregas_en_ruta"] = mis_destinos.filter(
            estado_entrega=Destino.EstadoEntrega.EN_RUTA
        ).count()
        context["empresa_solicitud_pendiente"] = empresas.filter(
            estado=Empresa.Estado.PENDIENTE
        ).exists()
        context["repartidores_count"] = Repartidor.objects.count()
        context["asignaciones_count"] = Asignacion.objects.filter(
            servicio__empresa__usuario=request.user
        ).count()
    elif rol == Perfil.Rol.REPARTIDOR:
        context["mis_repartidores"] = Repartidor.objects.filter(
            usuario=request.user
        )
        mis_asignaciones = Asignacion.objects.filter(
            repartidor__usuario=request.user
        ).select_related("servicio__empresa").order_by("-pk")
        context["mis_asignaciones"] = mis_asignaciones[:5]
        context["asignaciones_por_aceptar"] = mis_asignaciones.filter(
            estado__iexact="Pendiente"
        )[:3]
        context["mis_pagos"] = PagoRepartidor.objects.filter(
            repartidor__usuario=request.user
        ).order_by("-fecha_pago")[:5]
        context["asignaciones_count"] = mis_asignaciones.count()
        context["asignaciones_activas"] = mis_asignaciones.filter(
            estado__in=("Aceptada", "En curso")
        ).count()
        context["asignaciones_completadas"] = mis_asignaciones.filter(
            estado="Completada"
        ).count()
        context["pagos_count"] = PagoRepartidor.objects.filter(
            repartidor__usuario=request.user
        ).count()
        mis_pagos = PagoRepartidor.objects.filter(repartidor__usuario=request.user)
        context["pagos_pendientes_total"] = (
            mis_pagos.filter(estado=PagoRepartidor.Estado.PENDIENTE).aggregate(
                total=Sum("monto_neto")
            )["total"]
            or 0
        )
        context["repartidores_count"] = Repartidor.objects.filter(
            usuario=request.user
        ).count()
        repartidor = context["mis_repartidores"].first()
        context["repartidor_estado"] = repartidor.estado if repartidor else ""
        vehiculos = Vehiculo.objects.filter(repartidor__usuario=request.user)
        context["vehiculos_count"] = vehiculos.count()
        context["vehiculo_activo"] = vehiculos.filter(
            activo=True,
            estado=Vehiculo.Estado.ACTIVO,
        ).first()
        context["vehiculos_pendientes"] = vehiculos.filter(
            estado=Vehiculo.Estado.PENDIENTE
        ).count()
        context["mis_destinos"] = (
            Destino.objects.filter(
                Q(asignacion__repartidor__usuario=request.user)
                | Q(servicio__asignaciones__repartidor__usuario=request.user)
            )
            .select_related("servicio", "asignacion")
            .distinct()
        )
        context["destinos_completados"] = context["mis_destinos"].filter(
            estado_entrega=Destino.EstadoEntrega.ENTREGADO
        ).count()
        context["destinos_pendientes"] = context["mis_destinos"].filter(
            estado_entrega=Destino.EstadoEntrega.PENDIENTE
        ).count()
        context["destinos_en_ruta"] = context["mis_destinos"].filter(
            estado_entrega=Destino.EstadoEntrega.EN_RUTA
        ).count()
        context["destinos_total"] = context["mis_destinos"].count()
        context["destinos_progress"] = (
            round(context["destinos_completados"] * 100 / context["destinos_total"])
            if context["destinos_total"]
            else 0
        )
        context["ultima_ubicacion"] = None
        context["gps_al_dia"] = False
        if repartidor:
            ultima_ubicacion = SeguimientoGeolocalizacion.objects.filter(
                repartidor=repartidor
            ).order_by("-timestamp").first()
            context["ultima_ubicacion"] = ultima_ubicacion
            if ultima_ubicacion:
                antiguedad = timezone.now() - ultima_ubicacion.timestamp
                context["gps_al_dia"] = (
                    timedelta(0) <= antiguedad <= timedelta(seconds=15)
                )
    else:
        user_model = get_user_model()
        context["usuarios_count"] = user_model.objects.count()
        context["usuarios_activos_count"] = user_model.objects.filter(
            is_active=True
        ).count()
        context["perfiles_pendientes_count"] = Perfil.objects.filter(
            estado=Perfil.Estado.PENDIENTE
        ).count()
        context["servicios_en_proceso"] = Servicio.objects.filter(
            estado=Servicio.Estado.EN_PROCESO
        ).count()
        context["empresas_pendientes"] = Empresa.objects.filter(
            estado=Empresa.Estado.PENDIENTE
        ).count()
        context["repartidores_pendientes"] = Repartidor.objects.filter(
            estado=Repartidor.Estado.PENDIENTE
        ).count()
        context["vehiculos_pendientes"] = Vehiculo.objects.filter(
            estado=Vehiculo.Estado.PENDIENTE
        ).count()
        context["asignaciones_pendientes"] = Asignacion.objects.filter(
            estado__iexact="Pendiente"
        ).count()
        context["entregas_en_ruta"] = Destino.objects.filter(
            estado_entrega=Destino.EstadoEntrega.EN_RUTA
        ).count()
        context["pagos_pendientes"] = PagoRepartidor.objects.filter(
            estado=PagoRepartidor.Estado.PENDIENTE
        ).count()
        context["pagos_pendientes_total"] = (
            PagoRepartidor.objects.filter(
                estado=PagoRepartidor.Estado.PENDIENTE
            ).aggregate(total=Sum("monto_neto"))["total"]
            or 0
        )

    return render(request, "dashboard.html", context)


def fn_inicio(request):
    return render(request, "pr_waysmart/bienvenido.html")