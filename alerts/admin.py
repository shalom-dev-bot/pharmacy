from django.contrib import admin
from .models import AlertLog

@admin.register(AlertLog)
class AlertLogAdmin(admin.ModelAdmin):
    list_display = ['product_name', 'alert_type', 'created_at', 'is_read']
    list_filter = ['alert_type', 'is_read']
