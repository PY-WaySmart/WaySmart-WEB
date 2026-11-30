import logging
import smtplib

from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .auth_utils import (
    esta_bloqueado_por_intentos,
    limpiar_intentos_fallidos,
    registrar_intento_fallido,
)
from .forms import RegistrationForm
from .models import Perfil
from .registration import crear_registro, enviar_correo_estado_registro

logger = logging.getLogger(__name__)
User = get_user_model()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        request = self.context.get("request")

        try:
            user_obj = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            authenticate(request, username=email, password=password)
            raise AuthenticationFailed("Correo o contraseña incorrectos.")

        perfil = getattr(user_obj, "perfil", None)
        if perfil and esta_bloqueado_por_intentos(perfil):
            raise AuthenticationFailed(
                "Tu cuenta está bloqueada temporalmente por demasiados intentos fallidos."
            )

        user = authenticate(
            request,
            username=user_obj.get_username(),
            password=password,
        )
        if user is None:
            registrar_intento_fallido(perfil)
            raise AuthenticationFailed("Correo o contraseña incorrectos.")

        if perfil is None:
            raise AuthenticationFailed("Tu usuario no tiene un perfil asignado.")
        if perfil.estado == Perfil.Estado.BLOQUEADO:
            raise AuthenticationFailed("Tu cuenta está bloqueada. Contacta al administrador.")
        if perfil.estado == Perfil.Estado.INACTIVO:
            raise AuthenticationFailed("Tu cuenta está inactiva. Contacta al administrador.")
        if perfil.estado == Perfil.Estado.PENDIENTE:
            raise AuthenticationFailed("Tu cuenta aún está pendiente de aprobación.")
        if perfil.estado != Perfil.Estado.ACTIVO:
            raise AuthenticationFailed("Tu cuenta no puede iniciar sesión en este momento.")

        limpiar_intentos_fallidos(perfil)
        attrs["user"] = user
        return attrs


class UserProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)
    rol = serializers.CharField(source="perfil.rol", read_only=True)
    estado = serializers.CharField(source="perfil.estado", read_only=True)


class TokenAPIView(GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh = RefreshToken.for_user(serializer.validated_data["user"])
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            }
        )


class RefreshAPIView(TokenRefreshView):
    permission_classes = [AllowAny]


class RegistrationAPIView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def post(self, request):
        form = RegistrationForm(data=request.data, files=request.FILES)
        if not form.is_valid():
            raise ValidationError(form.errors)

        user, perfil = crear_registro(form.cleaned_data)
        email_sent = True
        try:
            enviar_correo_estado_registro(
                email=user.email,
                nombres=user.first_name,
                apellidos=user.last_name,
                rol_display=perfil.get_rol_display(),
            )
        except (OSError, smtplib.SMTPException):
            email_sent = False
            logger.exception("Registro guardado, pero falló el envío del correo de confirmación")

        return Response(
            {
                "message": "Registro recibido. Tu cuenta está pendiente de aprobación.",
                "email_sent": email_sent,
            },
            status=201,
        )


class CurrentUserAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)
