from django.contrib import admin

from .models import WebhookDelivery, WebhookEndpoint

admin.site.register(WebhookEndpoint)
admin.site.register(WebhookDelivery)
