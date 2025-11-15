from django.urls import path
from .views import RegisterView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import views

# Note: Web pages (login, register, logout) are now in main urls.py
# API endpoints are also in main urls.py under api/auth/
# This file is kept for backward compatibility but is not used
urlpatterns = []
