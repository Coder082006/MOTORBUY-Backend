from rest_framework import status
from rest_framework.test import APITestCase

from users.models import CustomUser


class ReportsApiTests(APITestCase):
    def setUp(self):
        self.staff = CustomUser.objects.create_user(
            username='reports-admin',
            password='pass12345',
            role=CustomUser.Role.ADMIN,
        )
        self.client.force_authenticate(self.staff)

    def test_staff_report_endpoints_respond(self):
        endpoints = [
            '/api/reports/dashboard/',
            '/api/reports/sales/',
            '/api/reports/financing/',
            '/api/reports/advertising/',
        ]

        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, status.HTTP_200_OK)
