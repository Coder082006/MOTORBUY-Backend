from datetime import date, timedelta

from rest_framework import status
from rest_framework.test import APITestCase

from users.models import CustomUser
from .models import AdCampaign


class AdvertisingApiTests(APITestCase):
    def setUp(self):
        self.staff = CustomUser.objects.create_user(
            username='ads-admin',
            password='pass12345',
            role=CustomUser.Role.ADMIN,
        )
        self.client.force_authenticate(self.staff)

    def test_staff_can_create_list_update_and_delete_campaign(self):
        start = date.today()
        end = start + timedelta(days=30)

        create_response = self.client.post('/api/advertising/campaigns/', {
            'title': 'June Bike Awareness',
            'platform': AdCampaign.Platform.FACEBOOK,
            'status': AdCampaign.Status.ACTIVE,
            'budget': '500000.00',
            'amount_spent': '150000.00',
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'target_audience': 'Dar es Salaam riders',
            'description': 'Launch campaign for available bikes.',
            'leads_generated': 12,
        }, format='json')

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        campaign_id = create_response.data['id']
        self.assertEqual(create_response.data['platform'], 'facebook')
        self.assertEqual(create_response.data['created_by'], self.staff.id)

        list_response = self.client.get('/api/advertising/campaigns/?platform=facebook')
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data['count'], 1)

        update_response = self.client.put(f'/api/advertising/campaigns/{campaign_id}/', {
            **create_response.data,
            'status': AdCampaign.Status.PAUSED,
        }, format='json')
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data['status'], 'paused')

        delete_response = self.client.delete(f'/api/advertising/campaigns/{campaign_id}/')
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
