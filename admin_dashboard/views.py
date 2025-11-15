from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count, Sum, Q

from users.models import User, FarmerProfile, BuyerProfile
from produce.models import Produce
from orders.models import Order
from market.models import MarketPrice

def is_admin(user):
    """Check if user is admin (staff or superuser)"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
@user_passes_test(is_admin, login_url='home')
def admin_dashboard(request):
    """Main admin dashboard with statistics"""
    # User statistics
    total_users = User.objects.count()
    total_farmers = User.objects.filter(is_farmer=True).count()
    total_buyers = User.objects.filter(is_buyer=True).count()
    verified_farmers = FarmerProfile.objects.filter(verified=True).count()
    
    # Produce statistics
    total_produce = Produce.objects.count()
    pending_approval = Produce.objects.filter(is_approved=False).count()
    approved_produce = Produce.objects.filter(is_approved=True).count()
    active_produce = Produce.objects.filter(is_active=True, is_approved=True).count()
    
    # Order statistics
    total_orders = Order.objects.count()
    pending_orders = Order.objects.filter(status='PENDING').count()
    accepted_orders = Order.objects.filter(status='ACCEPTED').count()
    completed_orders = Order.objects.filter(status='COMPLETED').count()
    
    # Recent activity
    recent_orders = Order.objects.order_by('-created_at')[:10]
    recent_produce = Produce.objects.order_by('-created_at')[:10]
    recent_users = User.objects.order_by('-date_joined')[:10]
    
    # Orders by status (for chart)
    orders_by_status = Order.objects.values('status').annotate(count=Count('id'))
    
    context = {
        'total_users': total_users,
        'total_farmers': total_farmers,
        'total_buyers': total_buyers,
        'verified_farmers': verified_farmers,
        'total_produce': total_produce,
        'pending_approval': pending_approval,
        'approved_produce': approved_produce,
        'active_produce': active_produce,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'accepted_orders': accepted_orders,
        'completed_orders': completed_orders,
        'recent_orders': recent_orders,
        'recent_produce': recent_produce,
        'recent_users': recent_users,
        'orders_by_status': orders_by_status,
    }
    return render(request, 'admin_dashboard/dashboard.html', context)

@login_required
@user_passes_test(is_admin, login_url='home')
def manage_produce(request):
    """Manage all produce - approve/reject"""
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    produces = Produce.objects.select_related('farmer__user').all()
    
    if search_query:
        produces = produces.filter(
            Q(name__icontains=search_query) |
            Q(farmer__user__username__icontains=search_query)
        )
    
    if status_filter == 'pending':
        produces = produces.filter(is_approved=False)
    elif status_filter == 'approved':
        produces = produces.filter(is_approved=True)
    elif status_filter == 'active':
        produces = produces.filter(is_active=True, is_approved=True)
    elif status_filter == 'inactive':
        produces = produces.filter(is_active=False)
    
    produces = produces.order_by('-created_at')
    
    return render(request, 'admin_dashboard/manage_produce.html', {
        'produces': produces,
        'search_query': search_query,
        'status_filter': status_filter,
    })

@login_required
@user_passes_test(is_admin, login_url='home')
def approve_produce(request, produce_id):
    """Approve a produce item"""
    produce = get_object_or_404(Produce, id=produce_id)
    produce.is_approved = True
    produce.save()
    messages.success(request, f"Produce '{produce.name}' has been approved.")
    return redirect('admin_manage_produce')

@login_required
@user_passes_test(is_admin, login_url='home')
def reject_produce(request, produce_id):
    """Reject a produce item"""
    produce = get_object_or_404(Produce, id=produce_id)
    produce.is_approved = False
    produce.save()
    messages.success(request, f"Produce '{produce.name}' has been rejected.")
    return redirect('admin_manage_produce')

@login_required
@user_passes_test(is_admin, login_url='home')
def toggle_produce_active(request, produce_id):
    """Toggle produce active status"""
    produce = get_object_or_404(Produce, id=produce_id)
    produce.is_active = not produce.is_active
    produce.save()
    status = "activated" if produce.is_active else "deactivated"
    messages.success(request, f"Produce '{produce.name}' has been {status}.")
    return redirect('admin_manage_produce')

@login_required
@user_passes_test(is_admin, login_url='home')
def manage_users(request):
    """Manage all users"""
    search_query = request.GET.get('search', '')
    user_type = request.GET.get('type', '')
    
    users = User.objects.all()
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    if user_type == 'farmer':
        users = users.filter(is_farmer=True)
    elif user_type == 'buyer':
        users = users.filter(is_buyer=True)
    elif user_type == 'admin':
        users = users.filter(is_staff=True)
    
    users = users.order_by('-date_joined')
    
    return render(request, 'admin_dashboard/manage_users.html', {
        'users': users,
        'search_query': search_query,
        'user_type': user_type,
    })

@login_required
@user_passes_test(is_admin, login_url='home')
def user_detail(request, user_id):
    """View detailed user information"""
    user = get_object_or_404(User, id=user_id)
    
    farmer_profile = None
    buyer_profile = None
    if hasattr(user, 'farmer_profile'):
        farmer_profile = user.farmer_profile
    if hasattr(user, 'buyer_profile'):
        buyer_profile = user.buyer_profile
    
    # Get user's orders
    if user.is_buyer:
        user_orders = Order.objects.filter(buyer=user).order_by('-created_at')[:10]
    else:
        user_orders = []
    
    # Get farmer's produce
    if user.is_farmer and farmer_profile:
        user_produce = Produce.objects.filter(farmer=farmer_profile).order_by('-created_at')[:10]
        
        # Calculate farmer's earnings from completed orders
        farmer_earnings = Order.objects.filter(
            produce__farmer=farmer_profile,
            status='COMPLETED'
        ).aggregate(
            total=Sum('total_price')
        )['total'] or 0
        
        # Get order statistics for farmer
        farmer_total_orders = Order.objects.filter(produce__farmer=farmer_profile).count()
        farmer_completed_orders = Order.objects.filter(
            produce__farmer=farmer_profile,
            status='COMPLETED'
        ).count()
        farmer_pending_orders = Order.objects.filter(
            produce__farmer=farmer_profile,
            status='PENDING'
        ).count()
        farmer_accepted_orders = Order.objects.filter(
            produce__farmer=farmer_profile,
            status='ACCEPTED'
        ).count()
    else:
        user_produce = []
        farmer_earnings = 0
        farmer_total_orders = 0
        farmer_completed_orders = 0
        farmer_pending_orders = 0
        farmer_accepted_orders = 0
    
    return render(request, 'admin_dashboard/user_detail.html', {
        'user': user,
        'farmer_profile': farmer_profile,
        'buyer_profile': buyer_profile,
        'user_orders': user_orders,
        'user_produce': user_produce,
        'farmer_earnings': farmer_earnings,
        'farmer_total_orders': farmer_total_orders,
        'farmer_completed_orders': farmer_completed_orders,
        'farmer_pending_orders': farmer_pending_orders,
        'farmer_accepted_orders': farmer_accepted_orders,
    })

@login_required
@user_passes_test(is_admin, login_url='home')
def toggle_user_active(request, user_id):
    """Activate/deactivate a user"""
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect('admin_manage_users')
    
    user.is_active = not user.is_active
    user.save()
    status = "activated" if user.is_active else "deactivated"
    messages.success(request, f"User '{user.username}' has been {status}.")
    return redirect('admin_manage_users')

@login_required
@user_passes_test(is_admin, login_url='home')
def verify_farmer(request, farmer_id):
    """Verify a farmer"""
    farmer_profile = get_object_or_404(FarmerProfile, id=farmer_id)
    farmer_profile.verified = True
    farmer_profile.save()
    messages.success(request, f"Farmer '{farmer_profile.user.username}' has been verified.")
    return redirect('admin_user_detail', user_id=farmer_profile.user.id)

@login_required
@user_passes_test(is_admin, login_url='home')
def unverify_farmer(request, farmer_id):
    """Unverify a farmer"""
    farmer_profile = get_object_or_404(FarmerProfile, id=farmer_id)
    farmer_profile.verified = False
    farmer_profile.save()
    messages.success(request, f"Farmer '{farmer_profile.user.username}' has been unverified.")
    return redirect('admin_user_detail', user_id=farmer_profile.user.id)

@login_required
@user_passes_test(is_admin, login_url='home')
def manage_orders(request):
    """Manage all orders"""
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    orders = Order.objects.select_related('buyer', 'produce__farmer__user').all()
    
    if search_query:
        orders = orders.filter(
            Q(buyer__username__icontains=search_query) |
            Q(produce__name__icontains=search_query) |
            Q(produce__farmer__user__username__icontains=search_query)
        )
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    orders = orders.order_by('-created_at')
    
    return render(request, 'admin_dashboard/manage_orders.html', {
        'orders': orders,
        'search_query': search_query,
        'status_filter': status_filter,
    })

@login_required
@user_passes_test(is_admin, login_url='home')
def order_detail(request, order_id):
    """View detailed order information"""
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'admin_dashboard/order_detail.html', {'order': order})

@login_required
@user_passes_test(is_admin, login_url='home')
def manage_market_prices(request):
    """Manage market prices"""
    search_query = request.GET.get('search', '')
    date_filter = request.GET.get('date', '')
    
    prices = MarketPrice.objects.all()
    
    if search_query:
        prices = prices.filter(
            Q(crop__icontains=search_query) |
            Q(state__icontains=search_query) |
            Q(mandi__icontains=search_query)
        )
    
    if date_filter:
        try:
            from datetime import datetime
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            prices = prices.filter(date=filter_date)
        except:
            pass
    
    prices = prices.order_by('-date', '-id')[:100]
    
    return render(request, 'admin_dashboard/manage_market_prices.html', {
        'prices': prices,
        'search_query': search_query,
        'date_filter': date_filter,
    })

@login_required
@user_passes_test(is_admin, login_url='home')
def delete_market_price(request, price_id):
    """Delete a market price entry"""
    price = get_object_or_404(MarketPrice, id=price_id)
    price.delete()
    messages.success(request, f"Market price for {price.crop} has been deleted.")
    return redirect('admin_manage_market_prices')

