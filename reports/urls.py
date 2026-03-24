from django.urls import path
from . import views

urlpatterns = [
    path('', views.report_dashboard, name='report_dashboard'),
    path('sales/', views.report_sales, name='report_sales'),
    path('stock/', views.report_stock, name='report_stock'),
    path('orders/', views.report_orders, name='report_orders'),
]
