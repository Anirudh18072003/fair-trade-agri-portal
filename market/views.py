from django.shortcuts import render, redirect
from .models import MarketPrice
from django.http import JsonResponse
from django.db.models import Q
from datetime import date, timedelta, datetime
from .api_client import fetch_market_prices_from_api
from django.contrib import messages
import logging

logger = logging.getLogger(__name__)

def market_prices(request):
    """Display market prices as web page with search functionality"""
    # Get search parameters
    crop_query = request.GET.get('crop', '').strip()
    state_query = request.GET.get('state', '').strip()
    date_query = request.GET.get('date', '')
    fetch_from_api = request.GET.get('fetch', '') == 'true'
    
    # Start with all prices
    prices = MarketPrice.objects.all()
    
    # Apply filters
    if crop_query:
        prices = prices.filter(crop__icontains=crop_query)
    if state_query:
        prices = prices.filter(state__icontains=state_query)
    if date_query:
        try:
            search_date = datetime.strptime(date_query, '%Y-%m-%d').date()
            prices = prices.filter(date=search_date)
        except:
            pass
    
    # If no results and fetch_from_api is True, try to fetch from API
    if fetch_from_api or (not prices.exists() and (crop_query or state_query)):
        try:
            api_date = None
            if date_query:
                try:
                    api_date = datetime.strptime(date_query, '%Y-%m-%d').date()
                except:
                    api_date = date.today()
            else:
                api_date = date.today()
            
            # Fetch from API (use agmarknet as primary provider for Indian agricultural data)
            api_prices = fetch_market_prices_from_api(
                provider='agmarknet',  # Primary provider for Indian market prices
                crop=crop_query if crop_query else None,
                location=state_query if state_query else None,
                date=api_date
            )
            
            # Store fetched prices in database
            if api_prices:
                saved_count = 0
                for price_data in api_prices:
                    try:
                        MarketPrice.objects.get_or_create(
                            crop=price_data.get('crop', ''),
                            state=price_data.get('state', ''),
                            mandi=price_data.get('mandi', ''),
                            date=price_data.get('date', api_date),
                            defaults={
                                'price_per_kg': price_data.get('price_per_kg', 0),
                                'modal_price': price_data.get('modal_price'),
                                'min_price': price_data.get('min_price'),
                                'max_price': price_data.get('max_price'),
                                'arrivals': price_data.get('arrivals'),
                            }
                        )
                        saved_count += 1
                    except Exception as e:
                        logger.error(f"Error saving price: {e}")
                        continue
                
                if saved_count > 0:
                    messages.success(request, f"Fetched {saved_count} new market prices from API")
                    # Refresh the query
                    prices = MarketPrice.objects.all()
                    if crop_query:
                        prices = prices.filter(crop__icontains=crop_query)
                    if state_query:
                        prices = prices.filter(state__icontains=state_query)
                    if date_query:
                        try:
                            search_date = datetime.strptime(date_query, '%Y-%m-%d').date()
                            prices = prices.filter(date=search_date)
                        except:
                            pass
        except Exception as e:
            messages.error(request, f"Error fetching from API: {str(e)}")
    
    # Get unique crops and states for dropdown
    unique_crops = MarketPrice.objects.values_list('crop', flat=True).distinct().order_by('crop')[:20]
    unique_states = MarketPrice.objects.values_list('state', flat=True).distinct().order_by('state')[:20]
    
    # Order by date (latest first) and limit to 100
    prices_list = list(prices.order_by('-date', 'crop', 'state')[:100])
    
    return render(request, 'market/market_prices.html', {
        'prices': prices_list,
        'crop_query': crop_query,
        'state_query': state_query,
        'date_query': date_query,
        'unique_crops': unique_crops,
        'unique_states': unique_states,
    })

def market_prices_api(request):
    """API endpoint for market prices (JSON)"""
    crop = request.GET.get('crop', '')
    state = request.GET.get('state', '')
    date_str = request.GET.get('date', '')
    
    qs = MarketPrice.objects.all()
    
    if crop:
        qs = qs.filter(crop__icontains=crop)
    if state:
        qs = qs.filter(state__icontains=state)
    if date_str:
        try:
            search_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            qs = qs.filter(date=search_date)
        except:
            pass
    
    qs = qs.order_by('-date')[:100]
    
    data = [{
        'crop': p.crop,
        'state': p.state,
        'mandi': p.mandi,
        'price_per_kg': float(p.price_per_kg),
        'min_price': float(p.min_price) if p.min_price else None,
        'max_price': float(p.max_price) if p.max_price else None,
        'modal_price': float(p.modal_price) if p.modal_price else None,
        'arrivals': float(p.arrivals) if p.arrivals else None,
        'date': p.date.isoformat()
    } for p in qs]
    
    return JsonResponse(data, safe=False)

def fetch_market_prices(request):
    """Endpoint to trigger API fetch"""
    # Allow both GET and POST requests
    if request.method in ['POST', 'GET']:
        # Get parameters from either POST or GET
        if request.method == 'POST':
            crop = request.POST.get('crop', '')
            state = request.POST.get('state', '')
            date_str = request.POST.get('date', '')
        else:  # GET request
            crop = request.GET.get('crop', '')
            state = request.GET.get('state', '')
            date_str = request.GET.get('date', '')
        
        try:
            fetch_date = datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else date.today()
            
            api_prices = fetch_market_prices_from_api(
                provider='agmarknet',
                crop=crop if crop else None,
                location=state if state else None,
                date=fetch_date
            )
            
            if api_prices:
                saved_count = 0
                for price_data in api_prices:
                    try:
                        MarketPrice.objects.get_or_create(
                            crop=price_data.get('crop', ''),
                            state=price_data.get('state', ''),
                            mandi=price_data.get('mandi', ''),
                            date=price_data.get('date', fetch_date),
                            defaults={
                                'price_per_kg': price_data.get('price_per_kg', 0),
                                'modal_price': price_data.get('modal_price'),
                                'min_price': price_data.get('min_price'),
                                'max_price': price_data.get('max_price'),
                                'arrivals': price_data.get('arrivals'),
                            }
                        )
                        saved_count += 1
                    except:
                        continue
                
                messages.success(request, f"Successfully fetched {saved_count} market prices")
            else:
                messages.warning(request, "No prices found from API")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
    
    return redirect('market_prices')
