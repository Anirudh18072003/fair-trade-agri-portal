"""
AGMARKNET Web Scraper
Fetches real-time market prices from AGMARKNET website (Government of India)
"""
import logging
import re
from datetime import date, datetime
from decimal import Decimal
from django.conf import settings

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    requests = None
    BeautifulSoup = None
    logging.warning("requests or beautifulsoup4 not installed. Please run: pip install -r requirements.txt")

logger = logging.getLogger(__name__)

class AGMARKNETScraper:
    """
    Scraper for AGMARKNET website to fetch market prices
    AGMARKNET URL: https://agmarknet.gov.in
    """
    
    def __init__(self):
        self.base_url = "https://agmarknet.gov.in"
        self.timeout = 60
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    def fetch_prices(self, commodity=None, state=None, market=None, date_obj=None):
        """
        Fetch market prices from AGMARKNET
        Args:
            commodity: Commodity name (e.g., "Potato", "Tomato", "Wheat")
            state: State name (e.g., "Karnataka", "Maharashtra", "Delhi")
            market: Market name (optional)
            date_obj: Date object (default: today)
        Returns:
            List of price dictionaries
        """
        if requests is None or BeautifulSoup is None:
            logger.error("Required libraries not installed: pip install requests beautifulsoup4 lxml")
            return []
        
        if date_obj is None:
            date_obj = date.today()
        
        try:
            # AGMARKNET uses a POST request with form data
            url = f"{self.base_url}/PriceAndArrivals/CommodityWiseReport.aspx"
            
            # First, get the page to extract viewstate and eventvalidation
            session = requests.Session()
            response = session.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract viewstate and eventvalidation
            viewstate = soup.find('input', {'name': '__VIEWSTATE'})
            viewstate_value = viewstate.get('value', '') if viewstate else ''
            
            eventvalidation = soup.find('input', {'name': '__EVENTVALIDATION'})
            eventvalidation_value = eventvalidation.get('value', '') if eventvalidation else ''
            
            # Get commodity and state dropdown options
            commodity_options = self._get_dropdown_options(soup, 'ddlCommodity')
            state_options = self._get_dropdown_options(soup, 'ddlState')
            
            # Find commodity and state values
            commodity_value = self._find_option_value(commodity_options, commodity) if commodity else ''
            state_value = self._find_option_value(state_options, state) if state else ''
            
            # Format date for AGMARKNET (DD-MMM-YYYY)
            date_str = date_obj.strftime('%d-%b-%Y')
            
            # Prepare form data
            form_data = {
                '__VIEWSTATE': viewstate_value,
                '__EVENTVALIDATION': eventvalidation_value,
                'ctl00$ddlCommodity': commodity_value,
                'ctl00$ddlState': state_value,
                'ctl00$txtDate': date_str,
                'ctl00$btnSubmit': 'Get Data',
                '__ASYNCPOST': 'true',
            }
            
            # Submit the form
            response = session.post(url, data=form_data, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            
            # Parse the response
            soup = BeautifulSoup(response.content, 'html.parser')
            prices = self._parse_price_table(soup, date_obj)
            
            return prices
            
        except Exception as e:
            logger.error(f"Error scraping AGMARKNET: {e}")
            return []
    
    def _get_dropdown_options(self, soup, dropdown_id):
        """Extract options from a dropdown"""
        options = {}
        try:
            dropdown = soup.find('select', {'id': lambda x: x and dropdown_id in x})
            if dropdown:
                for option in dropdown.find_all('option'):
                    value = option.get('value', '')
                    text = option.get_text(strip=True)
                    if value and text:
                        options[text.lower()] = value
        except Exception as e:
            logger.debug(f"Error getting dropdown options: {e}")
        return options
    
    def _find_option_value(self, options, search_text):
        """Find option value by text (case-insensitive partial match)"""
        if not search_text:
            return ''
        search_lower = search_text.lower()
        for key, value in options.items():
            if search_lower in key or key in search_lower:
                return value
        return ''
    
    def _parse_price_table(self, soup, date_obj):
        """Parse price table from AGMARKNET HTML"""
        prices = []
        try:
            # Find the GridView table (AGMARKNET uses ASP.NET GridView)
            table = soup.find('table', {'id': lambda x: x and 'GridView' in x})
            
            if not table:
                # Try alternative table selectors
                table = soup.find('table', class_=lambda x: x and 'grid' in str(x).lower())
            
            if not table:
                logger.warning("Price table not found in AGMARKNET response")
                return []
            
            rows = table.find_all('tr')
            if len(rows) < 2:  # Header + at least one data row
                logger.warning("No data rows found in AGMARKNET table")
                return []
            
            # Skip header row
            for row in rows[1:]:
                cells = row.find_all('td')
                if len(cells) >= 4:
                    try:
                        # AGMARKNET table structure:
                        # Commodity, Market, State, Min Price, Max Price, Modal Price, Arrivals
                        commodity = cells[0].get_text(strip=True)
                        market = cells[1].get_text(strip=True)
                        state = cells[2].get_text(strip=True)
                        min_price_str = cells[3].get_text(strip=True) if len(cells) > 3 else ''
                        max_price_str = cells[4].get_text(strip=True) if len(cells) > 4 else ''
                        modal_price_str = cells[5].get_text(strip=True) if len(cells) > 5 else cells[3].get_text(strip=True)
                        arrivals_str = cells[6].get_text(strip=True) if len(cells) > 6 else ''
                        
                        # Parse prices
                        modal_price = self._parse_price(modal_price_str)
                        min_price = self._parse_price(min_price_str) if min_price_str else None
                        max_price = self._parse_price(max_price_str) if max_price_str else None
                        arrivals = self._parse_price(arrivals_str) if arrivals_str else None
                        
                        if modal_price and modal_price > 0:
                            price_data = {
                                'crop': commodity,
                                'state': state,
                                'mandi': market,
                                'price_per_kg': modal_price,
                                'modal_price': modal_price,
                                'min_price': min_price,
                                'max_price': max_price,
                                'arrivals': arrivals,
                                'date': date_obj
                            }
                            prices.append(price_data)
                    except Exception as e:
                        logger.debug(f"Error parsing row: {e}")
                        continue
        except Exception as e:
            logger.error(f"Error parsing AGMARKNET table: {e}")
        
        return prices
    
    def _parse_price(self, price_str):
        """Parse price string to Decimal"""
        try:
            if not price_str:
                return None
            # Remove currency symbols, commas, and whitespace
            price_str = price_str.replace('₹', '').replace(',', '').replace('Rs.', '').replace('Rs', '').strip()
            # Extract numeric value (handle cases like "25.50 /Quintal" or "25.50")
            match = re.search(r'[\d.]+', price_str)
            if match:
                price_value = Decimal(match.group())
                # AGMARKNET prices are often per quintal (100 kg), convert to per kg
                if '/Quintal' in price_str or '/Qtl' in price_str or '/qtl' in price_str:
                    price_value = price_value / Decimal('100')
                return price_value
        except Exception as e:
            logger.debug(f"Error parsing price '{price_str}': {e}")
        return None
    
    def _fetch_all_available(self, session, url, viewstate_value, eventvalidation_value, date_str):
        """Fetch all available prices without filters"""
        # This method can be used to fetch recent prices when specific filters don't work
        # For now, return empty - can be implemented based on AGMARKNET structure
        logger.info("Alternative fetch method not fully implemented")
        return []

