from django.urls import path

from .views import DeliveryPreferenceView

urlpatterns = [
    path("delivery", DeliveryPreferenceView.as_view(), name="me-delivery"),
]
