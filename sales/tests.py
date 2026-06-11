from datetime import date

from rest_framework import status
from rest_framework.test import APITestCase

from customers.models import Customer
from inventory.models import Motorbike, MotorbikeModel
from users.models import CustomUser
from .models import Lead, Sale


class SalesApiTests(APITestCase):
    def setUp(self):
        self.staff = CustomUser.objects.create_user(
            username='sales-admin',
            password='pass12345',
            role=CustomUser.Role.ADMIN,
        )
        self.customer = Customer.objects.create(
            first_name='Asha',
            last_name='Moshi',
            phone='0712000000',
            email='asha@example.com',
        )
        self.model = MotorbikeModel.objects.create(
            brand='Yamaha',
            model_name='NMAX',
            engine_cc=155,
            bike_type='scooter',
        )
        self.bike = Motorbike.objects.create(
            model=self.model,
            color=Motorbike.Color.BLACK,
            year=2025,
            chassis_number='SALE-CH-001',
            engine_number='SALE-EN-001',
            price='3850000.00',
        )
        self.client.force_authenticate(self.staff)

    def test_staff_can_create_and_move_lead(self):
        response = self.client.post('/api/sales/leads/', {
            'customer': self.customer.id,
            'bike_interested': self.bike.id,
            'stage': Lead.Stage.INQUIRY,
            'assigned_to': self.staff.id,
            'notes': 'Interested from showroom.',
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lead_id = response.data['id']

        update_response = self.client.put(f'/api/sales/leads/{lead_id}/', {
            'customer': self.customer.id,
            'bike_interested': self.bike.id,
            'stage': Lead.Stage.NEGOTIATION,
            'assigned_to': self.staff.id,
            'notes': 'Negotiating price.',
        }, format='json')

        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['stage'], Lead.Stage.NEGOTIATION)

    def test_creating_sale_marks_motorbike_sold(self):
        lead = Lead.objects.create(
            customer=self.customer,
            bike_interested=self.bike,
            stage=Lead.Stage.CLOSED_WON,
            assigned_to=self.staff,
        )

        response = self.client.post('/api/sales/', {
            'lead': lead.id,
            'customer': self.customer.id,
            'motorbike': self.bike.id,
            'sale_price': '3850000.00',
            'payment_method': Sale.PaymentMethod.CASH,
            'sale_date': date.today().isoformat(),
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.bike.refresh_from_db()
        self.assertEqual(self.bike.status, Motorbike.Status.SOLD)
