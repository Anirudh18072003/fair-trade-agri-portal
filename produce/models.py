from django.db import models
from users.models import FarmerProfile

class Produce(models.Model):
    farmer = models.ForeignKey(FarmerProfile, on_delete=models.CASCADE, related_name='produces')
    name = models.CharField(max_length=100)
    quantity_kg = models.FloatField()
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='produce_images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)  # Admin approval required

    def __str__(self):
        return f'{self.name} - {self.farmer.user.username}'
