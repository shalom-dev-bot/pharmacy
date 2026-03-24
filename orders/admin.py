from django.contrib import admin
from .models import Order, OrderLine

class OrderLineInline(admin.TabularInline):
    model = OrderLine
    extra = 1

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['pk', 'supplier', 'status', 'total_amount', 'date']
    list_filter = ['status']
    inlines = [OrderLineInline]
