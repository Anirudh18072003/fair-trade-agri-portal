from rest_framework import viewsets, permissions
from .models import Produce
from .serializers import ProduceSerializer
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

class ProduceViewSet(viewsets.ModelViewSet):
    queryset = Produce.objects.filter(is_active=True, is_approved=True).select_related('farmer__user')
    serializer_class = ProduceSerializer

    def perform_create(self, serializer):
        if not hasattr(self.request.user, 'farmer_profile'):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Farmer profile not found.")
        farmer_profile = self.request.user.farmer_profile
        serializer.save(farmer=farmer_profile, is_approved=False)  # New produce needs admin approval

    def get_permissions(self):
        if self.action in ['create','update','partial_update','destroy']:
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]


@login_required
def buyer_dashboard(request):
    # Show only active and approved produce
    produces = Produce.objects.filter(is_active=True, is_approved=True, quantity_kg__gt=0).select_related('farmer__user', 'farmer')

    # Filtering - focus on produce name search
    search_query = request.GET.get('search', '')

    if search_query:
        produces = produces.filter(name__icontains=search_query)

    # Group produces by farmer
    farmers_with_produces = {}
    for produce in produces:
        farmer = produce.farmer
        if farmer not in farmers_with_produces:
            farmers_with_produces[farmer] = []
        farmers_with_produces[farmer].append(produce)

    # Get market prices for comparison
    from market.models import MarketPrice
    market_prices = MarketPrice.objects.order_by('-date')[:10]

    return render(request, 'produce/buyer_dashboard.html', {
        'farmers_with_produces': farmers_with_produces,
        'market_prices': market_prices,
        'search_query': search_query,
        'no_results': search_query and not produces.exists(),
    })

@login_required
def farmer_dashboard(request):
    if not request.user.is_farmer:
        return redirect('home')
    # Check if farmer profile exists
    if not hasattr(request.user, 'farmer_profile'):
        messages.error(request, "Farmer profile not found. Please contact support.")
        return redirect('home')
    # List the farmer's produce
    produces = request.user.farmer_profile.produces.all().order_by('-created_at')
    
    # Calculate statistics
    total_products = produces.count()
    approved_products = produces.filter(is_approved=True).count()
    
    # Get order statistics
    from orders.models import Order
    orders_received = Order.objects.filter(produce__farmer=request.user.farmer_profile).count()
    
    # Calculate total earnings from completed orders
    from django.db.models import Sum
    total_earnings = Order.objects.filter(
        produce__farmer=request.user.farmer_profile,
        status='COMPLETED'
    ).aggregate(
        total=Sum('total_price')
    )['total'] or 0
    
    # Get market prices for reference
    from market.models import MarketPrice
    market_prices = MarketPrice.objects.order_by('-date')[:10]
    
    return render(request, 'produce/farmer_dashboard.html', {
        'produces': produces,
        'market_prices': market_prices,
        'total_products': total_products,
        'approved_products': approved_products,
        'orders_received': orders_received,
        'total_earnings': total_earnings,
    })

@login_required
def produce_detail(request, produce_id):
    produce = get_object_or_404(Produce, id=produce_id, is_active=True, is_approved=True)
    return render(request, 'produce/produce_detail.html', {'produce': produce})

@login_required
def add_produce(request):
    if not request.user.is_farmer:
        return redirect('home')
    # Check if farmer profile exists
    if not hasattr(request.user, 'farmer_profile'):
        messages.error(request, "Farmer profile not found. Please contact support.")
        return redirect('home')

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '')
        image = request.FILES.get('image')
        is_active = request.POST.get('is_active') == 'on'
        
        # Validate and convert numeric fields
        try:
            quantity_kg = float(request.POST.get('quantity_kg', 0))
            price_per_kg = float(request.POST.get('price_per_kg', 0))
        except (ValueError, TypeError):
            messages.error(request, "Invalid numeric values. Please enter valid numbers.")
            return render(request, 'produce/add_produce.html')

        if quantity_kg <= 0:
            messages.error(request, "Quantity must be positive")
            return render(request, 'produce/add_produce.html')
        
        if price_per_kg <= 0:
            messages.error(request, "Price must be positive")
            return render(request, 'produce/add_produce.html')
        
        if not name or not name.strip():
            messages.error(request, "Produce name is required")
            return render(request, 'produce/add_produce.html')

        produce = Produce.objects.create(
            farmer=request.user.farmer_profile,
            name=name,
            quantity_kg=quantity_kg,
            price_per_kg=price_per_kg,
            description=description,
            image=image,
            is_active=is_active,
            is_approved=False  # Requires admin approval
        )
        messages.success(request, "Produce added successfully! It will be visible after admin approval.")
        return redirect('farmer_dashboard')

    return render(request, 'produce/add_produce.html')
