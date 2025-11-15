# Market Price API Setup Guide

This guide explains how to configure and use the market price API integration to fetch real-time agricultural market prices from government-regulated sources.

## Supported API Providers

1. **e-NAM (National Agricultural Market)** - Primary Indian government API
2. **AGMARKNET** - Agricultural Marketing Information Network
3. **data.gov.in** - Open Government Data Platform
4. **Fallback** - Custom implementation for web scraping or alternative sources

## Configuration

### 1. Environment Variables

Set the following environment variables in your `.env` file or system environment:

```bash
# API Key for authenticated APIs (if required)
MARKET_PRICE_API_KEY=your_api_key_here

# e-NAM API Configuration
ENAM_API_BASE_URL=https://api.enam.gov.in/api/v1

# AGMARKNET API Configuration
AGMARKNET_API_BASE_URL=https://agmarknet.gov.in/api

# data.gov.in API Configuration
DATAGOVIN_API_BASE_URL=https://api.data.gov.in/resource
DATAGOVIN_RESOURCE_ID=your_resource_id_here
```

### 2. API Registration

#### e-NAM API
1. Visit the e-NAM website: https://www.enam.gov.in
2. Register for API access (if available)
3. Obtain API key and endpoint documentation
4. Update `ENAM_API_BASE_URL` and `MARKET_PRICE_API_KEY` in settings

#### data.gov.in API
1. Visit https://data.gov.in
2. Register for API access
3. Get your API key from the developer section
4. Find the resource ID for agricultural market price datasets
5. Update `DATAGOVIN_API_BASE_URL`, `DATAGOVIN_RESOURCE_ID`, and `MARKET_PRICE_API_KEY`

#### AGMARKNET
- AGMARKNET may not have a public API
- You may need to implement web scraping (see Fallback API section)
- Or use data.gov.in which aggregates AGMARKNET data

## Usage

### Manual Fetch via Management Command

```bash
# Fetch today's prices using default provider (tries all providers)
python manage.py fetch_market_rates

# Fetch from specific provider
python manage.py fetch_market_rates --provider enam

# Fetch specific crop
python manage.py fetch_market_rates --crop "Wheat"

# Fetch for specific location
python manage.py fetch_market_rates --location "Delhi Mandi"

# Fetch last 7 days of data
python manage.py fetch_market_rates --days 7

# Update existing prices
python manage.py fetch_market_rates --update-existing
```

### Automated Fetching (Cron Job)

Set up a cron job to fetch prices automatically:

```bash
# Add to crontab (runs daily at 6 AM)
0 6 * * * cd /path/to/project && /path/to/venv/bin/python manage.py fetch_market_rates
```

Or use Django management command in a scheduled task:

```python
# In your Django project, set up a celery task or use django-crontab
from django_crontab.apps import DjangoCrontabConfig

CRONJOBS = [
    ('0 6 * * *', 'market.management.commands.fetch_market_rates.Command'),
]
```

### Programmatic Usage

```python
from market.api_client import fetch_market_prices_from_api
from market.models import MarketPrice
from datetime import date

# Fetch prices from API
prices = fetch_market_prices_from_api(
    provider='enam',
    crop='Wheat',
    location='Delhi',
    date=date.today()
)

# Store in database
for price_data in prices:
    MarketPrice.objects.create(
        crop=price_data['crop'],
        mandi=price_data['mandi'],
        price_per_kg=price_data['price_per_kg'],
        date=price_data['date']
    )
```

## API Response Format

The API clients expect responses in the following format:

```json
{
    "data": [
        {
            "commodity_name": "Wheat",
            "mandi_name": "Delhi Mandi",
            "modal_price": 25.50,
            "arrival_date": "2024-01-15"
        }
    ]
}
```

Or as a list:

```json
[
    {
        "crop": "Wheat",
        "mandi": "Delhi Mandi",
        "price": 25.50,
        "date": "2024-01-15"
    }
]
```

## Custom API Integration

To integrate a custom API provider:

1. Create a new class in `market/api_client.py`:

```python
class CustomAPI(MarketPriceAPI):
    def __init__(self, api_key=None):
        super().__init__(api_key=api_key, base_url='https://your-api.com')
    
    def fetch_prices(self, crop=None, location=None, date=None):
        # Implement your API call logic
        url = f"{self.base_url}/prices"
        params = {'crop': crop, 'location': location}
        data = self._make_request(url, params=params)
        return self._parse_response(data)
    
    def _parse_response(self, data):
        # Parse API response to standard format
        prices = []
        for record in data:
            prices.append({
                'crop': record['name'],
                'mandi': record['market'],
                'price_per_kg': Decimal(record['price']),
                'date': datetime.strptime(record['date'], '%Y-%m-%d').date()
            })
        return prices
```

2. Update `get_market_price_client()` function to include your provider.

## Web Scraping Fallback

If APIs are not available, you can implement web scraping in the `FallbackAPI` class:

```python
from bs4 import BeautifulSoup
import requests

class FallbackAPI(MarketPriceAPI):
    def fetch_prices(self, crop=None, location=None, date=None):
        # Implement web scraping logic
        url = 'https://agmarknet.gov.in/PriceAndArrivals/CommodityWiseReport.aspx'
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        # Parse HTML and extract prices
        # Return list of price dictionaries
        return prices
```

## Troubleshooting

### No prices fetched
1. Check API credentials and keys
2. Verify API endpoint URLs are correct
3. Check internet connectivity
4. Review API documentation for changes
5. Check logs for error messages

### API rate limiting
- Implement caching to reduce API calls
- Use `--days 1` to fetch only today's data
- Schedule fetches during off-peak hours

### Authentication errors
- Verify API key is correct
- Check if API key has expired
- Ensure API key has required permissions

### Data format errors
- Review API response structure
- Update `_parse_response()` methods in API client classes
- Check for API version changes

## Testing

Test the API integration:

```bash
# Test with verbose output
python manage.py fetch_market_rates --verbosity 2

# Test specific provider
python manage.py fetch_market_rates --provider datagovin

# Test with specific parameters
python manage.py fetch_market_rates --crop "Rice" --location "Mumbai"
```

## Notes

- API endpoints and response formats may change over time
- Some APIs may require registration and approval
- Rate limits may apply to API usage
- Always handle API failures gracefully
- Consider caching API responses to reduce load
- Keep API credentials secure (use environment variables)

## References

- e-NAM: https://www.enam.gov.in
- AGMARKNET: https://agmarknet.gov.in
- data.gov.in: https://data.gov.in
- USDA APIs (alternative): https://www.usda.gov (for US markets)

