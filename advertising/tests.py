from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from customers.models import Customer
from shop.models import CustomerAccount
from users.models import CustomUser
from .models import AdCampaign, SiteAd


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

    def test_campaign_spend_and_leads_round_trip_through_the_api(self):
        """The CRM form now posts these three fields, so they must persist."""
        start = date.today()
        response = self.client.post('/api/advertising/campaigns/', {
            'title': 'Radio push',
            'platform': AdCampaign.Platform.RADIO,
            'status': AdCampaign.Status.ACTIVE,
            'budget': '500000.00',
            'amount_spent': '300000.00',
            'leads_generated': 20,
            'start_date': start.isoformat(),
            'end_date': (start + timedelta(days=10)).isoformat(),
        }, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['amount_spent'], '300000.00')
        self.assertEqual(response.data['leads_generated'], 20)
        self.assertEqual(response.data['status'], 'active')
        self.assertEqual(response.data['cost_per_lead'], 15000)
        self.assertEqual(response.data['budget_remaining'], 200000)

    def test_campaign_summary_counts_every_campaign_beyond_the_first_page(self):
        start = date.today()
        for index in range(22):
            AdCampaign.objects.create(
                title=f'Campaign {index}',
                platform=AdCampaign.Platform.FACEBOOK,
                status=AdCampaign.Status.ACTIVE,
                budget='100000.00',
                amount_spent='40000.00',
                leads_generated=4,
                start_date=start,
                end_date=start + timedelta(days=5),
            )

        listed = self.client.get('/api/advertising/campaigns/')
        self.assertEqual(len(listed.data['results']), 20, 'expected a 20-record page')

        summary = self.client.get('/api/advertising/campaigns/summary/')
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data['total_campaigns'], 22)
        self.assertEqual(summary.data['total_budget'], 2200000)
        self.assertEqual(summary.data['total_spent'], 880000)
        self.assertEqual(summary.data['total_leads'], 88)
        self.assertEqual(summary.data['cost_per_lead'], 10000)

    def test_campaign_summary_is_zero_safe_when_empty(self):
        summary = self.client.get('/api/advertising/campaigns/summary/')

        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data['total_campaigns'], 0)
        self.assertEqual(summary.data['total_budget'], 0)
        self.assertEqual(summary.data['cost_per_lead'], 0)


# Smallest valid PNG, so ImageField validation runs against real image bytes.
PNG_BYTES = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06'
    b'\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05'
    b'\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
)


