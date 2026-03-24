from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum, Count
from django.conf import settings
from accounts.decorators import admin_required
import json


@login_required
def dashboard(request):
    user = request.user
    if user.role == 'cashier':
        return redirect('sale_pos')

    from products.models import Product, ProductLot
    from sales.models import Sale
    from orders.models import Order

    today = timezone.now()
    days_alert = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)
    limit_date = today.date() + timezone.timedelta(days=days_alert)
    critical_threshold = getattr(settings, 'CRITICAL_STOCK_THRESHOLD', 10)

    total_products = Product.objects.filter(is_active=True).count()

    month_sales = Sale.objects.filter(date__month=today.month, date__year=today.year)
    revenue = month_sales.aggregate(t=Sum('total_amount'))['t'] or 0

    month_orders = Order.objects.filter(date__month=today.month, date__year=today.year).count()

    products = Product.objects.filter(is_active=True).prefetch_related('lots')
    alert_count = 0
    for p in products:
        qty = p.total_quantity()
        if qty <= critical_threshold or p.has_expired_lots() or p.has_near_expiry_lots():
            alert_count += 1

    recent_sales = Sale.objects.select_related('user').prefetch_related('lines')[:8]

    # Chart data: last 6 months sales
    chart_labels = []
    chart_data = []
    for i in range(5, -1, -1):
        d = today - timezone.timedelta(days=30 * i)
        label = d.strftime('%b %Y')
        month_total = Sale.objects.filter(
            date__month=d.month, date__year=d.year
        ).aggregate(t=Sum('total_amount'))['t'] or 0
        chart_labels.append(label)
        chart_data.append(float(month_total))

    context = {
        'total_products': total_products,
        'revenue': revenue,
        'month_orders': month_orders,
        'alert_count': alert_count,
        'recent_sales': recent_sales,
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def statistics(request):
    user = request.user
    if user.role not in ['admin']:
        from django.contrib import messages
        messages.error(request, "Accès refusé.")
        return redirect('dashboard')

    from sales.models import Sale, SaleLine
    from products.models import Product

    today = timezone.now()

    # Monthly revenue last 12 months
    monthly_labels = []
    monthly_revenue = []
    for i in range(11, -1, -1):
        d = today - timezone.timedelta(days=30 * i)
        label = d.strftime('%b %Y')
        total = Sale.objects.filter(
            date__month=d.month, date__year=d.year
        ).aggregate(t=Sum('total_amount'))['t'] or 0
        monthly_labels.append(label)
        monthly_revenue.append(float(total))

    # Weekly last 8 weeks
    weekly_labels = []
    weekly_data = []
    for i in range(7, -1, -1):
        week_start = today - timezone.timedelta(weeks=i + 1)
        week_end = today - timezone.timedelta(weeks=i)
        total = Sale.objects.filter(date__gte=week_start, date__lt=week_end).aggregate(t=Sum('total_amount'))['t'] or 0
        weekly_labels.append(f"S-{i}")
        weekly_data.append(float(total))

    # Top 10 products
    from django.db.models import F
    top_products = SaleLine.objects.values('product__name').annotate(
        total_qty=Sum('quantity'),
        total_revenue=Sum('price')
    ).order_by('-total_qty')[:10]

    top_labels = [p['product__name'] for p in top_products]
    top_qty = [p['total_qty'] for p in top_products]
    top_revenue = [float(p['total_revenue'] or 0) for p in top_products]

    context = {
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_revenue': json.dumps(monthly_revenue),
        'weekly_labels': json.dumps(weekly_labels),
        'weekly_data': json.dumps(weekly_data),
        'top_labels': json.dumps(top_labels),
        'top_qty': json.dumps(top_qty),
        'top_revenue': json.dumps(top_revenue),
    }
    return render(request, 'core/statistics.html', context)


@login_required
@admin_required
def settings_view(request):
    from django.conf import settings as django_settings
    if request.method == 'POST':
        # In a real app, you'd save to DB. Here we show the concept.
        from django.contrib import messages as msg
        msg.success(request, 'Paramètres mis à jour (rechargez le serveur pour appliquer).')
        return redirect('settings_view')

    context = {
        'expiration_days': getattr(django_settings, 'EXPIRATION_ALERT_DAYS', 30),
        'critical_threshold': getattr(django_settings, 'CRITICAL_STOCK_THRESHOLD', 10),
        'insufficient_threshold': getattr(django_settings, 'INSUFFICIENT_STOCK_THRESHOLD', 5),
        'currency': getattr(django_settings, 'CURRENCY', 'FCFA'),
    }
    return render(request, 'core/settings.html', context)
