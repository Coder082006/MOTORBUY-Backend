from django.conf import settings
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Promotion, SMSCampaign
from .serializers import PromotionSerializer, SMSCampaignSerializer


def normalize_sms_phone_number(phone):
    digits = ''.join(char for char in str(phone).strip() if char.isdigit())
    if not digits:
        return ''
    if digits.startswith('255'):
        return f'+{digits}'
    if digits.startswith('0') and len(digits) >= 10:
        return f'+255{digits[1:]}'
    if len(digits) == 9:
        return f'+255{digits}'
    return f'+{digits}' if str(phone).strip().startswith('+') else digits


class SMSCampaignListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/marketing/sms/ - list SMS campaigns or create one."""

    serializer_class = SMSCampaignSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = SMSCampaign.objects.prefetch_related('recipients').select_related('created_by')
        campaign_status = self.request.query_params.get('status')

        if campaign_status:
            queryset = queryset.filter(status=campaign_status)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class SMSCampaignDetailView(generics.RetrieveUpdateAPIView):
    """GET/PUT /api/marketing/sms/<id>/ - retrieve or update one SMS campaign."""

    queryset = SMSCampaign.objects.prefetch_related('recipients').select_related('created_by')
    serializer_class = SMSCampaignSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


class SendSMSCampaignView(APIView):
    """POST /api/marketing/sms/<id>/send/ - send one campaign through Africa's Talking."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def post(self, request, id):
        try:
            import africastalking
        except ImportError:
            return Response(
                {'detail': "The africastalking package is required to send SMS campaigns."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            campaign = SMSCampaign.objects.prefetch_related('recipients').get(id=id)
        except SMSCampaign.DoesNotExist:
            return Response(
                {'detail': 'SMS campaign not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        phone_numbers = [
            normalized
            for normalized in (
                normalize_sms_phone_number(recipient.phone)
                for recipient in campaign.recipients.all()
            )
            if normalized
        ]
        if not phone_numbers:
            return Response(
                {'detail': 'This campaign has no recipient phone numbers.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not settings.AFRICASTALKING_USERNAME or not settings.AFRICASTALKING_API_KEY:
            return Response(
                {'detail': "Africa's Talking username and API key are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            africastalking.initialize(
                settings.AFRICASTALKING_USERNAME,
                settings.AFRICASTALKING_API_KEY,
            )
            sms = africastalking.SMS
            send_options = {}
            if settings.AFRICASTALKING_SENDER_ID:
                send_options['sender_id'] = settings.AFRICASTALKING_SENDER_ID

            response = sms.send(
                campaign.message,
                phone_numbers,
                **send_options,
            )
            recipients_response = response.get('SMSMessageData', {}).get('Recipients', [])
            successful_recipients = [
                item
                for item in recipients_response
                if str(item.get('status', '')).lower() == 'success'
            ]
            failed_count = max(len(phone_numbers) - len(successful_recipients), 0)
            if not successful_recipients:
                campaign.status = SMSCampaign.Status.FAILED
                campaign.total_sent = 0
                campaign.total_failed = len(phone_numbers)
                campaign.save(update_fields=['status', 'total_sent', 'total_failed'])
                return Response(
                    {
                        'detail': 'SMS campaign failed.',
                        'recipients': len(phone_numbers),
                        'phone_numbers': phone_numbers,
                        'response': response,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            campaign.status = (
                SMSCampaign.Status.SENT
                if failed_count == 0
                else SMSCampaign.Status.FAILED
            )
            campaign.sent_at = timezone.now()
            campaign.total_sent = len(successful_recipients)
            campaign.total_failed = failed_count
            campaign.save(update_fields=['status', 'sent_at', 'total_sent', 'total_failed'])

            return Response(
                {
                    'detail': (
                        'SMS campaign sent successfully.'
                        if failed_count == 0
                        else 'SMS campaign partially failed.'
                    ),
                    'recipients': len(phone_numbers),
                    'total_sent': campaign.total_sent,
                    'total_failed': campaign.total_failed,
                    'phone_numbers': phone_numbers,
                    'response': response,
                },
                status=status.HTTP_200_OK if failed_count == 0 else status.HTTP_400_BAD_REQUEST,
            )
        except Exception as exc:
            campaign.status = SMSCampaign.Status.FAILED
            campaign.total_failed = len(phone_numbers)
            campaign.save(update_fields=['status', 'total_failed'])
            return Response(
                {'detail': 'SMS campaign failed.', 'error': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )


class PromotionListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/marketing/promotions/ - list promotions or create one."""

    serializer_class = PromotionSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = Promotion.objects.select_related('created_by')
        promotion_status = self.request.query_params.get('status')

        if promotion_status:
            queryset = queryset.filter(status=promotion_status)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class PromotionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/marketing/promotions/<id>/ - manage one promotion."""

    queryset = Promotion.objects.select_related('created_by')
    serializer_class = PromotionSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


