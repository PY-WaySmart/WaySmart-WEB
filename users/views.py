import logging

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect, render
from django.views.generic import ListView

from .auth_utils import (
    esta_bloqueado_por_intentos,
    limpiar_intentos_fallidos,
    registrar_intento_fallido,
)
from .forms import LoginForm, RegistrationForm
from .models import Perfil
from .registration import crear_registro, enviar_correo_estado_registro

User = get_user_model()
logger = logging.getLogger(__name__)


class PerfilListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    model = Perfil
    template_name = "users/list.html"
    context_object_name = "object_list"

    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser


def registration_view(request):
    if request.user.is_authenticated:
        return redirigir_por_rol(request.user)

    form = RegistrationForm(request.POST or None, request.FILES or None)

    if request.method == "POST" and form.is_valid():
        user, perfil = crear_registro(form.cleaned_data)

        try:
            enviar_correo_estado_registro(
                email=user.email,
                nombres=user.first_name,
                apellidos=user.last_name,
                rol_display=perfil.get_rol_display(),
            )
            messages.success(
                request,
                "Tu registro fue enviado. Tu cuenta quedó en estado PENDIENTE de aprobación; "
                "revisa tu correo para ver la confirmación.",
            )
        except Exception:
            logger.exception("Registro guardado en users, pero falló el envío de correo SMTP")
            messages.warning(
                request,
                "Tu registro fue enviado y quedó en estado PENDIENTE de aprobación, "
                "pero no se pudo enviar el correo de confirmación.",
            )

        return redirect("users:login")

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirigir_por_rol(request.user)

    form = LoginForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        password = form.cleaned_data["password"]
        remember_me = form.cleaned_data.get("remember_me", False)

        try:
            user_obj = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            messages.error(request, "Correo o contraseña incorrectos.")
            return render(request, "users/login.html", {"form": form})

        perfil = getattr(user_obj, "perfil", None)

        if perfil and esta_bloqueado_por_intentos(perfil):
            messages.error(
                request,
                "Tu cuenta está bloqueada temporalmente por demasiados intentos fallidos. "
                "Intenta de nuevo en unos minutos.",
            )
            return render(request, "users/login.html", {"form": form})

        user = authenticate(request, username=user_obj.username, password=password)

        if user is None:
            registrar_intento_fallido(perfil)
            messages.error(request, "Correo o contraseña incorrectos.")
            return render(request, "users/login.html", {"form": form})

        if not user.is_active:
            messages.error(
                request,
                "Tu cuenta está desactivada. Contacta al administrador.",
            )
            return render(request, "users/login.html", {"form": form})

        if perfil is None:
            messages.error(request, "Tu usuario no tiene un perfil asignado.")
            return render(request, "users/login.html", {"form": form})

        if perfil.estado == Perfil.Estado.BLOQUEADO:
            messages.error(
                request,
                "Tu cuenta está bloqueada. Contacta al administrador.",
            )
            return render(request, "users/login.html", {"form": form})

        if perfil.estado == Perfil.Estado.INACTIVO:
            messages.error(
                request,
                "Tu cuenta está inactiva. Contacta al administrador.",
            )
            return render(request, "users/login.html", {"form": form})

        if perfil.estado == Perfil.Estado.PENDIENTE:
            messages.error(
                request,
                "Tu cuenta aún está pendiente de aprobación. "
                "No puedes iniciar sesión todavía.",
            )
            return render(request, "users/login.html", {"form": form})

        if perfil.estado != Perfil.Estado.ACTIVO:
            messages.error(
                request,
                "Tu cuenta no puede iniciar sesión en este momento.",
            )
            return render(request, "users/login.html", {"form": form})

        limpiar_intentos_fallidos(perfil)
        login(request, user)

        if not remember_me:
            request.session.set_expiry(0)
        else:
            request.session.set_expiry(60 * 60 * 24 * 14)

        return redirigir_por_rol(user)

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "Sesión cerrada correctamente.")
    return redirect("users:login")


def redirigir_por_rol(user):
    perfil = getattr(user, "perfil", None)

    if user.is_superuser or (perfil and perfil.rol == Perfil.Rol.ADMINISTRADOR):
        return redirect("dashboard")
    if perfil and perfil.rol == Perfil.Rol.EMPRESA:
        return redirect("dashboard")
    if perfil and perfil.rol == Perfil.Rol.REPARTIDOR:
        return redirect("dashboard")

    return redirect("home")
