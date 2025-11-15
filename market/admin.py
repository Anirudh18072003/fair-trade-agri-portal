from django.contrib import admin
from .models import MarketPrice

@admin.register(MarketPrice)
class MarketPriceAdmin(admin.ModelAdmin):
    list_display = ('crop', 'mandi', 'price_per_kg', 'date')
    list_filter = ('crop', 'date', 'mandi')
    search_fields = ('crop', 'mandi')
    date_hierarchy = 'date'
    ordering = ('-date', '-id')
