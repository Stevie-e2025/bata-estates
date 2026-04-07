# BATA REALTY - Premium Real Estate E-Commerce Platform

A comprehensive real estate e-commerce platform built with Flask and PostgreSQL, designed for the Ugandan market with mobile money payment integration.

## Features

### For Sellers
- **User Registration**: Secure sign-up process for sellers
- **Subscription Plans**: Three flexible tiers
  - Basic: UGX 15,000/month (30 properties)
  - Premium: UGX 25,000/month (65 properties)
  - Pro: UGX 50,000/month (100 properties)
- **Mobile Money Payments**: Secure payment prompts sent to phone
- **Property Management**: Upload and manage property listings
- **Dashboard**: Monitor views, inquiries, and property performance
- **Inquiry Management**: Track and respond to buyer inquiries

### For Buyers
- **Browse Properties**: View available properties with detailed information
- **Search & Filter**: Find properties by location, price, type
- **Make Inquiries**: Contact sellers directly about properties
- **Property Details**: View images, specifications, and descriptions

### For Admins
- **Admin Dashboard**: Monitor platform activity
- **User Management**: Manage sellers and admin accounts
- **Property Management**: Review and moderate listings
- **Analytics Track**: users, properties, inquiries, and revenue
- **Subscription Monitoring**: View active subscriptions and payments

## Technology Stack

### Backend
- **Framework**: Flask 3.0.0
- **Database**: PostgreSQL
- **ORM**: SQLAlchemy
- **Authentication**: Flask-Login
- **Web Server**: Gunicorn (production)

### Frontend
- **Framework**: Bootstrap 5.3.0
- **Icons**: Font Awesome 6.4.0
- **JavaScript**: jQuery 3.7.0
- **Styling**: Custom CSS (Black, White, Blue theme)

### Deployment
- **Platform**: Railway
- **Process Manager**: Gunicorn

## Project Structure

```
bata_realty/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── railway.json               # Railway deployment config
├── nixpacks.toml              # Nixpacks configuration
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
├── README.md                  # This file
├── static/
│   ├── uploads/               # Property images upload directory
│   ├── css/                   # Custom CSS files
│   └── js/                    # Custom JavaScript files
└── templates/
    ├── base.html              # Base template
    ├── index.html             # Homepage
    ├── login.html             # Login page
    ├── register.html          # Registration page
    ├── subscription_plans.html  # Subscription plans page
    ├── seller_dashboard.html  # Seller dashboard
    ├── upload_property.html   # Property upload form
    ├── property_detail.html   # Property details page
    ├── admin_dashboard.html   # Admin dashboard
    ├── admin_properties.html  # Admin property management
    └── admin_users.html       # Admin user management
```

## Installation & Setup

### Prerequisites
- Python 3.11 or higher
- PostgreSQL database
- pip (Python package manager)

### Local Development Setup

1. **Clone the repository**
```bash
git clone <repository-url>
cd bata_realty
```

2. **Create a virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your database credentials and secret key
```

5. **Initialize the database**
```bash
# For PostgreSQL, create a database named 'bata_realty'
createdb bata_realty

# Run the app once to create tables
python app.py
```

6. **Run the application**
```bash
python app.py
```

The application will be available at `http://localhost:5000`

## Deployment on Railway

### Using Railway CLI

1. **Install Railway CLI**
```bash
npm install -g @railway/cli
```

2. **Login to Railway**
```bash
railway login
```

3. **Initialize project**
```bash
cd bata_realty
railway init
```

4. **Add PostgreSQL plugin**
```bash
railway add postgresql
```

5. **Set environment variables**
```bash
railway variables set SECRET_KEY=$(python -c 'import secrets; print(secrets.token_hex(32))')
railway variables set DATABASE_URL=$(railway variables get DATABASE_URL)
```

6. **Deploy**
```bash
railway up
```

### Using Railway Dashboard

1. **Create a new project** on Railway dashboard
2. **Add PostgreSQL database** service
3. **Link repository** or upload files
4. **Set environment variables**:
   - `SECRET_KEY`: Random secret key
   - `DATABASE_URL`: PostgreSQL connection string
5. **Deploy** the application

