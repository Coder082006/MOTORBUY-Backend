from rest_framework import status
from rest_framework.test import APITestCase

from customers.models import Customer
from users.models import CustomUser
from .models import LoanApplication, Payment


class FinancingApiTests(APITestCase):
    def setUp(self):
        self.staff = CustomUser.objects.create_user(
            username='finance-admin',
            password='pass12345',
            role=CustomUser.Role.ADMIN,
        )
        self.customer = Customer.objects.create(
            first_name='Juma',
            last_name='Kato',
            phone='0712111111',
            email='juma@example.com',
        )
        self.client.force_authenticate(self.staff)

    def test_staff_can_create_update_loan_and_record_payment(self):
        create_response = self.client.post('/api/financing/loans/', {
            'customer': self.customer.id,
            'loan_amount': '2000000.00',
            'down_payment': '500000.00',
            'interest_rate': '10.00',
            'duration_months': 12,
            'monthly_installment': '183333.33',
            'status': LoanApplication.Status.PENDING,
        }, format='json')

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        loan_id = create_response.data['id']
        self.assertEqual(create_response.data['customer_name'], self.customer.full_name)

        update_response = self.client.put(f'/api/financing/loans/{loan_id}/', {
            'customer': self.customer.id,
            'loan_amount': '2000000.00',
            'down_payment': '500000.00',
            'interest_rate': '10.00',
            'duration_months': 12,
            'monthly_installment': '183333.33',
            'status': LoanApplication.Status.ACTIVE,
        }, format='json')
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['status'], LoanApplication.Status.ACTIVE)

        payment_response = self.client.post('/api/financing/payments/', {
            'loan': loan_id,
            'amount': '183333.33',
            'method': Payment.Method.CASH,
            'status': Payment.Status.CONFIRMED,
            'notes': 'Counter payment.',
        }, format='json')
        self.assertEqual(payment_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(payment_response.data['customer_name'], self.customer.full_name)
