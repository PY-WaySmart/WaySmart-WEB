from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from .views import dashboard

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("panel/", dashboard, name="dashboard"),
    path("usuarios/", include("users.urls")),
    path("empresas/", include("companies.urls")),
    path("repartidores/", include("drivers.urls")),
    path("servicios/", include("services.urls")),
    path("rutas/", include("routes.urls")),
    path("pagos/", include("payments.urls")),
    path("api/v1/", include("users.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)