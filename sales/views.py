from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db import transaction
from django.conf import settings
from django.db.models import Q
from .models import Sale, SaleLine
from products.models import Product, ProductLot
import json


@login_required
def sale_pos(request):
    """Point of sale - add products to cart and validate sale"""
    products = Product.objects.filter(is_active=True).prefetch_related('lots')
    return render(request, 'sales/pos.html', {'products': products})


@login_required
def validate_sale(request):
    if request.method != 'POST':
        return redirect('sale_pos')

    cart = json.loads(request.POST.get('cart', '[]'))
    if not cart:
        messages.error(request, 'Le panier est vide.')
        return redirect('sale_pos')

    errors = []
    warnings = []
    today = timezone.now().date()
    days_alert = getattr(settings, 'EXPIRATION_ALERT_DAYS', 30)

    # Validate each item
    for item in cart:
        product = get_object_or_404(Product, pk=item['product_id'])
        qty_needed = int(item['quantity'])

        # Check expired lots
        if product.has_expired_lots():
            available_lots = product.lots.filter(
                expiration_date__gte=today, quantity__gt=0
            )
            available_qty = sum(l.quantity for l in available_lots)
            if available_qty == 0:
                errors.append(f"❌ {product.name} : tous les lots sont périmés.")
                continue
        
        # Check stock
        total_qty = product.total_quantity()
        if total_qty == 0:
            errors.append(f"❌ {product.name} : rupture de stock.")
        elif total_qty < qty_needed:
            errors.append(f"❌ {product.name} : stock insuffisant ({total_qty} disponible, {qty_needed} demandé).")
        elif product.has_near_expiry_lots():
            warnings.append(f"⚠️ {product.name} : certains lots expirent bientôt.")

    if errors:
        for e in errors:
            messages.error(request, e)
        for w in warnings:
            messages.warning(request, w)
        return redirect('sale_pos')

    # Process sale
    with transaction.atomic():
        sale = Sale.objects.create(user=request.user)
        for item in cart:
            product = Product.objects.get(pk=item['product_id'])
            qty_needed = int(item['quantity'])

            # Deduct from lots FIFO (earliest expiry first)
            lots = product.lots.filter(
                expiration_date__gte=today, quantity__gt=0
            ).order_by('expiration_date')

            remaining = qty_needed
            for lot in lots:
                if remaining <= 0:
                    break
                deduct = min(lot.quantity, remaining)
                lot.quantity -= deduct
                lot.save()
                remaining -= deduct

            SaleLine.objects.create(
                sale=sale,
                product=product,
                quantity=qty_needed,
                price=item.get('price', product.price)
            )

        sale.recalculate_total()

    for w in warnings:
        messages.warning(request, w)
    messages.success(request, f'Vente #{sale.pk} validée avec succès !')
    return redirect('sale_receipt', pk=sale.pk)


@login_required
def sale_list(request):
    query = request.GET.get('q', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    sales = Sale.objects.select_related('user').prefetch_related('lines__product')

    if query:
        sales = sales.filter(Q(pk__icontains=query) | Q(user__username__icontains=query))
    if date_from:
        sales = sales.filter(date__date__gte=date_from)
    if date_to:
        sales = sales.filter(date__date__lte=date_to)

    return render(request, 'sales/sale_list.html', {
        'sales': sales, 'query': query, 'date_from': date_from, 'date_to': date_to
    })


@login_required
def sale_receipt(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    lines = sale.lines.select_related('product').all()
    return render(request, 'sales/receipt.html', {'sale': sale, 'lines': lines})


@login_required
def sale_receipt_pdf(request, pk):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    import io

    sale = get_object_or_404(Sale, pk=pk)
    lines = sale.lines.select_related('product').all()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("PHARMACIE - REÇU DE VENTE", styles['Title']))
    story.append(Paragraph(f"Vente #{sale.pk} | Date: {sale.date.strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    story.append(Paragraph(f"Caissier: {sale.user.get_full_name() or sale.user.username}", styles['Normal']))
    story.append(Spacer(1, 20))

    data = [['Produit', 'Qté', 'Prix Unit.', 'Sous-total']]
    for line in lines:
        data.append([line.product.name, str(line.quantity), f"{line.price} FCFA", f"{line.subtotal()} FCFA"])
    data.append(['', '', 'TOTAL', f"{sale.total_amount} FCFA"])

    table = Table(data, colWidths=[200, 50, 100, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#065f46')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f0fdf4')]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#d1fae5')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="recu_vente_{sale.pk}.pdf"'
    return response


@login_required
def product_search_api(request):
    """AJAX endpoint to search products for POS"""
    query = request.GET.get('q', '')
    products = Product.objects.filter(is_active=True, name__icontains=query)[:10]
    data = []
    for p in products:
        status_code, status_label, _ = p.get_stock_status()
        data.append({
            'id': p.pk,
            'name': p.name,
            'price': float(p.price),
            'stock': p.total_quantity(),
            'status': status_code,
            'expired': p.has_expired_lots(),
            'near_expiry': p.has_near_expiry_lots(),
            'barcode': p.barcode or '',
        })
    return JsonResponse({'products': data})
