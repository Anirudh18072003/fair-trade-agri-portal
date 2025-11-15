from django.db import models
from django.contrib.auth import get_user_model
from produce.models import Produce
from decimal import Decimal

User = get_user_model()

class Order(models.Model):
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    produce = models.ForeignKey(Produce, on_delete=models.CASCADE)
    quantity_kg = models.FloatField()
    total_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    STATUS_CHOICES = [
        ('PENDING','Pending'),
        ('ACCEPTED','Accepted'),
        ('REJECTED','Rejected'),
        ('COMPLETED','Completed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.produce and self.quantity_kg is not None:
            self.total_price = Decimal(self.quantity_kg) * self.produce.price_per_kg
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order #{self.id} by {self.buyer.username}"
