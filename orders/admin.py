from django.contrib import admin
from .models import Order

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    readonly_fields = ('total_price', 'created_at')  # make total_price and created_at read-only
    list_display = ('id', 'buyer', 'produce', 'farmer', 'quantity_kg', 'total_price', 'status', 'created_at')
    list_filter = ('status', 'created_at', 'produce__farmer__verified')
    search_fields = ('buyer__username', 'produce__name', 'produce__farmer__user__username')
    date_hierarchy = 'created_at'
    
    def farmer(self, obj):
        return obj.produce.farmer.user.username
    farmer.short_description = 'Farmer'
    
    fieldsets = (
        ('Order Information', {
            'fields': ('buyer', 'produce', 'quantity_kg', 'total_price', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at',)
        }),
    )
