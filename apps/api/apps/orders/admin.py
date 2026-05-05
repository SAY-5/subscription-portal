from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "subscription", "status", "scheduled_for", "total_cents")
    list_filter = ("status",)
