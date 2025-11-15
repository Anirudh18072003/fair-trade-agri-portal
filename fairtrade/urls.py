from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from users import views as user_views
from users.views import RegisterView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    # Web pages
    path('', include('core_urls')),
    path('login/', user_views.user_login, name='login'),
    path('register/', user_views.user_register, name='register'),
    path('logout/', user_views.user_logout, name='logout'),
    path('produce/', include('produce.urls')),
    path('orders/', include('orders.urls')),
    # API endpoints
    path('api/auth/register/', RegisterView.as_view(), name='api_register'),
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/', include('produce.urls')),  # API produce endpoints
    path('api/', include('orders.urls')),  # API order endpoints
    path('api/market/', include('market.urls')),
    path('market/', include('market.urls')),  # Web pages for market prices
    path('admin-dashboard/', include('admin_dashboard.urls')),  # Admin dashboard
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