## Database Models

### User
- id, email, password_hash, full_name, phone_number, role, is_active, created_at

### Property
- id, seller_id, title, description, price, location, bedrooms, bathrooms, area_sqm, property_type, images, is_active, view_count, created_at

### Inquiry
- id, property_id, buyer_name, buyer_email, buyer_phone, message, created_at, is_read

### Subscription
- id, user_id, plan_type, start_date, end_date, payment_status, payment_reference, properties_uploaded, is_active

### PaymentTransaction
- id, user_id, subscription_id, amount, payment_method, phone_number, transaction_id, status, created_at, completed_at

## Default Credentials

### Admin User
- **Email**: admin@batarealty.com
- **Password**: admin123

⚠️ **Important**: Change the default admin password immediately after first login!

## Payment Integration

### Mobile Money Flow
1. Seller selects subscription plan
2. System generates transaction ID
3. Payment prompt sent to seller's phone
4. Seller enters PIN on phone
5. Payment verified (simulated in demo)
6. Subscription activated

### Production Integration
For production use, integrate with:
- **MTN Mobile Money API**
- **Airtel Money API**

Update the payment verification logic in `app.py` to use actual payment gateway APIs.

## Security Features

- Password hashing with Werkzeug
- Session-based authentication
- CSRF protection (add Flask-WTF for production)
- SQL injection prevention via SQLAlchemy ORM
- File upload validation
- Access control decorators (admin_required, subscription_required)
- Environment variable management

## Property Upload Limits

The system enforces property upload limits based on subscription:
- Basic: Maximum 30 properties
- Premium: Maximum 65 properties
- Pro: Maximum 100 properties

Sellers cannot exceed these limits and are prompted to upgrade if needed.

## API Endpoints

### Public
- `GET /` - Homepage
- `GET /property/<id>` - View property details
- `POST /property/<id>/inquire` - Submit inquiry

### Authentication
- `GET /login` - Login page
- `POST /login` - Authenticate user
- `GET /register` - Registration page
- `POST /register` - Create seller account
- `GET /logout` - Logout user

### Seller
- `GET /seller/dashboard` - Seller dashboard
- `GET /seller/upload-property` - Property upload form
- `POST /seller/upload-property` - Submit property
- `GET /subscription-plans` - View plans
- `POST /initiate-payment` - Start payment
- `POST /verify-payment/<id>` - Verify payment

### Admin
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/properties` - Manage properties
- `GET /admin/users` - Manage users
- `POST /admin/toggle-property/<id>` - Toggle property status
- `GET /admin/api/stats` - Platform statistics

## Customization

### Styling
The platform uses black, white, and blue colors. To customize:
- Edit CSS variables in `templates/base.html`
- Modify Bootstrap classes or add custom CSS

### Subscription Plans
Update subscription details in `app.py`:
```python
SUBSCRIPTION_PLANS = {
    'basic': { 'price': 15000, 'property_limit': 30, 'duration_days': 30 },
    'premium': { 'price': 25000, 'property_limit': 65, 'duration_days': 30 },
    'pro': { 'price': 50000, 'property_limit': 100, 'duration_days': 30 }
}
```

## Troubleshooting

### Database Connection Issues
- Verify DATABASE_URL in environment variables
- Ensure PostgreSQL service is running
- Check database credentials

### File Upload Errors
- Verify upload directory permissions
- Check MAX_CONTENT_LENGTH in app config
- Ensure file size doesn't exceed limit

### Payment Issues
- Check transaction logs
- Verify payment gateway API keys
- Review payment verification logic

## Future Enhancements

- [ ] Email notifications for inquiries
- [ ] Property approval workflow
- [ ] Advanced search with filters
- [ ] Property comparison feature
- [ ] Virtual tour integration
- [ ] Map integration with property locations
- [ ] Property analytics and reports
- [ ] Chat/messaging between buyers and sellers
- [ ] Favorites/watchlist feature
- [ ] Review and rating system

## Support

For issues, questions, or contributions, please contact the development team or create an issue in the project repository.

## License

This project is proprietary software. All rights reserved.

---

**BATA REALTY** - Your trusted real estate partner in Uganda.