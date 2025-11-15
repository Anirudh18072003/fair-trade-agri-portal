from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('produce/', views.manage_produce, name='admin_manage_produce'),
    path('produce/<int:produce_id>/approve/', views.approve_produce, name='admin_approve_produce'),
    path('produce/<int:produce_id>/reject/', views.reject_produce, name='admin_reject_produce'),
    path('produce/<int:produce_id>/toggle-active/', views.toggle_produce_active, name='admin_toggle_produce_active'),
    path('users/', views.manage_users, name='admin_manage_users'),
    path('users/<int:user_id>/', views.user_detail, name='admin_user_detail'),
    path('users/<int:user_id>/toggle-active/', views.toggle_user_active, name='admin_toggle_user_active'),
    path('farmers/<int:farmer_id>/verify/', views.verify_farmer, name='admin_verify_farmer'),
    path('farmers/<int:farmer_id>/unverify/', views.unverify_farmer, name='admin_unverify_farmer'),
    path('orders/', views.manage_orders, name='admin_manage_orders'),
    path('orders/<int:order_id>/', views.order_detail, name='admin_order_detail'),
    path('market-prices/', views.manage_market_prices, name='admin_manage_market_prices'),
    path('market-prices/<int:price_id>/delete/', views.delete_market_price, name='admin_delete_market_price'),
]

