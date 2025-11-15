# FairTrade Agri Portal (Django) - MVP Scaffold

This repository is a minimal, ready-to-run Django + DRF project scaffold implementing:
1. Complete project scaffold (users, produce, orders, market).
2. Authentication endpoints using JWT (djangorestframework-simplejwt).
3. Simple frontend templates (Django + Bootstrap) for farmer dashboard & listings.
4. Management command stub to fetch market rates (placeholder) and admin model.
5. Order validation and business logic (quantity checks, total_price calculation, decrement on completion).

## How to run locally

1. Clone or download the zip, then:
```bash
python -m venv venv
# macOS / Linux
source venv/bin/activate
# Windows (PowerShell)
# venv\Scripts\Activate.ps1

pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

2. **Set up Market Price API** (Optional but recommended):
```bash
# Configure API credentials in settings.py or environment variables
# See MARKET_PRICE_API_SETUP.md for detailed instructions

# Fetch market prices from government APIs
python manage.py fetch_market_rates
```

3. API endpoints (examples):
- Signup: POST /api/auth/register/  `{ "username": "...", "password": "...", "is_farmer": true }`
- Token: POST /api/auth/token/  `{ "username": "...", "password": "..." }`
- Produce list: GET /api/produce/
- Create produce (farmer): POST /api/produce/ (Auth header Bearer)
- Create order (buyer): POST /api/orders/

4. Admin: http://127.0.0.1:8000/admin/

## Market Price API Integration

The system now fetches real-time market prices from government-regulated APIs:
- **e-NAM API** - National Agricultural Market
- **AGMARKNET** - Agricultural Marketing Information Network  
- **data.gov.in** - Open Government Data Platform

See `MARKET_PRICE_API_SETUP.md` for detailed setup instructions.

This scaffold uses SQLite for simplicity. For production, switch to PostgreSQL, configure SECRET_KEY, DEBUG=False, and static/media storage.

