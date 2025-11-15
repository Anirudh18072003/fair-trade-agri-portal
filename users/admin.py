from django.contrib import admin
from .models import User, FarmerProfile, BuyerProfile
from django.contrib.auth.admin import UserAdmin

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'is_farmer', 'is_buyer', 'is_staff', 'date_joined')
    list_filter = ('is_farmer', 'is_buyer', 'is_staff', 'is_superuser')

@admin.register(FarmerProfile)
class FarmerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'location', 'contact_number', 'verified', 'get_produce_count')
    list_filter = ('verified', 'location')
    search_fields = ('user__username', 'location', 'contact_number')
    actions = ['verify_farmers', 'unverify_farmers']
    
    def get_produce_count(self, obj):
        return obj.produces.count()
    get_produce_count.short_description = 'Produces'
    
    def verify_farmers(self, request, queryset):
        queryset.update(verified=True)
        self.message_user(request, f"{queryset.count()} farmers verified.")
    verify_farmers.short_description = "Verify selected farmers"
    
    def unverify_farmers(self, request, queryset):
        queryset.update(verified=False)
        self.message_user(request, f"{queryset.count()} farmers unverified.")
    unverify_farmers.short_description = "Unverify selected farmers"

@admin.register(BuyerProfile)
class BuyerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'business_name', 'business_type', 'location', 'contact_number')
    list_filter = ('business_type', 'location')
    search_fields = ('user__username', 'business_name', 'location')
