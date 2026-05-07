"""Root URL configuration."""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.orders.views import OrderReceiptPdfView


def healthcheck(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", healthcheck, name="health"),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/me/", include("apps.accounts.urls")),
    path("api/me/", include("apps.plans.urls")),
    path("api/me/", include("apps.delivery.urls")),
    path("api/me/", include("apps.orders.urls")),
    path("api/me/", include("apps.payments.urls")),
    path("api/admin/", include("apps.webhooks.urls")),
    # Out-of-band signed receipt PDF — not under /api/me/ so no JWT.
    path(
        "receipts/orders/<int:pk>.pdf",
        OrderReceiptPdfView.as_view(),
        name="order-receipt-pdf",
    ),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
]
