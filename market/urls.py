from django.urls import path
from . import views
urlpatterns = [
    path('prices/', views.market_prices, name='market_prices'),
    path('prices/api/', views.market_prices_api, name='market_prices_api'),
    path('prices/fetch/', views.fetch_market_prices, name='fetch_market_prices'),
]
