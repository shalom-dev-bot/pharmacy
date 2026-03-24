from django.utils import timezone
from django.conf import settings


def global_context(request):
    if not request.user.is_authenticated:
        return {}

    try:
        from products.models import Product
        today = timezone.now().date()
        days_alert = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)
        limit_date = today + timezone.timedelta(days=days_alert)
        critical_threshold = getattr(settings, 'CRITICAL_STOCK_THRESHOLD', 10)
        insufficient_threshold = getattr(settings, 'INSUFFICIENT_STOCK_THRESHOLD', 5)

        alert_count = 0
        for p in Product.objects.filter(is_active=True).prefetch_related('lots'):
            qty = p.total_quantity()
            has_expired = p.lots.filter(expiration_date__lt=today, quantity__gt=0).exists()
            has_near = p.lots.filter(
                expiration_date__gte=today,
                expiration_date__lte=limit_date,
                quantity__gt=0
            ).exists()
            if has_expired or has_near or qty <= critical_threshold:
                alert_count += 1

        return {'global_alert_count': alert_count}
    except Exception:
        return {'global_alert_count': 0}
