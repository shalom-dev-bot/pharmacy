from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('cashier', 'Caissier'),
        ('stock_manager', 'Gestionnaire de Stock'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='cashier')
    phone = models.CharField(max_length=20, blank=True)

    def is_admin(self):
        return self.role == 'admin'

    def is_cashier(self):
        return self.role == 'cashier'

    def is_stock_manager(self):
        return self.role == 'stock_manager'

    def get_role_display_color(self):
        colors = {
            'admin': 'bg-emerald-100 text-emerald-800',
            'cashier': 'bg-blue-100 text-blue-800',
            'stock_manager': 'bg-orange-100 text-orange-800',
        }
        return colors.get(self.role, 'bg-gray-100 text-gray-800')

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
