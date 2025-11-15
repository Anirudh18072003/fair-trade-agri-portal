from rest_framework import viewsets, permissions
from .models import Order
from .serializers import OrderSerializer
from django.shortcuts import render, get_object_or_404, redirect
from produce.models import Produce
from django.contrib.auth.decorators import login_required
from django.contrib import messages

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_farmer:
            if hasattr(user, 'farmer_profile'):
                return Order.objects.filter(produce__farmer=user.farmer_profile)
            return Order.objects.none()
        return Order.objects.filter(buyer=user)

    def perform_update(self, serializer):
        # allow farmer to update status; on COMPLETED decrement produce qty
        prev = serializer.instance
        order = serializer.save()
        if order.status == 'COMPLETED' and prev.status != 'COMPLETED':
            produce = order.produce
            produce.quantity_kg = max(0, produce.quantity_kg - order.quantity_kg)
            produce.save()



@login_required
def place_order(request, produce_id):
    produce = get_object_or_404(Produce, id=produce_id, is_active=True, is_approved=True)

    # Prevent farmers from ordering their own produce
    if request.user.is_farmer and hasattr(request.user, 'farmer_profile') and produce.farmer == request.user.farmer_profile:
        messages.error(request, "You cannot place an order for your own produce.")
        return redirect('buyer_dashboard')

    if request.method == 'POST':
        try:
            quantity = float(request.POST.get('quantity_kg', 0))
        except (ValueError, TypeError):
            error = "Invalid quantity. Please enter a valid number."
            return render(request, 'orders/place_order.html', {'produce': produce, 'error': error})
        
        if quantity <= 0:
            error = "Quantity must be positive."
            return render(request, 'orders/place_order.html', {'produce': produce, 'error': error})
        if quantity > produce.quantity_kg:
            error = "Quantity exceeds available stock."
            return render(request, 'orders/place_order.html', {'produce': produce, 'error': error})

        # Create order (total_price will be calculated automatically)
        # Stock will be reduced only when order status is changed to COMPLETED by farmer
        order = Order.objects.create(
            buyer=request.user,
            produce=produce,
            quantity_kg=quantity,
            status='PENDING'
        )
        messages.success(request, "Order placed successfully! Waiting for farmer approval.")
        return redirect('order_success', order_id=order.id)

    return render(request, 'orders/place_order.html', {'produce': produce})



@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    return render(request, 'orders/order_success.html', {'order': order})

@login_required
def farmer_orders(request):
    """View orders for farmer's produce"""
    if not request.user.is_farmer:
        return redirect('home')
    # Check if farmer profile exists
    if not hasattr(request.user, 'farmer_profile'):
        messages.error(request, "Farmer profile not found. Please contact support.")
        return redirect('home')
    orders = Order.objects.filter(produce__farmer=request.user.farmer_profile).order_by('-created_at')
    
    # Calculate statistics
    pending_count = orders.filter(status='PENDING').count()
    accepted_count = orders.filter(status='ACCEPTED').count()
    completed_count = orders.filter(status='COMPLETED').count()
    
    # Calculate total earnings from completed orders
    from django.db.models import Sum
    total_earnings = orders.filter(status='COMPLETED').aggregate(
        total=Sum('total_price')
    )['total'] or 0
    
    return render(request, 'orders/farmer_orders.html', {
        'orders': orders,
        'pending_count': pending_count,
        'accepted_count': accepted_count,
        'completed_count': completed_count,
        'total_earnings': total_earnings,
    })

@login_required
def update_order_status(request, order_id):
    """Farmer can update order status"""
    if not request.user.is_farmer:
        return redirect('home')
    # Check if farmer profile exists
    if not hasattr(request.user, 'farmer_profile'):
        messages.error(request, "Farmer profile not found. Please contact support.")
        return redirect('home')
    
    order = get_object_or_404(Order, id=order_id, produce__farmer=request.user.farmer_profile)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ['ACCEPTED', 'REJECTED', 'COMPLETED']:
            old_status = order.status
            order.status = new_status
            order.save()
            
            # If status changed to COMPLETED, reduce stock
            if new_status == 'COMPLETED' and old_status != 'COMPLETED':
                produce = order.produce
                produce.quantity_kg = max(0, produce.quantity_kg - order.quantity_kg)
                produce.save()
                messages.success(request, f"Order #{order.id} marked as completed. Stock updated.")
            else:
                messages.success(request, f"Order #{order.id} status updated to {new_status}.")
        else:
            messages.error(request, "Invalid status")
    
    return redirect('farmer_orders')

@login_required
def buyer_orders(request):
    """View orders placed by buyer"""
    orders = Order.objects.filter(buyer=request.user).order_by('-created_at')
    
    # Calculate statistics
    pending_count = orders.filter(status='PENDING').count()
    accepted_count = orders.filter(status='ACCEPTED').count()
    completed_count = orders.filter(status='COMPLETED').count()
    
    # Calculate total spent from completed orders
    from django.db.models import Sum
    total_spent = orders.filter(status='COMPLETED').aggregate(
        total=Sum('total_price')
    )['total'] or 0
    
    return render(request, 'orders/buyer_orders.html', {
        'orders': orders,
        'pending_count': pending_count,
        'accepted_count': accepted_count,
        'completed_count': completed_count,
        'total_spent': total_spent,
    })