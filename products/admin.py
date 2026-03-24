from django.contrib import admin
from .models import Product, ProductLot, Category, Supplier

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name']

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact', 'email', 'phone']

class LotInline(admin.TabularInline):
    model = ProductLot
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name', 'barcode']
    inlines = [LotInline]

@admin.register(ProductLot)
class ProductLotAdmin(admin.ModelAdmin):
    list_display = ['product', 'quantity', 'expiration_date', 'date_added']
    list_filter = ['expiration_date']
