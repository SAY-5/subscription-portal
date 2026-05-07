from django.urls import path

from .views import (
    OrderListView,
    OrderReceiptUrlView,
    OrderRescheduleView,
    OrderSkipView,
)

urlpatterns = [
    path("orders", OrderListView.as_view(), name="me-orders"),
    path("orders/<int:pk>/skip", OrderSkipView.as_view(), name="me-order-skip"),
    path(
        "orders/<int:pk>/reschedule",
        OrderRescheduleView.as_view(),
        name="me-order-reschedule",
    ),
    path(
        "orders/<int:pk>/receipt.pdf",
        OrderReceiptUrlView.as_view(),
        name="me-order-receipt-url",
    ),
]
