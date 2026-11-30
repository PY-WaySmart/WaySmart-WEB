from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from drivers.models import Repartidor
from users.models import Perfil


class AuthenticationAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="driver-api",
            email="driver@example.com",
            password="TestPass123!",
            first_name="Ana",
            last_name="Lopez",
            is_active=True,
        )
        self.perfil = self.user.perfil
        self.perfil.rol = Perfil.Rol.REPARTIDOR
        self.perfil.estado = Perfil.Estado.ACTIVO
        self.perfil.save()

    def test_active_user_can_get_jwt_and_read_own_profile(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"email": "DRIVER@example.com", "password": "TestPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        profile_response = self.client.get("/api/v1/auth/me/")

        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(profile_response.data["email"], "driver@example.com")
        self.assertEqual(profile_response.data["rol"], Perfil.Rol.REPARTIDOR)
        self.assertEqual(profile_response.data["estado"], Perfil.Estado.ACTIVO)

    def test_refresh_token_returns_a_new_access_token(self):
        login_response = self.client.post(
            "/api/v1/auth/token/",
            {"email": self.user.email, "password": "TestPass123!"},
            format="json",
        )

        response = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": login_response.data["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)

    def test_pending_user_cannot_get_jwt(self):
        self.perfil.estado = Perfil.Estado.PENDIENTE
        self.perfil.save()

        response = self.client.post(
            "/api/v1/auth/token/",
            {"email": self.user.email, "password": "TestPass123!"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertNotIn("access", response.data)

    def test_invalid_password_increments_failed_attempts(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"email": self.user.email, "password": "incorrect"},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.perfil.refresh_from_db()
        self.assertEqual(self.perfil.intentos_fallidos, 1)

    def test_profile_requires_authentication(self):
        response = self.client.get("/api/v1/auth/me/")

        self.assertEqual(response.status_code, 401)


class RegistrationAPITests(APITestCase):
    @patch("users.api.enviar_correo_estado_registro")
    def test_driver_registration_uses_existing_pending_approval_flow(self, send_email):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "first_name": "Luis",
                "last_name": "Perez",
                "username": "luis-api",
                "email": "luis@example.com",
                "role": Perfil.Rol.REPARTIDOR,
                "identification": "123456789",
                "phone": "3007654321",
                "password": "Qx7!vV3z#9pLm2",
                "password_confirmation": "Qx7!vV3z#9pLm2",
                "terms": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["email_sent"])
        self.assertTrue(send_email.called)
        user = get_user_model().objects.get(username="luis-api")
        self.assertFalse(user.is_active)
        self.assertEqual(user.perfil.estado, Perfil.Estado.PENDIENTE)
        self.assertTrue(Repartidor.objects.filter(usuario=user).exists())
        self.assertNotIn("access", response.data)

    @patch("users.api.enviar_correo_estado_registro", side_effect=OSError("SMTP unavailable"))
    def test_email_failure_is_reported_without_discarding_registration(self, send_email):
        with self.assertLogs("users.api", level="ERROR"):
            response = self.client.post(
                "/api/v1/auth/register/",
                {
                    "first_name": "Luis",
                    "last_name": "Perez",
                    "username": "luis-api",
                    "email": "luis@example.com",
                    "role": Perfil.Rol.REPARTIDOR,
                    "identification": "123456789",
                    "phone": "3007654321",
                    "password": "Qx7!vV3z#9pLm2",
                    "password_confirmation": "Qx7!vV3z#9pLm2",
                    "terms": True,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        self.assertFalse(response.data["email_sent"])
        self.assertTrue(send_email.called)
        self.assertTrue(
            get_user_model().objects.filter(email="luis@example.com").exists()
        )

    def test_invalid_registration_returns_field_errors_without_creating_user(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "invalid@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.data)
        self.assertFalse(
            get_user_model().objects.filter(email="invalid@example.com").exists()
        )
