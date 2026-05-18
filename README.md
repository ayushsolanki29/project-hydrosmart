# HydroSmart - Water Delivery Management System

A comprehensive Django-based water bottle delivery management system for agencies, delivery personnel, and customers.

## Features

- **User Management**: Support for Admin, Agency, Customer, and Delivery Person roles
- **Delivery Management**: Track deliveries, update status, manage delivery slots
- **Payment Management**: Record payments with multiple payment modes
- **Agency Management**: Manage agencies, service areas, and delivery personnel
- **Customer Management**: Handle customer profiles, subscriptions, and complaints
- **Reports**: Daily/monthly reports, agency performance, customer usage analytics
- **Wallet System**: Prepaid wallet functionality with transaction tracking
- **Promotional**: Promo codes and discount management

## Prerequisites

- Python 3.9 or higher
- PostgreSQL (for production) or SQLite (for development)
- Redis (for caching and sessions)
- pip and virtualenv

## Installation

### 1. Clone the Repository

```bash
cd /home/rahul/Desktop/CMD/hydrosmart
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 5. Run Migrations

```bash
python manage.py migrate
```

### 6. Create Superuser

```bash
python manage.py createsuperuser
```

### 7. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 8. Run Development Server

```bash
python manage.py runserver 0.0.0.0:8000
```

Access the application at: `http://localhost:8000/adminpanel/`

## Production Deployment

### Using Gunicorn

```bash
gunicorn hydrosmart.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

### Using Nginx (Recommended)

1. Install Nginx and configure as reverse proxy
2. Use systemd service for auto-start
3. Configure SSL with Let's Encrypt
4. Set up database backups

### Environment Variables for Production

```bash
DEBUG=False
SECRET_KEY=generate-secure-key
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DB_ENGINE=django.db.backends.postgresql
DB_NAME=hydrosmart
DB_USER=postgres
DB_PASSWORD=secure_password
DB_HOST=db.example.com
DB_PORT=5432
```

## Project Structure

```
hydrosmart/
├── adminpanel/              # Main Django app
│   ├── models.py           # Database models
│   ├── views.py            # View functions
│   ├── urls.py             # URL routing
│   ├── admin.py            # Admin interface
│   ├── migrations/         # Database migrations
│   └── tests.py            # Unit tests
├── templates/              # HTML templates
│   └── adminpanel/         # App templates
├── static/                 # CSS, JS, images
├── media/                  # User uploads
├── hydrosmart/             # Django project settings
│   ├── settings.py         # Main settings
│   ├── settings_production.py  # Production settings
│   ├── urls.py            # Project URLs
│   └── wsgi.py            # WSGI configuration
├── manage.py              # Django management script
└── requirements.txt       # Python dependencies
```

## API Endpoints

### Authentication
- `/adminpanel/login/` - User login
- `/adminpanel/logout/` - User logout

### User Management
- `/adminpanel/users/` - List all users
- `/adminpanel/users/add/` - Add new user
- `/adminpanel/users/edit/<id>/` - Edit user
- `/adminpanel/users/delete/<id>/` - Delete user

### Delivery Management
- `/adminpanel/deliveries/daily/` - Daily deliveries
- `/adminpanel/deliveries/pending/` - Pending deliveries
- `/adminpanel/deliveries/add/` - Add delivery record
- `/adminpanel/deliveries/history/` - Delivery history

### Payment Management
- `/adminpanel/payments/` - All payments
- `/adminpanel/payments/pending/` - Pending payments
- `/adminpanel/payments/completed/` - Completed payments

### Reports
- `/adminpanel/reports/daily-monthly/` - Daily/Monthly report
- `/adminpanel/reports/agency-performance/` - Agency performance
- `/adminpanel/reports/revenue/` - Revenue report

## User Roles

### Admin
- Full system access
- User and agency management
- Report generation
- System settings

### Agency
- Manage own service areas
- Track delivery personnel
- View agency-specific reports
- Manage subscriptions

### Customer
- View delivery history
- Make payments
- Submit complaints
- Track wallet balance

### Delivery Person
- View assigned deliveries
- Update delivery status
- Capture delivery photos/signatures
- Track performance metrics

## Database Models

- **User** - Custom user model with role support
- **AdminProfile** - Admin specific information
- **AgencyProfile** - Agency business details
- **CustomerProfile** - Customer account and preferences
- **DeliveryPersonProfile** - Delivery person details
- **DeliveryRecord** - Individual delivery transactions
- **Payment** - Payment records
- **ServiceArea** - Delivery service areas
- **Subscription** - Customer subscriptions
- **Wallet** - Customer wallet system
- **Complaint** - Customer complaints
- **Notification** - System notifications
- **BottlePrice** - Pricing configuration

## Security Best Practices

1. **Environment Variables**: Use `.env` files for sensitive data
2. **HTTPS Only**: Enable SSL/TLS in production
3. **CSRF Protection**: Enabled by default
4. **SQL Injection**: Use ORM parameterized queries
5. **XSS Protection**: Template auto-escaping enabled
6. **Password Hashing**: PBKDF2 by default
7. **Rate Limiting**: Implement rate limiting for APIs
8. **Database Backups**: Regular automated backups

## Troubleshooting

### Database Issues
```bash
# Reset database (development only)
rm db.sqlite3
python manage.py migrate

# Check migrations
python manage.py showmigrations
```

### Static Files
```bash
# Collect static files
python manage.py collectstatic --noinput

# Clear cache
python manage.py clear_cache
```

### User Issues
```bash
# Reset admin password
python manage.py changepassword admin
```

## Testing

```bash
# Run all tests
python manage.py test

# Run specific test
python manage.py test adminpanel.tests.TestUserManagement

# With coverage
coverage run --source='.' manage.py test
coverage report
```

## Performance Optimization

1. **Database Indexing**: Added on frequently queried fields
2. **Caching**: Redis caching configured
3. **Database Queries**: Use select_related() and prefetch_related()
4. **Media Storage**: Configure S3 for scalability
5. **CDN**: Serve static files from CDN

## Monitoring and Logging

- Application logs: `logs/hydrosmart.log`
- Error tracking: Configure Sentry
- Performance monitoring: Use Django Debug Toolbar (development)
- Database monitoring: PostgreSQL logs

## Contributing

1. Create feature branch: `git checkout -b feature/feature-name`
2. Make changes and test
3. Commit changes: `git commit -am 'Add feature'`
4. Push branch: `git push origin feature/feature-name`
5. Create Pull Request

## License

This project is proprietary and confidential.

## Support

For issues and support, contact: support@hydrosmart.com
# project-hydrosmart
