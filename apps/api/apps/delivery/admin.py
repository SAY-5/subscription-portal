from django.contrib import admin

from .models import DeliveryPreference


@admin.register(DeliveryPreference)
class DeliveryPreferenceAdmin(admin.ModelAdmin):
    list_display = ("subscription", "frequency", "preferred_dow")