class SiteAdApiTests(APITestCase):
    """Storefront banners: CRM management plus public serving and measurement."""

    def setUp(self):
        self.today = date.today()
        self.admin = CustomUser.objects.create_user(
            username='site-ads-admin',
            password='pass12345',
            role=CustomUser.Role.ADMIN,
        )
        self.technician = CustomUser.objects.create_user(
            username='site-ads-tech',
            password='pass12345',
            role=CustomUser.Role.SERVICE,
        )

    def create_ad(self, **overrides):
        payload = {
            'title': 'December price cut',
            'headline': 'Save 400,000 TZS',
            'headline_sw': 'Okoa TZS 400,000',
            'body': 'Limited stock on 150cc commuters.',
            'cta_text': 'Shop the offer',
            'placement': SiteAd.Placement.BOTTOM_RIGHT,
            'status': SiteAd.Status.ACTIVE,
            'priority': '5',
            'start_date': (self.today - timedelta(days=1)).isoformat(),
            'end_date': (self.today + timedelta(days=7)).isoformat(),
            'link_url': '/',
            'dismissible': 'true',
            'image': SimpleUploadedFile('ad.png', PNG_BYTES, content_type='image/png'),
        }
        payload.update(overrides)
        return self.client.post('/api/advertising/site-ads/', payload, format='multipart')

    def served_ids(self):
        return [item['id'] for item in self.client.get('/api/shop/ads/').data]

    def test_admin_can_create_advert_and_it_reports_live(self):
        self.client.force_authenticate(self.admin)
        response = self.create_ad()

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['schedule_state'], 'live')
        self.assertEqual(response.data['created_by'], self.admin.id)

    def test_end_date_before_start_date_is_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.create_ad(
            start_date=self.today.isoformat(),
            end_date=(self.today - timedelta(days=3)).isoformat(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('end_date', response.data)

    def test_unrelated_staff_role_cannot_manage_adverts(self):
        self.client.force_authenticate(self.technician)

        self.assertEqual(
            self.client.get('/api/advertising/site-ads/').status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(self.create_ad().status_code, status.HTTP_403_FORBIDDEN)

    def test_anonymous_shopper_is_served_advert_without_private_fields(self):
        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad().data['id']
        self.client.force_authenticate(user=None)

        response = self.client.get('/api/shop/ads/?placement=bottom_right')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        served = [item for item in response.data if item['id'] == ad_id]
        self.assertEqual(len(served), 1, response.data)

        # Nothing commercially sensitive may reach an unauthenticated browser.
        for private_field in ('impressions', 'clicks', 'campaign', 'priority', 'status'):
            self.assertNotIn(private_field, served[0])

        self.assertEqual(served[0]['headline_sw'], 'Okoa TZS 400,000')
        self.assertEqual(served[0]['target_url'], '/')

    def test_impression_and_click_are_counted(self):
        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad().data['id']
        self.client.force_authenticate(user=None)

        impression = self.client.post(f'/api/shop/ads/{ad_id}/impression/')
        click = self.client.post(f'/api/shop/ads/{ad_id}/click/')

        self.assertEqual(impression.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(click.status_code, status.HTTP_200_OK)
        self.assertEqual(click.data['target_url'], '/')

        ad = SiteAd.objects.get(id=ad_id)
        self.assertEqual(ad.impressions, 1)
        self.assertEqual(ad.clicks, 1)
        self.assertEqual(ad.click_through_rate, 100.0)

    def test_expired_and_paused_adverts_stop_serving(self):
        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad().data['id']
        self.client.force_authenticate(user=None)

        self.assertIn(ad_id, self.served_ids())

        SiteAd.objects.filter(id=ad_id).update(
            end_date=self.today - timedelta(days=1),
        )
        self.assertNotIn(ad_id, self.served_ids())
        self.assertEqual(SiteAd.objects.get(id=ad_id).schedule_state, 'expired')

        SiteAd.objects.filter(id=ad_id).update(
            end_date=self.today + timedelta(days=7),
            status=SiteAd.Status.PAUSED,
        )
        self.assertNotIn(ad_id, self.served_ids())

    def test_higher_priority_advert_is_served_first(self):
        self.client.force_authenticate(self.admin)
        low_id = self.create_ad(title='Low', priority='1').data['id']
        high_id = self.create_ad(title='High', priority='9').data['id']
        self.client.force_authenticate(user=None)

        self.assertEqual(self.served_ids()[:2], [high_id, low_id])

    def make_shopper(self, username, email):
        """A shop customer: auth user + CRM customer + the account linking them."""
        user = CustomUser.objects.create_user(
            username=username,
            password='pass12345',
            role=CustomUser.Role.CUSTOMER,
            email=email,
        )
        customer = Customer.objects.create(
            first_name=username,
            last_name='Shopper',
            phone='255700000000',
            email=email,
        )
        CustomerAccount.objects.create(user=user, crm_customer=customer)
        return user, customer

    def test_audience_everyone_is_visible_to_signed_out_visitors(self):
        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad(audience=SiteAd.Audience.EVERYONE).data['id']
        self.client.force_authenticate(user=None)

        self.assertIn(ad_id, self.served_ids())

    def test_logged_in_audience_is_hidden_from_signed_out_visitors(self):
        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad(audience=SiteAd.Audience.LOGGED_IN).data['id']

        self.client.force_authenticate(user=None)
        self.assertNotIn(ad_id, self.served_ids())

        shopper, _ = self.make_shopper('shopper_any', 'any@motorbuy.test')
        self.client.force_authenticate(shopper)
        self.assertIn(ad_id, self.served_ids())

    def test_specific_audience_reaches_only_the_chosen_customers(self):
        targeted_user, targeted_customer = self.make_shopper('shopper_a', 'a@motorbuy.test')
        other_user, _ = self.make_shopper('shopper_b', 'b@motorbuy.test')

        self.client.force_authenticate(self.admin)
        response = self.create_ad(
            audience=SiteAd.Audience.SPECIFIC,
            recipients=[targeted_customer.id],
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        ad_id = response.data['id']
        self.assertEqual(response.data['recipient_count'], 1)

        # The chosen customer sees it.
        self.client.force_authenticate(targeted_user)
        self.assertIn(ad_id, self.served_ids())

        # Another signed-in customer does not.
        self.client.force_authenticate(other_user)
        self.assertNotIn(ad_id, self.served_ids())

        # Nor does a signed-out visitor.
        self.client.force_authenticate(user=None)
        self.assertNotIn(ad_id, self.served_ids())

    def test_specific_audience_requires_at_least_one_customer(self):
        self.client.force_authenticate(self.admin)
        response = self.create_ad(audience=SiteAd.Audience.SPECIFIC)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('recipients', response.data)

    def test_switching_away_from_specific_clears_the_recipient_list(self):
        _, customer = self.make_shopper('shopper_c', 'c@motorbuy.test')

        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad(
            audience=SiteAd.Audience.SPECIFIC,
            recipients=[customer.id],
        ).data['id']

        response = self.client.patch(
            f'/api/advertising/site-ads/{ad_id}/',
            {'audience': SiteAd.Audience.EVERYONE},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(SiteAd.objects.get(id=ad_id).recipients.count(), 0)

    def test_targeted_advert_is_not_duplicated_for_multi_recipient_lists(self):
        user_a, customer_a = self.make_shopper('shopper_d', 'd@motorbuy.test')
        _, customer_b = self.make_shopper('shopper_e', 'e@motorbuy.test')

        self.client.force_authenticate(self.admin)
        ad_id = self.create_ad(
            audience=SiteAd.Audience.SPECIFIC,
            recipients=[customer_a.id, customer_b.id],
        ).data['id']

        self.client.force_authenticate(user_a)
        self.assertEqual(self.served_ids().count(ad_id), 1)

    def test_stale_token_is_ignored_rather_than_rejected(self):
        self.client.force_authenticate(self.admin)
        self.create_ad(audience=SiteAd.Audience.EVERYONE)
        self.client.force_authenticate(user=None)

        response = self.client.get(
            '/api/shop/ads/',
            HTTP_AUTHORIZATION='Bearer not-a-real-token',
        )

        # A junk token must degrade to anonymous, never 401 a public page.
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_summary_counts_every_advert_beyond_the_first_page(self):
        """The list endpoint paginates at 20; the summary must not."""
        self.client.force_authenticate(self.admin)
        for index in range(23):
            self.assertEqual(
                self.create_ad(title=f'Advert {index}').status_code,
                status.HTTP_201_CREATED,
            )
        SiteAd.objects.update(impressions=10, clicks=2)

        listed = self.client.get('/api/advertising/site-ads/')
        self.assertEqual(len(listed.data['results']), 20, 'expected a 20-record page')

        summary = self.client.get('/api/advertising/site-ads/summary/')
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data['total_ads'], 23)
        self.assertEqual(summary.data['live_now'], 23)
        self.assertEqual(summary.data['total_impressions'], 230)
        self.assertEqual(summary.data['total_clicks'], 46)
        self.assertEqual(summary.data['click_through_rate'], 20.0)

    def test_advert_summary_is_role_restricted(self):
        self.client.force_authenticate(self.technician)
        self.assertEqual(
            self.client.get('/api/advertising/site-ads/summary/').status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_bike_link_takes_precedence_over_url(self):
        from inventory.models import Motorbike, MotorbikeModel

        model = MotorbikeModel.objects.create(
            brand='Bajaj', model_name='Boxer', engine_cc=150, bike_type='commuter',
        )
        bike = Motorbike.objects.create(
            model=model,
            color=Motorbike.Color.RED,
            year=2026,
            chassis_number='CH-AD-1',
            engine_number='EN-AD-1',
            price='2500000.00',
        )

        self.client.force_authenticate(self.admin)
        response = self.create_ad(link_bike=bike.id, link_url='https://example.com')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data['target_url'], f'/purchase/{bike.id}')
