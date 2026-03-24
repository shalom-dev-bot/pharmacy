from django.db import models
from django.utils import timezone
from django.conf import settings


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['name']

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    class Meta:
        verbose_name = "Fournisseur"
        verbose_name_plural = "Fournisseurs"
        ordering = ['name']

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    barcode = models.CharField(max_length=100, blank=True, unique=True, null=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    date_added = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ['name']

    def __str__(self):
        return self.name

    def total_quantity(self):
        return sum(lot.quantity for lot in self.lots.filter(quantity__gt=0))

    def get_stock_status(self):
        qty = self.total_quantity()
        insufficient = getattr(settings, 'INSUFFICIENT_STOCK_THRESHOLD', 5)
        critical = getattr(settings, 'CRITICAL_STOCK_THRESHOLD', 10)
        if qty == 0:
            return 'out', 'Rupture', 'bg-red-100 text-red-800'
        elif qty <= insufficient:
            return 'insufficient', 'Insuffisant', 'bg-red-100 text-red-800'
        elif qty <= critical:
            return 'critical', 'Critique', 'bg-orange-100 text-orange-800'
        return 'ok', 'Normal', 'bg-emerald-100 text-emerald-800'

    def has_expired_lots(self):
        return self.lots.filter(expiration_date__lt=timezone.now().date(), quantity__gt=0).exists()

    def has_near_expiry_lots(self):
        days = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)
        limit = timezone.now().date() + timezone.timedelta(days=days)
        return self.lots.filter(expiration_date__lte=limit, expiration_date__gte=timezone.now().date(), quantity__gt=0).exists()


class ProductLot(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='lots')
    quantity = models.IntegerField(default=0)
    expiration_date = models.DateField()
    date_added = models.DateTimeField(auto_now_add=True)
    batch_number = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "Lot de produit"
        verbose_name_plural = "Lots de produits"
        ordering = ['expiration_date']

    def __str__(self):
        return f"{self.product.name} - Lot {self.pk} ({self.expiration_date})"

    def is_expired(self):
        return self.expiration_date < timezone.now().date()

    def is_near_expiry(self):
        days = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)
        limit = timezone.now().date() + timezone.timedelta(days=days)
        return timezone.now().date() <= self.expiration_date <= limit

    def days_until_expiry(self):
        delta = self.expiration_date - timezone.now().date()
        return delta.days
