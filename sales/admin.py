from django.contrib import admin
from .models import Sale, SaleLine

class SaleLineInline(admin.TabularInline):
    model = SaleLine
    extra = 0

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['pk', 'user', 'total_amount', 'date']
    list_filter = ['date', 'user']
    inlines = [SaleLineInline]
