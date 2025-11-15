from rest_framework import serializers
from .models import Order
from produce.models import Produce

class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['buyer','total_price','status','created_at']

    def validate(self, data):
        produce = data.get('produce')
        qty = data.get('quantity_kg')
        if qty <= 0:
            raise serializers.ValidationError('Quantity must be positive.')
        if qty > produce.quantity_kg:
            raise serializers.ValidationError('Requested quantity exceeds available stock.')
        return data

    def create(self, validated_data):
        buyer = self.context['request'].user
        produce = validated_data['produce']
        qty = validated_data['quantity_kg']
        total = qty * produce.price_per_kg
        order = Order.objects.create(buyer=buyer, produce=produce, quantity_kg=qty, total_price=total)
        return order
