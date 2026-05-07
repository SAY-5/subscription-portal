from django.urls import path

from .admin_views import WebhookDLQListView, WebhookDLQReplayView

urlpatterns = [
    path("webhooks/dlq", WebhookDLQListView.as_view(), name="admin-webhooks-dlq"),
    path(
        "webhooks/dlq/<int:pk>/replay",
        WebhookDLQReplayView.as_view(),
        name="admin-webhooks-dlq-replay",
    ),
]
