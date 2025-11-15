from rest_framework import generics, permissions
from .serializers import RegisterSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


def user_login(request):
    if request.user.is_authenticated:
        # If already logged in, redirect based on role
        if request.user.is_buyer:
            return redirect('buyer_dashboard')
        elif request.user.is_farmer:
            return redirect('farmer_dashboard')
        else:
            return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            # Redirect based on user type (buyers get priority if both roles)
            if user.is_buyer:
                return redirect('buyer_dashboard')
            elif user.is_farmer:
                return redirect('farmer_dashboard')
            else:
                return redirect('home')
        else:
            messages.error(request, "Invalid username or password")
    return render(request, 'users/login.html')

def user_logout(request):
    logout(request)
    return redirect('home')

def user_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email', '')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        is_farmer = request.POST.get('is_farmer') == 'on'
        is_buyer = request.POST.get('is_buyer') == 'on'

        if password != password_confirm:
            messages.error(request, "Passwords do not match")
            return render(request, 'users/register.html')

        if not is_farmer and not is_buyer:
            messages.error(request, "Please select at least one role (Farmer or Buyer)")
            return render(request, 'users/register.html')

        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return render(request, 'users/register.html')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_farmer=is_farmer,
            is_buyer=is_buyer
        )

        if is_farmer:
            from .models import FarmerProfile
            location = request.POST.get('location', '')
            contact_number = request.POST.get('contact_number', '')
            FarmerProfile.objects.create(
                user=user,
                location=location,
                contact_number=contact_number
            )

        if is_buyer:
            from .models import BuyerProfile
            business_name = request.POST.get('business_name', '')
            business_type = request.POST.get('business_type', 'RETAILER')
            location = request.POST.get('buyer_location', '')
            contact_number = request.POST.get('buyer_contact_number', '')
            BuyerProfile.objects.create(
                user=user,
                business_name=business_name,
                business_type=business_type,
                location=location,
                contact_number=contact_number
            )

        messages.success(request, "Registration successful! Please login.")
        return redirect('login')

    return render(request, 'users/register.html')



