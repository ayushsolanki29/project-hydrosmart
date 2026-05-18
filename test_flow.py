import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hydrosmart.settings")
django.setup()

from adminpanel.models import User, CustomerProfile, AgencyProfile, BottlePrice, DeliveryRecord, Payment
from django.utils import timezone

# Create a mock customer
user, _ = User.objects.get_or_create(username='testcust', defaults={'user_type':'customer', 'email': 't@t.com'})
if not hasattr(user, 'customer_profile'):
    CustomerProfile.objects.create(user=user, address='123 Test', city='City', state='State', pincode='12345')

# Create a mock agency
agency_user, _ = User.objects.get_or_create(username='testagency', defaults={'user_type':'agency'})
if not hasattr(agency_user, 'agency_profile'):
    AgencyProfile.objects.create(user=agency_user, agency_name='Test Agency', license_number='LIC123', address='123 A', city='City', state='State', pincode='12345', phone='1234567890', email='a@a.com')

# Create a bottle price
bottle, _ = BottlePrice.objects.get_or_create(bottle_size=20.00, defaults={'price': 50.00, 'deposit_amount': 150.00})

# Simulate order placement logic
customer = user.customer_profile
agency = AgencyProfile.objects.filter(is_active=True).first()

delivery = DeliveryRecord.objects.create(
    customer=customer,
    agency=agency,
    delivery_date=timezone.now().date(),
    bottle_quantity=1,
    bottle_size=bottle.bottle_size,
    price_per_bottle=bottle.price,
    amount=bottle.price,
    delivery_address=customer.get_full_address(),
    status='pending',
    payment_status='paid'
)

Payment.objects.create(
    customer=customer,
    agency=agency,
    delivery=delivery,
    amount=bottle.price,
    payment_mode='card',
    status='completed'
)

print(f"Delivery Record ID: {delivery.id}, Agency: {delivery.agency.agency_name}, Customer: {delivery.customer.user.username}")
print(f"Payment ID: {Payment.objects.filter(delivery=delivery).first().id}, Status: {Payment.objects.filter(delivery=delivery).first().status}")
