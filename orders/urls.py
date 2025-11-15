from rest_framework.routers import DefaultRouter
from .views import OrderViewSet
from django.urls import path, include
from . import views

router = DefaultRouter()
router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('place-order/<int:produce_id>/', views.place_order, name='place_order'),
    path('success/<int:order_id>/', views.order_success, name='order_success'),
    path('farmer-orders/', views.farmer_orders, name='farmer_orders'),
    path('buyer-orders/', views.buyer_orders, name='buyer_orders'),
    path('update-order-status/<int:order_id>/', views.update_order_status, name='update_order_status'),
]
