from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.conf import settings
from sales.models import Sale, SaleLine
from products.models import Product, ProductLot
from orders.models import Order
from accounts.decorators import stock_or_admin
import io


@login_required
@stock_or_admin
def report_dashboard(request):
    return render(request, 'reports/report_dashboard.html')


@login_required
@stock_or_admin
def report_sales(request):
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    generate = request.GET.get('generate', '')

    sales = Sale.objects.all()
    if date_from:
        sales = sales.filter(date__date__gte=date_from)
    if date_to:
        sales = sales.filter(date__date__lte=date_to)

    total = sales.aggregate(t=Sum('total_amount'))['t'] or 0
    context = {'sales': sales, 'total': total, 'date_from': date_from, 'date_to': date_to}

    if generate == 'pdf':
        return generate_sales_pdf(sales, total, date_from, date_to)

    return render(request, 'reports/report_sales.html', context)


@login_required
@stock_or_admin
def report_stock(request):
    generate = request.GET.get('generate', '')
    products = Product.objects.filter(is_active=True).prefetch_related('lots').select_related('category')
    products_data = []
    for p in products:
        qty = p.total_quantity()
        status_code, status_label, status_class = p.get_stock_status()
        products_data.append({
            'product': p, 'qty': qty, 'status_label': status_label, 'status_class': status_class,
            'expired': p.has_expired_lots(), 'near_expiry': p.has_near_expiry_lots(),
        })

    if generate == 'pdf':
        return generate_stock_pdf(products_data)

    return render(request, 'reports/report_stock.html', {'products_data': products_data})


@login_required
@stock_or_admin
def report_orders(request):
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    generate = request.GET.get('generate', '')
    orders = Order.objects.select_related('supplier').all()
    if date_from:
        orders = orders.filter(date__date__gte=date_from)
    if date_to:
        orders = orders.filter(date__date__lte=date_to)

    total = orders.aggregate(t=Sum('total_amount'))['t'] or 0
    context = {'orders': orders, 'total': total, 'date_from': date_from, 'date_to': date_to}

    if generate == 'pdf':
        return generate_orders_pdf(orders, total, date_from, date_to)

    return render(request, 'reports/report_orders.html', context)


def generate_sales_pdf(sales, total, date_from, date_to):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("RAPPORT DES VENTES", styles['Title']))
    aujourd_hui = "aujourd'hui"
    period = f"{date_from or 'debut'} au {date_to or aujourd_hui}"
    story.append(Paragraph(f"Période: {period}", styles['Normal']))
    story.append(Spacer(1, 12))

    data = [['#', 'Date', 'Caissier', 'Montant']]
    for sale in sales:
        data.append([
            str(sale.pk),
            sale.date.strftime('%d/%m/%Y %H:%M'),
            sale.user.get_full_name() or sale.user.username,
            f"{sale.total_amount} FCFA"
        ])
    data.append(['', '', 'TOTAL', f"{total} FCFA"])

    table = Table(data, colWidths=[40, 140, 150, 120])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#065f46')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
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
    response['Content-Disposition'] = 'attachment; filename="rapport_ventes.pdf"'
    return response


def generate_stock_pdf(products_data):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("RAPPORT DE STOCK", styles['Title']))
    story.append(Paragraph(f"Date: {timezone.now().strftime('%d/%m/%Y %H:%M')}", styles['Normal']))
    story.append(Spacer(1, 12))

    data = [['Produit', 'Catégorie', 'Stock', 'Statut', 'Périmé', 'Proche exp.']]
    for pd in products_data:
        data.append([
            pd['product'].name,
            str(pd['product'].category or '-'),
            str(pd['qty']),
            pd['status_label'],
            '⚠️ Oui' if pd['expired'] else 'Non',
            '⚠️ Oui' if pd['near_expiry'] else 'Non',
        ])

    table = Table(data, colWidths=[160, 100, 60, 80, 70, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#065f46')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0fdf4')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d1d5db')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="rapport_stock.pdf"'
    return response


def generate_orders_pdf(orders, total, date_from, date_to):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("RAPPORT DES COMMANDES", styles['Title']))
    story.append(Spacer(1, 12))

    data = [['#', 'Fournisseur', 'Statut', 'Total', 'Date']]
    for order in orders:
        data.append([
            str(order.pk),
            order.supplier.name,
            order.get_status_display(),
            f"{order.total_amount} FCFA",
            order.date.strftime('%d/%m/%Y'),
        ])
    data.append(['', '', 'TOTAL', f"{total} FCFA", ''])

    table = Table(data, colWidths=[40, 160, 90, 100, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#065f46')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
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
    response['Content-Disposition'] = 'attachment; filename="rapport_commandes.pdf"'
    return response
