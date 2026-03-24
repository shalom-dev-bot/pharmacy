from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.utils import timezone
from .models import Order, OrderLine
from .forms import OrderForm
from accounts.decorators import stock_or_admin


@login_required
@stock_or_admin
def order_list(request):
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    orders = Order.objects.select_related('supplier').prefetch_related('lines')

    if query:
        orders = orders.filter(Q(supplier__name__icontains=query) | Q(pk__icontains=query))
    if status_filter:
        orders = orders.filter(status=status_filter)

    now = timezone.now()
    month_orders = Order.objects.filter(date__month=now.month, date__year=now.year)
    stats = {
        'pending': Order.objects.filter(status='pending').count(),
        'month_count': month_orders.count(),
        'month_total': month_orders.aggregate(t=Sum('total_amount'))['t'] or 0,
    }
    return render(request, 'orders/order_list.html', {
        'orders': orders, 'stats': stats, 'query': query, 'status_filter': status_filter
    })


@login_required
@stock_or_admin
def order_create(request):
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save()
            messages.success(request, f'Commande #{order.pk} créée.')
            return redirect('order_detail', pk=order.pk)
    else:
        form = OrderForm()
    return render(request, 'orders/order_form.html', {'form': form, 'title': 'Nouvelle commande'})


@login_required
@stock_or_admin
def order_detail(request, pk):
    from products.models import Product
    order = get_object_or_404(Order, pk=pk)
    lines = order.lines.select_related('product').all()
    all_products = Product.objects.filter(is_active=True).order_by('name')
    return render(request, 'orders/order_detail.html', {
        'order': order,
        'lines': lines,
        'products_all': all_products,
    })


@login_required
@stock_or_admin
def order_update_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            old_status = order.status
            order.status = new_status
            order.save()
            if new_status == 'delivered' and old_status != 'delivered':
                import datetime
                today = timezone.now().date()
                for line in order.lines.all():
                    from products.models import ProductLot
                    ProductLot.objects.create(
                        product=line.product,
                        quantity=line.quantity,
                        expiration_date=today.replace(year=today.year + 2),
                        batch_number=f"CMD-{order.pk}"
                    )
                messages.success(request, 'Commande livrée — stock mis à jour automatiquement.')
            else:
                messages.success(request, f'Statut mis à jour : {order.get_status_display()}')
    return redirect('order_detail', pk=pk)


@login_required
@stock_or_admin
def order_add_line(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        quantity = int(request.POST.get('quantity', 1))
        price = float(request.POST.get('price', 0))
        from products.models import Product
        product = get_object_or_404(Product, pk=product_id)
        OrderLine.objects.create(order=order, product=product, quantity=quantity, price=price)
        order.recalculate_total()
        messages.success(request, f'{product.name} ajouté à la commande.')
    return redirect('order_detail', pk=pk)


@login_required
@stock_or_admin
def order_remove_line(request, pk, line_pk):
    order = get_object_or_404(Order, pk=pk)
    line = get_object_or_404(OrderLine, pk=line_pk, order=order)
    line.delete()
    order.recalculate_total()
    messages.success(request, 'Ligne supprimée.')
    return redirect('order_detail', pk=pk)
