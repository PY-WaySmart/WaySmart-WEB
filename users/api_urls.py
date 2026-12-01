from django.urls import path

from .api import CurrentUserAPIView, RefreshAPIView, RegistrationAPIView, TokenAPIView

app_name = "api"

urlpatterns = [
    path("auth/register/", RegistrationAPIView.as_view(), name="register"),
    path("auth/token/", TokenAPIView.as_view(), name="token"),
    path("auth/token/refresh/", RefreshAPIView.as_view(), name="token-refresh"),
    path("auth/me/", CurrentUserAPIView.as_view(), name="me"),
]
