from django.urls import path

from .views import CurrentPlanView

urlpatterns = [
    path("plan", CurrentPlanView.as_view(), name="me-plan"),
]
