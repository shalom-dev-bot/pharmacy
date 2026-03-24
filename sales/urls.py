from django.urls import path
from . import views

urlpatterns = [
    path('', views.sale_pos, name='sale_pos'),
    path('validate/', views.validate_sale, name='validate_sale'),
    path('history/', views.sale_list, name='sale_list'),
    path('<int:pk>/receipt/', views.sale_receipt, name='sale_receipt'),
    path('<int:pk>/receipt/pdf/', views.sale_receipt_pdf, name='sale_receipt_pdf'),
    path('api/products/', views.product_search_api, name='product_search_api'),
]
