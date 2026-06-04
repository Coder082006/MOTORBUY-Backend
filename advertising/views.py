from rest_framework import filters, generics
from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser

from .models import AdCampaign
from .serializers import AdCampaignSerializer


class AdCampaignListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/advertising/campaigns/ - list campaigns or create one."""

    serializer_class = AdCampaignSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'platform', 'status']
    ordering_fields = ['created_at', 'budget', 'leads_generated', 'amount_spent']

    def get_queryset(self):
        queryset = AdCampaign.objects.select_related('created_by').all()
        campaign_status = self.request.query_params.get('status')
        platform = self.request.query_params.get('platform')

        if campaign_status:
            queryset = queryset.filter(status=campaign_status)
        if platform:
            queryset = queryset.filter(platform=platform)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AdCampaignDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/advertising/campaigns/<id>/ - manage one campaign."""

    queryset = AdCampaign.objects.select_related('created_by').all()
    serializer_class = AdCampaignSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


