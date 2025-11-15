# Market Price API Integration - Setup Guide

## Overview

The market price system has been updated to fetch real-time prices from government-regulated APIs instead of hardcoded data. The system supports multiple API providers with automatic fallback mechanisms.

## Installation

### 1. Install Required Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `requests` - For making HTTP API calls
- `beautifulsoup4` - For web scraping (if needed)
- `lxml` - For parsing HTML/XML

### 2. Configure API Credentials

#### Option A: Environment Variables (Recommended)

Create a `.env` file in your project root:

```bash
# Market Price API Configuration
MARKET_PRICE_API_KEY=your_api_key_here
ENAM_API_BASE_URL=https://api.enam.gov.in/api/v1
AGMARKNET_API_BASE_URL=https://agmarknet.gov.in/api
DATAGOVIN_API_BASE_URL=https://api.data.gov.in/resource
DATAGOVIN_RESOURCE_ID=your_resource_id_here
```

#### Option B: Direct Settings (Development Only)

Add to `fairtrade/settings.py`:

```python
MARKET_PRICE_API_KEY = 'your_api_key_here'
ENAM_API_BASE_URL = 'https://api.enam.gov.in/api/v1'
DATAGOVIN_RESOURCE_ID = 'your_resource_id_here'
```

## API Provider Registration

### e-NAM (National Agricultural Market)

1. Visit: https://www.enam.gov.in
2. Register for API access (if available)
3. Obtain API key and documentation
4. Update settings with API key and endpoint

### data.gov.in

1. Visit: https://data.gov.in
2. Register for API access
3. Get API key from developer section
4. Find resource ID for agricultural market prices dataset
5. Update settings with API key and resource ID

### AGMARKNET

- AGMARKNET may not have a public API
- May require web scraping implementation
- Or use data.gov.in which aggregates AGMARKNET data

## Usage

### Fetch Market Prices

```bash
# Fetch today's prices (tries all available providers)
python manage.py fetch_market_rates

# Fetch from specific provider
python manage.py fetch_market_rates --provider enam

# Fetch specific crop
python manage.py fetch_market_rates --crop "Wheat"

# Fetch for specific location
python manage.py fetch_market_rates --location "Delhi"

# Fetch last 7 days
python manage.py fetch_market_rates --days 7

# Update existing prices
python manage.py fetch_market_rates --update-existing
```

### Automated Fetching

#### Using Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add this line to fetch prices daily at 6 AM
0 6 * * * cd /path/to/project && /path/to/venv/bin/python manage.py fetch_market_rates
```

#### Using Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (daily at 6 AM)
4. Set action: Start a program
5. Program: `python`
6. Arguments: `manage.py fetch_market_rates`
7. Start in: Project directory

#### Using Django Management Command

You can also call the command programmatically:

```python
from django.core.management import call_command
call_command('fetch_market_rates', provider='enam', days=1)
```

## API Client Structure

The API client (`market/api_client.py`) supports:

1. **ENamAPI** - e-NAM API integration
2. **AGMARKNETAPI** - AGMARKNET API/scraping
3. **DataGovInAPI** - data.gov.in API integration
4. **FallbackAPI** - Fallback for custom implementations

### Adding Custom API Provider

1. Create a new class extending `MarketPriceAPI`:

```python
class CustomAPI(MarketPriceAPI):
    def fetch_prices(self, crop=None, location=None, date=None):
        # Your API implementation
        pass
```

2. Update `get_market_price_client()` function to include your provider.

## Response Format

The API clients expect responses in this format:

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

## Troubleshooting

### No Prices Fetched

1. **Check API Credentials**
   - Verify API key is correct
   - Check if API key has expired
   - Ensure API key has required permissions

2. **Check API Endpoints**
   - Verify endpoint URLs are correct
   - Check if API endpoints have changed
   - Review API documentation for updates

3. **Check Network Connectivity**
   - Ensure internet connection is working
   - Check if API servers are accessible
   - Verify firewall settings

4. **Check Logs**
   - Review Django logs for error messages
   - Check API response in logs
   - Verify data parsing is working

### Common Errors

**ModuleNotFoundError: No module named 'requests'**
```bash
pip install -r requirements.txt
```

**API Authentication Failed**
- Verify API key is correct
- Check API key permissions
- Ensure API key hasn't expired

**No Data Returned**
- Check if API endpoint is correct
- Verify request parameters
- Check if API response format matches expected format

**Rate Limiting**
- Implement caching to reduce API calls
- Use `--days 1` to fetch only today's data
- Schedule fetches during off-peak hours

## Testing

### Test API Connection

```bash
# Test with verbose output
python manage.py fetch_market_rates --verbosity 2

# Test specific provider
python manage.py fetch_market_rates --provider datagovin --verbosity 2
```

### Test in Python Shell

```python
from market.api_client import fetch_market_prices_from_api
from datetime import date

# Fetch prices
prices = fetch_market_prices_from_api(
    provider='enam',
    crop='Wheat',
    date=date.today()
)

print(f"Fetched {len(prices)} prices")
for price in prices:
    print(price)
```

## Notes

- API endpoints and response formats may change over time
- Some APIs may require registration and approval
- Rate limits may apply to API usage
- Always handle API failures gracefully
- Consider caching API responses to reduce load
- Keep API credentials secure (use environment variables)
- Regularly update API client code based on API changes

## Next Steps

1. **Install Dependencies**: `pip install -r requirements.txt`
2. **Register for API Access**: Get API keys from providers
3. **Configure Settings**: Add API credentials to settings
4. **Test API Connection**: Run `python manage.py fetch_market_rates`
5. **Set Up Automation**: Schedule regular price updates
6. **Monitor Logs**: Check for errors and update as needed

## References

- e-NAM: https://www.enam.gov.in
- AGMARKNET: https://agmarknet.gov.in
- data.gov.in: https://data.gov.in
- USDA APIs: https://www.usda.gov (for US markets)

## Support

For issues or questions:
1. Check the logs for error messages
2. Review API documentation
3. Verify API credentials and endpoints
4. Test API connection manually
5. Update API client code if API changes

