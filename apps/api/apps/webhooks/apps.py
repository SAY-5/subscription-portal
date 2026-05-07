from django.apps import AppConfig


class WebhooksConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.webhooks"

    def ready(self) -> None:  # pragma: no cover  - signals wired here
        # Importing the module wires up the post_save signal handlers.
        from . import signals  # noqa: F401
