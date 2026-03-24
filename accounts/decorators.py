from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'admin':
            messages.error(request, "Accès refusé. Droits administrateur requis.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def cashier_or_admin(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role not in ['admin', 'cashier']:
            messages.error(request, "Accès refusé.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper


def stock_or_admin(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role not in ['admin', 'stock_manager']:
            messages.error(request, "Accès refusé.")
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper
