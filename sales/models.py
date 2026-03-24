from django.db import models
from django.conf import settings
from django.utils import timezone
from products.models import Product


class Sale(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Vente"
        ordering = ['-date']

    def __str__(self):
        return f"Vente #{self.pk} - {self.date.strftime('%d/%m/%Y %H:%M')}"

    def recalculate_total(self):
        total = sum(line.quantity * line.price for line in self.lines.all())
        self.total_amount = total
        self.save()


class SaleLine(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def subtotal(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
