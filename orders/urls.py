from django.urls import path
from . import views

urlpatterns = [
    path('', views.order_list, name='order_list'),
    path('create/', views.order_create, name='order_create'),
    path('<int:pk>/', views.order_detail, name='order_detail'),
    path('<int:pk>/status/', views.order_update_status, name='order_update_status'),
    path('<int:pk>/lines/add/', views.order_add_line, name='order_add_line'),
    path('<int:pk>/lines/<int:line_pk>/remove/', views.order_remove_line, name='order_remove_line'),
]
