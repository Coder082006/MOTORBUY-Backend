from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from advertising.models import AdCampaign
from customers.models import Customer
from financing.models import LoanApplication, Payment
from inventory.models import Motorbike, MotorbikeModel
from marketing.models import Promotion, SMSCampaign
from sales.models import Lead, Sale
from service.models import ServiceRecord, SparePart


User = get_user_model()


class AuthAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            password='admin-pass',
            role=User.Role.ADMIN,
            first_name='Admin',
        )
        self.sales_user = User.objects.create_user(
            username='sales',
            password='sales-pass',
            role=User.Role.SALES,
        )

    def test_login_returns_tokens_and_user_payload(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'admin', 'password': 'admin-pass'},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['username'], 'admin')

    def test_admin_can_register_staff_user(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'new-sales',
                'email': 'new-sales@example.com',
                'first_name': 'New',
                'last_name': 'Sales',
                'role': User.Role.SALES,
                'phone': '255700000001',
                'password': 'strong-pass-123',
                'password2': 'strong-pass-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='new-sales').exists())

    def test_non_admin_cannot_register_staff_user(self):
        self.client.force_authenticate(self.sales_user)

        response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'blocked',
                'password': 'strong-pass-123',
                'password2': 'strong-pass-123',
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CRMApiSmokeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='manager',
            password='manager-pass',
            role=User.Role.ADMIN,
        )
        self.client.force_authenticate(self.user)

    def test_core_crm_create_and_list_flow(self):
        customer_response = self.client.post(
            '/api/customers/',
            {
                'first_name': 'Asha',
                'last_name': 'Mrema',
                'email': 'asha@example.com',
                'phone': '255700111222',
                'status': Customer.Status.PROSPECT,
                'customer_type': Customer.CustomerType.INDIVIDUAL,
                'assigned_to': self.user.id,
            },
            format='json',
        )
        self.assertEqual(customer_response.status_code, status.HTTP_201_CREATED)
        customer_id = customer_response.data['id']

        model_response = self.client.post(
            '/api/inventory/models/',
            {
                'brand': 'Bajaj',
                'model_name': 'Boxer',
                'engine_cc': 150,
                'bike_type': 'commuter',
            },
            format='json',
        )
        self.assertEqual(model_response.status_code, status.HTTP_201_CREATED)
        model_id = model_response.data['id']

        bike_response = self.client.post(
            '/api/inventory/',
            {
                'model': model_id,
                'color': Motorbike.Color.RED,
                'year': 2026,
                'chassis_number': 'CHASSIS-001',
                'engine_number': 'ENGINE-001',
                'price': '3500000.00',
                'status': Motorbike.Status.AVAILABLE,
            },
            format='json',
        )
        self.assertEqual(bike_response.status_code, status.HTTP_201_CREATED)
        bike_id = bike_response.data['id']

        lead_response = self.client.post(
            '/api/sales/leads/',
            {
                'customer': customer_id,
                'bike_interested': bike_id,
                'stage': Lead.Stage.INQUIRY,
                'assigned_to': self.user.id,
                'notes': 'Walk-in inquiry.',
            },
            format='json',
        )
        self.assertEqual(lead_response.status_code, status.HTTP_201_CREATED)
        lead_id = lead_response.data['id']

        sale_response = self.client.post(
            '/api/sales/',
            {
                'lead': lead_id,
                'customer': customer_id,
                'motorbike': bike_id,
                'sale_price': '3400000.00',
                'payment_method': Sale.PaymentMethod.CASH,
                'sale_date': '2026-05-22',
            },
            format='json',
        )
        self.assertEqual(sale_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Motorbike.objects.get(id=bike_id).status, Motorbike.Status.SOLD)

        list_response = self.client.get('/api/customers/')
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)

    def test_financing_marketing_advertising_and_service_endpoints(self):
        customer = Customer.objects.create(first_name='Juma', last_name='Ali', phone='255700333444')
        model = MotorbikeModel.objects.create(
            brand='TVS',
            model_name='HLX',
            engine_cc=125,
            bike_type='commuter',
        )
        bike = Motorbike.objects.create(
            model=model,
            color=Motorbike.Color.BLACK,
            year=2026,
            chassis_number='CHASSIS-002',
            engine_number='ENGINE-002',
            price='3200000.00',
            added_by=self.user,
        )
        lead = Lead.objects.create(customer=customer, bike_interested=bike, assigned_to=self.user)
        sale = Sale.objects.create(
            lead=lead,
            customer=customer,
            motorbike=bike,
            salesperson=self.user,
            sale_price='3150000.00',
            payment_method=Sale.PaymentMethod.INSTALLMENT,
            sale_date=date(2026, 5, 22),
        )
        loan = LoanApplication.objects.create(
            customer=customer,
            sale=sale,
            loan_amount='2500000.00',
            down_payment='650000.00',
            duration_months=12,
            monthly_installment='230000.00',
        )

        payment_response = self.client.post(
            '/api/financing/payments/',
            {
                'loan': loan.id,
                'amount': '230000.00',
                'method': Payment.Method.CASH,
                'status': Payment.Status.CONFIRMED,
            },
            format='json',
        )
        self.assertEqual(payment_response.status_code, status.HTTP_201_CREATED)

        sms_response = self.client.post(
            '/api/marketing/sms/',
            {
                'title': 'May Offer',
                'message': 'Visit Motorbuy for offers.',
                'status': SMSCampaign.Status.DRAFT,
                'recipients': [customer.id],
            },
            format='json',
        )
        self.assertEqual(sms_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(sms_response.data['recipient_count'], 1)

        promotion_response = self.client.post(
            '/api/marketing/promotions/',
            {
                'title': 'Helmet Bundle',
                'description': 'Free helmet with selected bikes.',
                'discount_percentage': '5.00',
                'start_date': '2026-05-01',
                'end_date': '2026-05-31',
                'status': Promotion.Status.ACTIVE,
            },
            format='json',
        )
        self.assertEqual(promotion_response.status_code, status.HTTP_201_CREATED)

        campaign_response = self.client.post(
            '/api/advertising/campaigns/',
            {
                'title': 'Radio May Push',
                'platform': AdCampaign.Platform.RADIO,
                'status': AdCampaign.Status.ACTIVE,
                'budget': '500000.00',
                'amount_spent': '125000.00',
                'start_date': '2026-05-01',
                'end_date': '2026-05-31',
            },
            format='json',
        )
        self.assertEqual(campaign_response.status_code, status.HTTP_201_CREATED)

        service_response = self.client.post(
            '/api/service/records/',
            {
                'customer': customer.id,
                'motorbike': bike.id,
                'service_type': ServiceRecord.ServiceType.ROUTINE,
                'description': 'First service.',
                'service_cost': '25000.00',
                'parts_cost': '10000.00',
                'technician': self.user.id,
            },
            format='json',
        )
        self.assertEqual(service_response.status_code, status.HTTP_201_CREATED)

        part_response = self.client.post(
            '/api/service/spare-parts/',
            {
                'name': 'Oil filter',
                'part_number': 'OF-001',
                'quantity_in_stock': 12,
                'unit_price': '8000.00',
                'service_record': service_response.data['id'],
            },
            format='json',
        )
        self.assertEqual(part_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(SparePart.objects.filter(name='Oil filter').exists())

    def test_report_endpoints_return_successful_payloads(self):
        report_paths = [
            '/api/reports/dashboard/',
            '/api/reports/sales/',
            '/api/reports/inventory/',
            '/api/reports/financing/',
            '/api/reports/advertising/',
            '/api/reports/marketing/',
        ]

        for path in report_paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, status.HTTP_200_OK)

