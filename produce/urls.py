from rest_framework.routers import DefaultRouter
from .views import ProduceViewSet
from django.urls import path, include
from . import views

router = DefaultRouter()
router.register(r'produce', ProduceViewSet, basename='produce')

urlpatterns = [
    path('', include(router.urls)),
    path('buyer-dashboard/', views.buyer_dashboard, name='buyer_dashboard'),
    path('farmer-dashboard/', views.farmer_dashboard, name='farmer_dashboard'),
    path('add-produce/', views.add_produce, name='add_produce'),
    path('produce/<int:produce_id>/', views.produce_detail, name='produce_detail'),
]
