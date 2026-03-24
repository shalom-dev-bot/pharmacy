from django.db import models


class AlertLog(models.Model):
    ALERT_TYPES = [
        ('expired', 'Périmé'),
        ('near_expiry', 'Proche expiration'),
        ('critical', 'Stock critique'),
        ('insufficient', 'Stock insuffisant'),
        ('out_of_stock', 'Rupture de stock'),
    ]
    product_name = models.CharField(max_length=200)
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPES)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.alert_type} - {self.product_name}"
