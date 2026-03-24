from django.db import models
from products.models import Supplier, Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'En attente'),
        ('validated', 'Validée'),
        ('delivered', 'Livrée'),
        ('cancelled', 'Annulée'),
    ]
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Commande"
        ordering = ['-date']

    def __str__(self):
        return f"Commande #{self.pk} - {self.supplier.name}"

    def get_status_color(self):
        colors = {
            'pending': 'bg-yellow-100 text-yellow-800',
            'validated': 'bg-blue-100 text-blue-800',
            'delivered': 'bg-emerald-100 text-emerald-800',
            'cancelled': 'bg-red-100 text-red-800',
        }
        return colors.get(self.status, 'bg-gray-100 text-gray-800')

    def recalculate_total(self):
        total = sum(line.quantity * line.price for line in self.lines.all())
        self.total_amount = total
        self.save()


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def subtotal(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
