from rest_framework import serializers
from .models import Produce

class ProduceSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source='farmer.user.username', read_only=True)
    farmer_location = serializers.CharField(source='farmer.location', read_only=True)
    class Meta:
        model = Produce
        fields = ['id','farmer','farmer_name','farmer_location','name','quantity_kg','price_per_kg','description','image','created_at','is_active','is_approved']
        read_only_fields = ['farmer','created_at','farmer_name','farmer_location','is_approved']
