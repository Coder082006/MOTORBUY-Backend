from django.conf import settings
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Promotion, SMSCampaign
from .serializers import PromotionSerializer, SMSCampaignSerializer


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
            recipient.phone
            for recipient in campaign.recipients.all()
            if recipient.phone
        ]
        if not phone_numbers:
            return Response(
                {'detail': 'This campaign has no recipient phone numbers.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            africastalking.initialize(
                settings.AFRICASTALKING_USERNAME,
                settings.AFRICASTALKING_API_KEY,
            )
            sms = africastalking.SMS
            response = sms.send(
                campaign.message,
                phone_numbers,
                sender_id=settings.AFRICASTALKING_SENDER_ID,
            )
            campaign.status = SMSCampaign.Status.SENT
            campaign.sent_at = timezone.now()
            campaign.total_sent = len(phone_numbers)
            campaign.total_failed = 0
            campaign.save(update_fields=['status', 'sent_at', 'total_sent', 'total_failed'])

            return Response(
                {
                    'detail': 'SMS campaign sent successfully.',
                    'recipients': len(phone_numbers),
                    'response': response,
                },
                status=status.HTTP_200_OK,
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


