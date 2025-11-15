from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import FarmerProfile

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('id','username','password','email','is_farmer','is_buyer')

    def create(self, validated_data):
        is_farmer = validated_data.pop('is_farmer', False)
        is_buyer = validated_data.pop('is_buyer', False)
        user = User(username=validated_data['username'], email=validated_data.get('email',''))
        user.is_farmer = is_farmer
        user.is_buyer = is_buyer
        user.set_password(validated_data['password'])
        user.save()
        if is_farmer:
            from .models import FarmerProfile
            FarmerProfile.objects.create(user=user)
        if is_buyer:
            from .models import BuyerProfile
            BuyerProfile.objects.create(user=user)
        return user
