from django.urls import path

from .views import PaymentMethodDelete, PaymentMethodListCreate, PaymentMethodSetDefault

urlpatterns = [
    path("payment-methods", PaymentMethodListCreate.as_view(), name="me-payment-methods"),
    path(
        "payment-methods/<int:pk>/default",
        PaymentMethodSetDefault.as_view(),
        name="me-payment-method-default",
    ),
    path(
        "payment-methods/<int:pk>",
        PaymentMethodDelete.as_view(),
        name="me-payment-method-delete",
    ),
]
