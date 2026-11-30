from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class Empresa(models.Model):
    class TipoColaboracion(models.TextChoices):
        SOCIO = "SOCIO", "Socio Comercial"
        PROVEEDOR = "PROVEEDOR", "Proveedor"
        ALIADO = "ALIADO", "Aliado Estratégico"

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        APROBADO = "APROBADO", "Aprobado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="empresas",
    )
    nombre = models.CharField(max_length=200)
    nit = models.CharField(max_length=50, unique=True)
    direccion = models.CharField(max_length=300)
    telefono_contacto = models.CharField(max_length=20)
    representante_legal_nombre = models.CharField(max_length=200)
    representante_legal_telefono = models.CharField(max_length=20)
    representante_legal_correo = models.EmailField(max_length=225)
    tipo_colaboracion = models.CharField(
        max_length=50,
        choices=TipoColaboracion.choices,
    )
    estado = models.CharField(
        max_length=50,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    observacion_rechazo = models.TextField(blank=True, null=True)
    fecha_validacion = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Empresa"
        verbose_name_plural = "Empresas"
        ordering = ["-pk"]

    def __str__(self):
        return self.nombre

    def _activar_acceso_usuario(self):
        """Activa el perfil y el usuario para que la empresa pueda solicitar servicios."""
        from users.models import Perfil

        perfil = getattr(self.usuario, "perfil", None)
        if perfil is None:
            return

        update_fields = []
        if perfil.estado != Perfil.Estado.ACTIVO:
            perfil.estado = Perfil.Estado.ACTIVO
            update_fields.append("estado")
        if perfil.intentos_fallidos or perfil.bloqueado_hasta:
            perfil.intentos_fallidos = 0
            perfil.bloqueado_hasta = None
            update_fields.extend(["intentos_fallidos", "bloqueado_hasta"])
        if update_fields:
            update_fields.append("fecha_actualizacion")
            perfil.save(update_fields=update_fields)

        if not self.usuario.is_active:
            self.usuario.is_active = True
            self.usuario.save(update_fields=["is_active"])

    @transaction.atomic
    def aprobar(self):
        """Marca la empresa como APROBADO y habilita el acceso del usuario."""
        self.estado = self.Estado.APROBADO
        self.observacion_rechazo = None
        self.fecha_validacion = timezone.now()
        self.save(
            update_fields=[
                "estado",
                "observacion_rechazo",
                "fecha_validacion",
            ]
        )
        self._activar_acceso_usuario()

    @transaction.atomic
    def rechazar(self, motivo: str):
        """Marca la empresa como RECHAZADO. El motivo es obligatorio."""
        if not motivo or not str(motivo).strip():
            raise ValueError("El motivo de rechazo es obligatorio.")

        self.estado = self.Estado.RECHAZADO
        self.observacion_rechazo = str(motivo).strip()
        self.fecha_validacion = timezone.now()
        self.save(
            update_fields=[
                "estado",
                "observacion_rechazo",
                "fecha_validacion",
            ]
        )

    @transaction.atomic
    def reenviar_a_pendiente(self):
        """Vuelve la empresa a PENDIENTE para una nueva revisión."""
        self.estado = self.Estado.PENDIENTE
        self.observacion_rechazo = None
        self.fecha_validacion = None
        self.save(
            update_fields=[
                "estado",
                "observacion_rechazo",
                "fecha_validacion",
            ]
        )


class Convenio(models.Model):
    class Estado(models.TextChoices):
        ACTIVO = "ACTIVO", "Activo"
        INACTIVO = "INACTIVO", "Inactivo"
        FINALIZADO = "FINALIZADO", "Finalizado"

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name="convenios",
    )
    porcentaje_comision = models.DecimalField(max_digits=5, decimal_places=2)
    zonas_cobertura = models.TextField()
    condiciones_facturacion = models.TextField()
    fecha_inicio = models.DateField()
    fecha_termino = models.DateField()
    estado = models.CharField(
        max_length=50,
        choices=Estado.choices,
        default=Estado.ACTIVO,
    )

    def __str__(self):
        return f"Convenio #{self.pk} - {self.empresa.nombre}"