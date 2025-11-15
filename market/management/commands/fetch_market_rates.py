from django.core.management.base import BaseCommand
from django.core.management import CommandError
from market.models import MarketPrice
from market.api_client import fetch_market_prices_from_api
from datetime import date, timedelta
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Fetch market rates from government-regulated API sources (e-NAM, AGMARKNET, data.gov.in)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--provider',
            type=str,
            default=None,
            help='API provider to use: enam, agmarknet, datagovin, or fallback. If not specified, tries all providers in order.',
        )
        parser.add_argument(
            '--crop',
            type=str,
            default=None,
            help='Filter by specific crop name',
        )
        parser.add_argument(
            '--location',
            type=str,
            default=None,
            help='Filter by location/mandi',
        )
        parser.add_argument(
            '--days',
            type=int,
            default=1,
            help='Number of days of historical data to fetch (default: 1 for today only)',
        )
        parser.add_argument(
            '--update-existing',
            action='store_true',
            help='Update existing market prices for the same crop, mandi, and date',
        )

    def handle(self, *args, **options):
        provider = options.get('provider')
        crop_filter = options.get('crop')
        location_filter = options.get('location')
        days = options.get('days', 1)
        update_existing = options.get('update_existing', False)
        
        self.stdout.write(self.style.SUCCESS('Starting market price fetch from API...'))
        
        total_created = 0
        total_updated = 0
        total_errors = 0
        
        # Fetch prices for the specified number of days
        for day_offset in range(days):
            target_date = date.today() - timedelta(days=day_offset)
            
            self.stdout.write(f'Fetching prices for {target_date}...')
            
            try:
                # Fetch prices from API
                prices = fetch_market_prices_from_api(
                    provider=provider,
                    crop=crop_filter,
                    location=location_filter,
                    date=target_date
                )
                
                if not prices:
                    self.stdout.write(self.style.WARNING(f'No prices returned from API for {target_date}'))
                    continue
                
                # Store prices in database
                for price_data in prices:
                    try:
                        crop_name = price_data.get('crop', '').strip()
                        mandi_name = price_data.get('mandi', '').strip()
                        price_per_kg = price_data.get('price_per_kg', Decimal('0'))
                        price_date = price_data.get('date', target_date)
                        
                        if not crop_name or price_per_kg <= 0:
                            continue
                        
                        # Create or update market price
                        market_price, created = MarketPrice.objects.get_or_create(
                            crop=crop_name,
                            state=price_data.get('state', ''),
                            mandi=mandi_name,
                            date=price_date,
                            defaults={
                                'price_per_kg': price_per_kg,
                                'modal_price': price_data.get('modal_price'),
                                'min_price': price_data.get('min_price'),
                                'max_price': price_data.get('max_price'),
                                'arrivals': price_data.get('arrivals'),
                            }
                        )
                        
                        if created:
                            total_created += 1
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f'Created: {crop_name} - {mandi_name} - ₹{price_per_kg}/kg - {price_date}'
                                )
                            )
                        elif update_existing:
                            market_price.price_per_kg = price_per_kg
                            market_price.save()
                            total_updated += 1
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f'Updated: {crop_name} - {mandi_name} - ₹{price_per_kg}/kg - {price_date}'
                                )
                            )
                    
                    except Exception as e:
                        total_errors += 1
                        logger.error(f"Error saving market price: {e}")
                        self.stdout.write(
                            self.style.ERROR(f'Error saving price data: {e}')
                        )
            
            except Exception as e:
                total_errors += 1
                logger.error(f"Error fetching market prices: {e}")
                self.stdout.write(
                    self.style.ERROR(f'Error fetching prices for {target_date}: {e}')
                )
        
        # Summary
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('Market Price Fetch Summary:'))
        self.stdout.write(self.style.SUCCESS(f'  Created: {total_created}'))
        if update_existing:
            self.stdout.write(self.style.SUCCESS(f'  Updated: {total_updated}'))
        self.stdout.write(self.style.SUCCESS(f'  Errors: {total_errors}'))
        self.stdout.write(self.style.SUCCESS(f'  Total prices in database: {MarketPrice.objects.count()}'))
        self.stdout.write(self.style.SUCCESS('='*50))
        
        if total_created == 0 and total_errors > 0:
            self.stdout.write(self.style.WARNING(
                '\nNo prices were fetched. Please check:\n'
                '1. API credentials in settings (MARKET_PRICE_API_KEY)\n'
                '2. API endpoint URLs in settings\n'
                '3. Internet connectivity\n'
                '4. API provider availability\n'
                '\nSee market/api_client.py for API configuration details.'
            ))
