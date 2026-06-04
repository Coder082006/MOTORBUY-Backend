from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from customers.models import Customer
from inventory.models import Motorbike, MotorbikeModel
from sales.models import Lead, Sale

from .models import CustomerAccount, Order


User = get_user_model()


class ShopApiTests(APITestCase):
    def setUp(self):
        self.model = MotorbikeModel.objects.create(
            brand='Boxer',
            model_name='BM150',
            engine_cc=150,
            bike_type='commuter',
        )
        self.available_bike = Motorbike.objects.create(
            model=self.model,
            color=Motorbike.Color.BLACK,
            year=2026,
            chassis_number='CH-AVAILABLE-1',
            engine_number='EN-AVAILABLE-1',
            price='250000.00',
            status=Motorbike.Status.AVAILABLE,
        )
        self.sold_bike = Motorbike.objects.create(
            model=self.model,
            color=Motorbike.Color.RED,
            year=2025,
            chassis_number='CH-SOLD-1',
            engine_number='EN-SOLD-1',
            price='220000.00',
            status=Motorbike.Status.SOLD,
        )
        self.staff = User.objects.create_user(
            username='admin',
            password='pass12345',
            role=User.Role.ADMIN,
        )

    def auth(self, user):
        refresh = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}')

    def register_customer(self, username='customer@example.com'):
        response = self.client.post(
            '/api/shop/auth/register/',
            {
                'username': username,
                'email': username,
                'first_name': 'Jane',
                'last_name': 'Buyer',
                'phone': '255700000001',
                'password': 'pass12345',
                'password2': 'pass12345',
                'region': 'Dar es Salaam',
                'district': 'Kinondoni',
                'address': 'Main road',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        return response

    def test_customer_registration_creates_customer_account_and_tokens(self):
        response = self.register_customer()
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['role'], User.Role.CUSTOMER)
        self.assertEqual(CustomerAccount.objects.count(), 1)
        self.assertEqual(Customer.objects.count(), 1)

    def test_customer_login(self):
        self.register_customer()
        response = self.client.post(
            '/api/shop/auth/login/',
            {'username': 'customer@example.com', 'password': 'pass12345'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIn('access', response.data)

    def test_public_products_show_inventory_with_availability_status(self):
        response = self.client.get('/api/shop/products/')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        products = {item['id']: item for item in response.data['results']}
        self.assertIn(self.available_bike.id, products)
        self.assertIn(self.sold_bike.id, products)
        self.assertEqual(products[self.available_bike.id]['status'], Motorbike.Status.AVAILABLE)
        self.assertEqual(products[self.sold_bike.id]['status'], Motorbike.Status.SOLD)

    def test_customer_can_create_order_for_available_bike(self):
        self.register_customer()
        user = User.objects.get(username='customer@example.com')
        self.auth(user)
        response = self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.available_bike.id,
                'payment_method': Order.PaymentMethod.MPESA,
                'delivery_address': 'Main road',
                'delivery_city': 'Dar es Salaam',
                'delivery_region': 'Dar es Salaam',
                'phone': '255700000001',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.available_bike.refresh_from_db()
        self.assertEqual(self.available_bike.status, Motorbike.Status.SOLD)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.get()
        self.assertEqual(order.customer_order_number, 1)
        self.assertEqual(order.status, Order.Status.PAID_DEMO)
        self.assertEqual(order.payment_method, Order.PaymentMethod.DEMO)
        self.assertTrue(order.transaction_id.startswith('DEMO-'))
        self.assertEqual(Lead.objects.count(), 1)
        self.assertEqual(Sale.objects.count(), 1)
        sale = Sale.objects.get()
        self.assertEqual(sale.customer, order.crm_customer)
        self.assertEqual(sale.motorbike, order.motorbike)
        self.assertEqual(sale.sale_price, order.total_amount)

    def test_customer_order_numbers_are_sequential_per_customer(self):
        second_available_bike = Motorbike.objects.create(
            model=self.model,
            color=Motorbike.Color.BLUE,
            year=2026,
            chassis_number='CH-AVAILABLE-2',
            engine_number='EN-AVAILABLE-2',
            price='275000.00',
            status=Motorbike.Status.AVAILABLE,
        )
        third_available_bike = Motorbike.objects.create(
            model=self.model,
            color=Motorbike.Color.WHITE,
            year=2026,
            chassis_number='CH-AVAILABLE-3',
            engine_number='EN-AVAILABLE-3',
            price='300000.00',
            status=Motorbike.Status.AVAILABLE,
        )

        self.register_customer('alice@example.com')
        alice = User.objects.get(username='alice@example.com')
        self.auth(alice)
        first_response = self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.available_bike.id,
                'payment_method': Order.PaymentMethod.MPESA,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        second_response = self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': second_available_bike.id,
                'payment_method': Order.PaymentMethod.BANK_TRANSFER,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED, first_response.data)
        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED, second_response.data)
        self.assertEqual(first_response.data['customer_order_number'], 1)
        self.assertEqual(second_response.data['customer_order_number'], 2)

        self.register_customer('bob@example.com')
        bob = User.objects.get(username='bob@example.com')
        self.auth(bob)
        bob_response = self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': third_available_bike.id,
                'payment_method': Order.PaymentMethod.CASH,
                'delivery_address': 'Main road',
                'phone': '255700000002',
            },
            format='json',
        )
        self.assertEqual(bob_response.status_code, status.HTTP_201_CREATED, bob_response.data)
        self.assertEqual(bob_response.data['customer_order_number'], 1)

    def test_customer_cannot_order_sold_bike(self):
        self.register_customer()
        user = User.objects.get(username='customer@example.com')
        self.auth(user)
        response = self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.sold_bike.id,
                'payment_method': Order.PaymentMethod.CASH,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_customer_only_sees_own_orders(self):
        self.register_customer('first@example.com')
        first = User.objects.get(username='first@example.com')
        self.auth(first)
        self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.available_bike.id,
                'payment_method': Order.PaymentMethod.CASH,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        self.register_customer('second@example.com')
        second = User.objects.get(username='second@example.com')
        self.auth(second)
        response = self.client.get('/api/shop/orders/')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 0)

    def test_staff_can_see_online_orders(self):
        self.register_customer()
        customer = User.objects.get(username='customer@example.com')
        self.auth(customer)
        self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.available_bike.id,
                'payment_method': Order.PaymentMethod.CASH,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        self.auth(self.staff)
        response = self.client.get('/api/orders/')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 1)

    def test_staff_can_see_online_order_as_crm_sale(self):
        self.register_customer()
        customer = User.objects.get(username='customer@example.com')
        self.auth(customer)
        self.client.post(
            '/api/shop/orders/',
            {
                'motorbike': self.available_bike.id,
                'payment_method': Order.PaymentMethod.CASH,
                'delivery_address': 'Main road',
                'phone': '255700000001',
            },
            format='json',
        )
        self.auth(self.staff)
        response = self.client.get('/api/sales/')
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['count'], 1)
        sale = response.data['results'][0]
        self.assertEqual(sale['customer_name'], 'Jane Buyer')
        self.assertIn('Boxer', sale['motorbike_name'])
    def test_customer_me_returns_onboarding_fields(self):
        self.register_customer()
        user = User.objects.get(username='customer@example.com')
        self.auth(user)

        response = self.client.get('/api/customers/me/')

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data['email'], 'customer@example.com')
        self.assertFalse(response.data['onboarding_completed'])
        self.assertIn('profile_picture', response.data)

    def test_customer_can_save_onboarding_answers(self):
        self.register_customer()
        user = User.objects.get(username='customer@example.com')
        self.auth(user)

        response = self.client.patch(
            '/api/customers/me/onboarding/',
            {
                'onboarding_completed': True,
                'use_case': 'Delivery business',
                'budget_range': '2M - 4M TZS',
                'preferred_brands': 'Honda, TVS',
                'preferred_features': ['Fuel efficiency', 'Durability'],
                'riding_experience': 'Intermediate',
                'heard_from': 'Instagram',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertTrue(response.data['onboarding_completed'])
        self.assertEqual(response.data['use_case'], 'Delivery business')
        self.assertEqual(response.data['preferred_features'], ['Fuel efficiency', 'Durability'])

        customer = user.customer_account.crm_customer
        customer.refresh_from_db()
        self.assertTrue(customer.onboarding_completed)
        self.assertEqual(customer.heard_from, 'Instagram')

