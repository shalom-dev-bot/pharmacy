from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.conf import settings
from products.models import Product, ProductLot


@login_required
def alert_list(request):
    filter_type = request.GET.get('filter', 'all')
    today = timezone.now().date()
    days_alert = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)
    limit_date = today + timezone.timedelta(days=days_alert)
    critical_threshold = getattr(settings, 'CRITICAL_STOCK_THRESHOLD', 10)
    insufficient_threshold = getattr(settings, 'INSUFFICIENT_STOCK_THRESHOLD', 5)

    alerts = []

    products = Product.objects.filter(is_active=True).prefetch_related('lots')

    for product in products:
        qty = product.total_quantity()

        # Expired lots
        expired_lots = product.lots.filter(expiration_date__lt=today, quantity__gt=0)
        for lot in expired_lots:
            if filter_type in ('all', 'expiry'):
                alerts.append({
                    'type': 'expired',
                    'label': 'Périmé',
                    'color': 'red',
                    'product': product,
                    'lot': lot,
                    'message': f"Lot #{lot.pk} périmé depuis le {lot.expiration_date.strftime('%d/%m/%Y')} ({abs(lot.days_until_expiry())} jours)"
                })

        # Near expiry lots
        near_lots = product.lots.filter(expiration_date__gte=today, expiration_date__lte=limit_date, quantity__gt=0)
        for lot in near_lots:
            if filter_type in ('all', 'expiry'):
                alerts.append({
                    'type': 'near_expiry',
                    'label': 'Proche expiration',
                    'color': 'orange',
                    'product': product,
                    'lot': lot,
                    'message': f"Lot #{lot.pk} expire le {lot.expiration_date.strftime('%d/%m/%Y')} (dans {lot.days_until_expiry()} jours)"
                })

        # Stock alerts
        if qty == 0:
            if filter_type in ('all', 'stock'):
                alerts.append({
                    'type': 'out_of_stock',
                    'label': 'Rupture',
                    'color': 'red',
                    'product': product,
                    'lot': None,
                    'message': f"Rupture totale de stock"
                })
        elif qty <= insufficient_threshold:
            if filter_type in ('all', 'insufficient'):
                alerts.append({
                    'type': 'insufficient',
                    'label': 'Insuffisant',
                    'color': 'red',
                    'product': product,
                    'lot': None,
                    'message': f"Stock très bas : {qty} unité(s) restante(s)"
                })
        elif qty <= critical_threshold:
            if filter_type in ('all', 'critical'):
                alerts.append({
                    'type': 'critical',
                    'label': 'Critique',
                    'color': 'orange',
                    'product': product,
                    'lot': None,
                    'message': f"Stock critique : {qty} unité(s) restante(s)"
                })

    # Sort: expired first, then near_expiry, then stock alerts
    type_order = {'expired': 0, 'out_of_stock': 1, 'insufficient': 2, 'near_expiry': 3, 'critical': 4}
    alerts.sort(key=lambda a: type_order.get(a['type'], 99))

    counts = {
        'all': len(alerts),
        'expiry': sum(1 for a in alerts if a['type'] in ('expired', 'near_expiry')),
        'critical': sum(1 for a in alerts if a['type'] == 'critical'),
        'insufficient': sum(1 for a in alerts if a['type'] in ('insufficient', 'out_of_stock')),
    }

    return render(request, 'alerts/alert_list.html', {
        'alerts': alerts,
        'filter_type': filter_type,
        'counts': counts,
    })
