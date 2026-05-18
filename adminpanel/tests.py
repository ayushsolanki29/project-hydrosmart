from unittest import mock

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from .models import CustomerProfile, AgencyProfile, BottlePrice, DeliveryRecord

User = get_user_model()


class PublicPagesTests(TestCase):
    def setUp(self):
        self.client = Client()
        BottlePrice.objects.create(
            bottle_size=20.00,
            price=50.00,
            deposit_amount=150.00,
            is_active=True,
        )

    def test_home_page(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'HydroSmart')
        self.assertContains(response, 'Our Services')

    def test_products_page(self):
        response = self.client.get(reverse('products'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Premium Products')

    def test_about_page(self):
        response = self.client.get(reverse('about_us'))
        self.assertEqual(response.status_code, 200)

    def test_contact_page_get(self):
        response = self.client.get(reverse('contact_us'))
        self.assertEqual(response.status_code, 200)

    def test_contact_page_post(self):
        response = self.client.post(reverse('contact_us'), {
            'name': 'Test User',
            'email': 'test@example.com',
            'message': 'Hello',
        })
        self.assertEqual(response.status_code, 302)

    def test_product_details(self):
        bottle = BottlePrice.objects.first()
        response = self.client.get(reverse('product_details', args=[bottle.id]))
        self.assertEqual(response.status_code, 200)

    def test_order_page(self):
        response = self.client.get(reverse('order_page'))
        self.assertEqual(response.status_code, 200)


class AuthFlowTests(TestCase):
    def test_register_and_login(self):
        client = Client()
        response = client.post(reverse('user_register'), {
            'username': 'newuser',
            'email': 'new@example.com',
            'phone': '9876543210',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'securepass123',
            'confirm_password': 'securepass123',
            'address': '123 Street',
            'city': 'Mumbai',
            'state': 'MH',
            'pincode': '400001',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newuser').exists())
        self.assertTrue(CustomerProfile.objects.filter(user__username='newuser').exists())

        client.logout()
        response = client.post(reverse('user_login'), {
            'username': 'newuser',
            'password': 'securepass123',
        })
        self.assertEqual(response.status_code, 302)

    def test_customer_dashboard_requires_login(self):
        response = self.client.get(reverse('customer_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_payment_requires_customer(self):
        bottle = BottlePrice.objects.create(
            bottle_size=10.00, price=30.00, deposit_amount=100.00, is_active=True
        )
        user = User.objects.create_user(
            username='cust1', password='securepass123', user_type='customer'
        )
        CustomerProfile.objects.create(
            user=user, address='A', city='C', state='S', pincode='12345'
        )
        AgencyProfile.objects.create(
            user=User.objects.create_user(username='ag1', user_type='agency'),
            agency_name='Agency One',
            license_number='LIC-001',
            address='Addr', city='C', state='S', pincode='12345',
            phone='1111111111', email='a@a.com',
        )
        self.client.login(username='cust1', password='securepass123')
        response = self.client.post(reverse('payment_page', args=[bottle.id]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(DeliveryRecord.objects.filter(customer__user=user).count(), 1)


class ChatbotApiTests(TestCase):
    def test_chatbot_requires_post(self):
        response = self.client.get(reverse('chatbot_api'))
        self.assertEqual(response.status_code, 405)

    def test_chatbot_empty_message(self):
        response = self.client.post(
            reverse('chatbot_api'),
            data='{"message": ""}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    @mock.patch('adminpanel.views.chat_with_gemini')
    def test_chatbot_success(self, mock_chat):
        mock_chat.return_value = {'reply': 'Hello from AI', 'model': 'gemini-2.5-flash'}
        response = self.client.post(
            reverse('chatbot_api'),
            data='{"message": "Hi", "model": "gemini-2.5-flash"}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['reply'], 'Hello from AI')


class AdminPanelTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin1',
            password='adminpass123',
            user_type='admin',
            is_staff=True,
        )
        self.client = Client()
        self.client.login(username='admin1', password='adminpass123')

    def test_admin_dashboard(self):
        response = self.client.get(reverse('admin_panel:dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_admin_users_page(self):
        response = self.client.get(reverse('admin_panel:all_users'))
        self.assertEqual(response.status_code, 200)

    def test_admin_login_page_public(self):
        self.client.logout()
        response = self.client.get(reverse('admin_panel:login'))
        self.assertEqual(response.status_code, 200)
