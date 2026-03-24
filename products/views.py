from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Product, ProductLot, Category, Supplier
from .forms import ProductForm, ProductLotForm, CategoryForm, SupplierForm
from accounts.decorators import stock_or_admin


@login_required
@stock_or_admin
def product_list(request):
    query = request.GET.get('q', '')
    category_id = request.GET.get('category', '')
    status_filter = request.GET.get('status', '')

    products = Product.objects.filter(is_active=True).prefetch_related('lots').select_related('category')

    if query:
        products = products.filter(Q(name__icontains=query) | Q(barcode__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)

    categories = Category.objects.all()

    products_data = []
    for p in products:
        status_code, status_label, status_class = p.get_stock_status()
        if status_filter and status_code != status_filter:
            continue
        products_data.append({
            'product': p,
            'qty': p.total_quantity(),
            'status_code': status_code,
            'status_label': status_label,
            'status_class': status_class,
            'expired': p.has_expired_lots(),
            'near_expiry': p.has_near_expiry_lots(),
        })

    context = {
        'products_data': products_data,
        'categories': categories,
        'query': query,
        'category_id': category_id,
        'status_filter': status_filter,
    }
    return render(request, 'products/product_list.html', context)


@login_required
@stock_or_admin
def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Produit créé avec succès.')
            return redirect('product_list')
    else:
        form = ProductForm()
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Ajouter un produit'})


@login_required
@stock_or_admin
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Produit mis à jour.')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    return render(request, 'products/product_form.html', {'form': form, 'title': 'Modifier produit', 'product': product})


@login_required
@stock_or_admin
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.is_active = False
        product.save()
        messages.success(request, 'Produit désactivé.')
        return redirect('product_list')
    return render(request, 'products/product_confirm_delete.html', {'product': product})


@login_required
@stock_or_admin
def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    lots = product.lots.all().order_by('expiration_date')
    return render(request, 'products/product_detail.html', {'product': product, 'lots': lots})


@login_required
@stock_or_admin
def lot_create(request, product_pk):
    product = get_object_or_404(Product, pk=product_pk)
    if request.method == 'POST':
        form = ProductLotForm(request.POST)
        if form.is_valid():
            lot = form.save(commit=False)
            lot.product = product
            lot.save()
            messages.success(request, f'Lot ajouté pour {product.name}.')
            return redirect('product_detail', pk=product_pk)
    else:
        form = ProductLotForm()
    return render(request, 'products/lot_form.html', {'form': form, 'product': product})


@login_required
@stock_or_admin
def category_list(request):
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {'categories': categories})


@login_required
@stock_or_admin
def category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Catégorie créée.')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(request, 'products/category_form.html', {'form': form})


@login_required
@stock_or_admin
def supplier_list(request):
    suppliers = Supplier.objects.all()
    return render(request, 'products/supplier_list.html', {'suppliers': suppliers})


@login_required
@stock_or_admin
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fournisseur créé.')
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'products/supplier_form.html', {'form': form})


@login_required
@stock_or_admin
def supplier_update(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fournisseur mis à jour.')
            return redirect('supplier_list')
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'products/supplier_form.html', {'form': form, 'supplier': supplier})
