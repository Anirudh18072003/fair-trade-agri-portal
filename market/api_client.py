"""
API client for fetching market prices from government-regulated sources
Supports multiple API providers with fallback mechanisms
"""
import json
from datetime import date, datetime
from decimal import Decimal
from django.conf import settings
import logging

try:
    import requests
except ImportError:
    requests = None
    logging.warning("requests module not installed. Please run: pip install -r requirements.txt")

logger = logging.getLogger(__name__)

class MarketPriceAPI:
    """Base class for market price API clients"""
    
    def __init__(self, api_key=None, base_url=None):
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = 30
    
    def fetch_prices(self, crop=None, location=None, date=None):
        """Fetch market prices from the API"""
        raise NotImplementedError("Subclasses must implement fetch_prices")
    
    def _make_request(self, url, params=None, headers=None):
        """Make HTTP request with error handling"""
        if requests is None:
            logger.error("requests module is not installed. Please install it: pip install requests")
            return None
        try:
            response = requests.get(url, params=params, headers=headers, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            return None

class ENamAPI(MarketPriceAPI):
    """
    e-NAM (National Agricultural Market) API client
    Note: e-NAM API may require registration and authentication
    """
    
    def __init__(self, api_key=None):
        # e-NAM API endpoints (these may need to be updated based on actual API documentation)
        base_url = getattr(settings, 'ENAM_API_BASE_URL', 'https://api.enam.gov.in/api/v1')
        super().__init__(api_key=api_key, base_url=base_url)
    
    def fetch_prices(self, crop=None, location=None, date=None):
        """Fetch prices from e-NAM API"""
        try:
            url = f"{self.base_url}/market-prices"
            params = {}
            
            if crop:
                params['commodity'] = crop
            if location:
                params['mandi'] = location
            if date:
                params['date'] = date.isoformat() if isinstance(date, date) else date
            
            headers = {}
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            data = self._make_request(url, params=params, headers=headers)
            
            if data:
                return self._parse_enam_response(data)
            return []
        except Exception as e:
            logger.error(f"Error fetching from e-NAM API: {e}")
            return []
    
    def _parse_enam_response(self, data):
        """Parse e-NAM API response"""
        prices = []
        try:
            # Adjust this based on actual e-NAM API response structure
            if isinstance(data, dict) and 'data' in data:
                records = data['data']
            elif isinstance(data, list):
                records = data
            else:
                records = []
            
            for record in records:
                price_data = {
                    'crop': record.get('commodity_name', record.get('crop', '')),
                    'mandi': record.get('mandi_name', record.get('mandi', '')),
                    'price_per_kg': Decimal(str(record.get('modal_price', record.get('price', 0)))),
                    'date': datetime.strptime(record.get('arrival_date', record.get('date', '')), '%Y-%m-%d').date() if record.get('arrival_date') or record.get('date') else date.today()
                }
                prices.append(price_data)
        except Exception as e:
            logger.error(f"Error parsing e-NAM response: {e}")
        
        return prices

class AGMARKNETAPI(MarketPriceAPI):
    """
    AGMARKNET (Agricultural Marketing Information Network) API client
    Uses web scraping to fetch real-time data from AGMARKNET website
    """
    
    def __init__(self):
        base_url = getattr(settings, 'AGMARKNET_API_BASE_URL', 'https://agmarknet.gov.in')
        super().__init__(base_url=base_url)
    
    def fetch_prices(self, crop=None, location=None, date=None):
        """Fetch prices from AGMARKNET using web scraping"""
        try:
            # Use the AGMARKNET scraper
            from market.agmarknet_scraper import AGMARKNETScraper
            
            scraper = AGMARKNETScraper()
            prices = scraper.fetch_prices(
                commodity=crop,
                state=location,
                date_obj=date if date else date.today()
            )
            
            if prices:
                logger.info(f"Successfully scraped {len(prices)} prices from AGMARKNET")
                return prices
            else:
                logger.warning("No prices found from AGMARKNET scraper")
                return []
            
        except ImportError as e:
            logger.error(f"AGMARKNET scraper dependencies not available: {e}")
            logger.error("Please install: pip install beautifulsoup4 lxml")
            return []
        except Exception as e:
            logger.error(f"Error fetching from AGMARKNET: {e}")
            # Fallback to data.gov.in if available
            try:
                datagovin_client = DataGovInAPI()
                return datagovin_client.fetch_prices(crop=crop, location=location, date=date)
            except:
                return []
    
    def _parse_agmarknet_response(self, data):
        """Parse AGMARKNET API response (legacy method)"""
        prices = []
        try:
            if isinstance(data, dict) and 'data' in data:
                records = data['data']
            elif isinstance(data, list):
                records = data
            else:
                records = []
            
            for record in records:
                price_data = {
                    'crop': record.get('commodity', record.get('crop', '')),
                    'state': record.get('state', ''),
                    'mandi': record.get('market', record.get('mandi', '')),
                    'price_per_kg': Decimal(str(record.get('modal_price', record.get('price', 0)))),
                    'modal_price': Decimal(str(record.get('modal_price', record.get('price', 0)))),
                    'min_price': Decimal(str(record.get('min_price', 0))) if record.get('min_price') else None,
                    'max_price': Decimal(str(record.get('max_price', 0))) if record.get('max_price') else None,
                    'arrivals': Decimal(str(record.get('arrivals', 0))) if record.get('arrivals') else None,
                    'date': datetime.strptime(record.get('arrival_date', record.get('date', '')), '%Y-%m-%d').date() if record.get('arrival_date') or record.get('date') else date.today()
                }
                prices.append(price_data)
        except Exception as e:
            logger.error(f"Error parsing AGMARKNET response: {e}")
        
        return prices

class DataGovInAPI(MarketPriceAPI):
    """
    Data.gov.in API client for agricultural data
    Uses data.gov.in resource API which aggregates AGMARKNET data
    """
    
    def __init__(self, api_key=None):
        base_url = getattr(settings, 'DATAGOVIN_API_BASE_URL', 'https://api.data.gov.in/resource')
        super().__init__(api_key=api_key, base_url=base_url)
        # Common resource IDs for agricultural data on data.gov.in
        self.resource_ids = [
            '9ef84268-d588-465a-a308-a864a43d0070',  # APMC Arrivals and Prices
            '571bc3b8-4e0a-4e0a-4e0a-4e0a4e0a4e0a',  # Alternative resource ID
        ]
    
    def fetch_prices(self, crop=None, location=None, date=None):
        """Fetch prices from data.gov.in"""
        try:
            if not self.api_key:
                logger.warning("data.gov.in API key not configured. Some features may not work.")
                # Try without API key (may work for public datasets)
            
            resource_id = getattr(settings, 'DATAGOVIN_RESOURCE_ID', self.resource_ids[0] if self.resource_ids else '')
            
            if not resource_id:
                logger.warning("data.gov.in resource ID not configured")
                return []
            
            url = f"{self.base_url}/{resource_id}"
            
            params = {
                'format': 'json',
                'limit': 1000,  # Get more records
                'offset': 0
            }
            
            if self.api_key:
                params['api-key'] = self.api_key
            
            if crop:
                params['filters[commodity]'] = crop
            if location:
                params['filters[state]'] = location
            
            if date:
                date_str = date.strftime('%d-%m-%Y')
                params['filters[arrival_date]'] = date_str
            
            data = self._make_request(url, params=params)
            
            if data:
                return self._parse_datagov_response(data)
            
            # Try alternative endpoints or methods
            return self._fetch_alternative(crop, location, date)
            
        except Exception as e:
            logger.error(f"Error fetching from data.gov.in API: {e}")
            return []
    
    def _fetch_alternative(self, crop, location, date):
        """Try alternative data sources"""
        # Try CKAN API endpoint used by data.gov.in
        try:
            ckan_url = "https://api.data.gov.in/resource/apmc-arrivals-and-prices"
            params = {
                'api-key': self.api_key or '',
                'format': 'json',
                'limit': 1000
            }
            if crop:
                params['filters[commodity]'] = crop
            if location:
                params['filters[state]'] = location
            
            data = self._make_request(ckan_url, params=params)
            if data:
                return self._parse_datagov_response(data)
        except:
            pass
        
        return []
    
    def _parse_datagov_response(self, data):
        """Parse data.gov.in API response"""
        prices = []
        try:
            # data.gov.in returns data in specific format
            if isinstance(data, dict):
                if 'records' in data:
                    records = data['records']
                elif 'data' in data:
                    records = data['data']
                elif 'fields' in data and 'records' in data:
                    records = data['records']
                else:
                    records = []
            elif isinstance(data, list):
                records = data
            else:
                records = []
            
            for record in records:
                try:
                    # Handle different field name formats
                    crop_name = (record.get('commodity') or 
                                record.get('Commodity') or 
                                record.get('commodity_name') or 
                                record.get('crop', '')).strip()
                    
                    state_name = (record.get('state') or 
                                 record.get('State') or 
                                 record.get('state_name') or '').strip()
                    
                    mandi_name = (record.get('market') or 
                                 record.get('Market') or 
                                 record.get('market_name') or 
                                 record.get('mandi', '')).strip()
                    
                    # Get prices (try different field names)
                    modal_price = (record.get('modal_price') or 
                                  record.get('Modal Price') or 
                                  record.get('price') or 
                                  record.get('avg_price') or 0)
                    
                    min_price = record.get('min_price') or record.get('Min Price') or record.get('min')
                    max_price = record.get('max_price') or record.get('Max Price') or record.get('max')
                    arrivals = record.get('arrivals') or record.get('Arrivals')
                    
                    # Convert to Decimal
                    price_value = Decimal(str(modal_price)) if modal_price else Decimal('0')
                    
                    # Parse date
                    date_str = (record.get('arrival_date') or 
                               record.get('Arrival Date') or 
                               record.get('date') or 
                               record.get('report_date') or '')
                    
                    if date_str:
                        try:
                            # Try different date formats
                            for fmt in ['%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%dT%H:%M:%S']:
                                try:
                                    price_date = datetime.strptime(date_str.split('T')[0], fmt).date()
                                    break
                                except:
                                    continue
                            else:
                                price_date = date.today()
                        except:
                            price_date = date.today()
                    else:
                        price_date = date.today()
                    
                    if crop_name and price_value > 0:
                        price_data = {
                            'crop': crop_name,
                            'state': state_name,
                            'mandi': mandi_name,
                            'price_per_kg': price_value,
                            'modal_price': price_value,
                            'min_price': Decimal(str(min_price)) if min_price else None,
                            'max_price': Decimal(str(max_price)) if max_price else None,
                            'arrivals': Decimal(str(arrivals)) if arrivals else None,
                            'date': price_date
                        }
                        prices.append(price_data)
                except Exception as e:
                    logger.debug(f"Error parsing record: {e}")
                    continue
        except Exception as e:
            logger.error(f"Error parsing data.gov.in response: {e}")
        
        return prices

class FallbackAPI(MarketPriceAPI):
    """
    Fallback API client that can fetch from public agricultural data sources
    This can be customized to use web scraping or other data sources
    """
    
    def fetch_prices(self, crop=None, location=None, date=None):
        """Fallback method - can implement web scraping or other data sources"""
        logger.info("Using fallback API - implement web scraping or alternative data source")
        # This could implement web scraping from AGMARKNET or other public websites
        # For now, return empty list
        return []

def get_market_price_client(provider='agmarknet'):
    """
    Factory function to get the appropriate API client
    Providers: 'agmarknet' (default for India), 'datagovin', 'enam', 'fallback'
    """
    api_key = getattr(settings, 'MARKET_PRICE_API_KEY', None)
    
    if provider == 'agmarknet':
        return AGMARKNETAPI()  # Primary provider for Indian agricultural data
    elif provider == 'datagovin':
        return DataGovInAPI(api_key=api_key)
    elif provider == 'enam':
        return ENamAPI(api_key=api_key)
    else:
        return FallbackAPI()

def fetch_market_prices_from_api(provider='agmarknet', crop=None, location=None, date=None):
    """
    Main function to fetch market prices from configured API provider
    Tries multiple providers if one fails
    Default provider is 'agmarknet' for Indian agricultural data
    """
    providers = [provider] if provider else ['agmarknet', 'datagovin', 'enam', 'fallback']
    
    for provider_name in providers:
        try:
            client = get_market_price_client(provider_name)
            prices = client.fetch_prices(crop=crop, location=location, date=date)
            
            if prices:
                logger.info(f"Successfully fetched {len(prices)} prices from {provider_name}")
                return prices
        except Exception as e:
            logger.error(f"Error fetching from {provider_name}: {e}")
            continue
    
    logger.warning("All API providers failed to fetch market prices")
    return []

