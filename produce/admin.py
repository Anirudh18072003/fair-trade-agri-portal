from django.contrib import admin
from .models import Produce
from django.contrib import messages

@admin.register(Produce)
class ProduceAdmin(admin.ModelAdmin):
    list_display = ('name', 'farmer', 'quantity_kg', 'price_per_kg', 'is_active', 'is_approved', 'created_at')
    list_filter = ('is_active', 'is_approved', 'created_at', 'farmer__verified')
    search_fields = ('name', 'farmer__user__username', 'farmer__location')
    readonly_fields = ('created_at',)
    actions = ['approve_produce', 'reject_produce', 'activate_produce', 'deactivate_produce']
    
    def approve_produce(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f"{queryset.count()} produce items approved.", messages.SUCCESS)
    approve_produce.short_description = "Approve selected produce"
    
    def reject_produce(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f"{queryset.count()} produce items rejected.", messages.SUCCESS)
    reject_produce.short_description = "Reject selected produce"
    
    def activate_produce(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"{queryset.count()} produce items activated.", messages.SUCCESS)
    activate_produce.short_description = "Activate selected produce"
    
    def deactivate_produce(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} produce items deactivated.", messages.SUCCESS)
    deactivate_produce.short_description = "Deactivate selected produce"
