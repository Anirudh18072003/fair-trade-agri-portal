from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    is_farmer = models.BooleanField(default=False)
    is_buyer = models.BooleanField(default=False)

class FarmerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='farmer_profile')
    location = models.CharField(max_length=150, blank=True)
    contact_number = models.CharField(max_length=20, blank=True)
    verified = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.user.username} ({self.location})'

class BuyerProfile(models.Model):
    BUSINESS_TYPE_CHOICES = [
        ('RETAILER', 'Retailer'),
        ('WHOLESALER', 'Wholesaler'),
        ('RESTAURANT', 'Restaurant'),
        ('EXPORTER', 'Exporter'),
        ('OTHER', 'Other'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='buyer_profile')
    business_name = models.CharField(max_length=200, blank=True)
    business_type = models.CharField(max_length=20, choices=BUSINESS_TYPE_CHOICES, default='RETAILER')
    location = models.CharField(max_length=150, blank=True)
    contact_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f'{self.user.username} - {self.get_business_type_display()}'
