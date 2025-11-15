from django.db import models

class MarketPrice(models.Model):
    crop = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100, blank=True, db_index=True)
    mandi = models.CharField(max_length=150, blank=True)
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(db_index=True)
    min_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    max_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    modal_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    arrivals = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Arrivals in quintals")

    class Meta:
        ordering = ['-date', 'crop', 'state']
        indexes = [
            models.Index(fields=['crop', 'state', 'date']),
            models.Index(fields=['date', 'crop']),
        ]

    def __str__(self):
        return f'{self.crop} - {self.state} - {self.mandi} ({self.date})'
