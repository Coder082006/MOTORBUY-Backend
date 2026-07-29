from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from rest_framework import filters, generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from users.permissions import IsAdminOrAdvertising, IsStaffUser

from .models import AdCampaign, SiteAd
from .serializers import AdCampaignSerializer, PublicSiteAdSerializer, SiteAdSerializer


class OptionalJWTAuthentication(JWTAuthentication):
    """Identify the shopper when a valid token is sent, stay anonymous otherwise.

    The storefront advert feed is public, so a stale or malformed token must
    leave the caller anonymous rather than fail the request with a 401.
    """

    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except Exception:
            return None


def live_site_ads():
    """Adverts live by schedule, ignoring who is looking. Best first.

    Serving state is derived from the schedule rather than a hand-flipped flag,
    so an advert starts and stops on its own dates.
    """
    today = timezone.localdate()
    return (
        SiteAd.objects.filter(
            status=SiteAd.Status.ACTIVE,
            start_date__lte=today,
            end_date__gte=today,
        )
        .exclude(image='')
        .select_related('link_bike')
        .order_by('-priority', '-created_at')
    )


def ads_for_viewer(user):
    """Live adverts narrowed to the ones this particular viewer may see.

    - signed-out visitor  -> only 'everyone' adverts
    - signed-in customer  -> 'everyone', 'logged_in', and adverts targeted at them
    - signed-in non-customer (staff) -> 'everyone' and 'logged_in'
    """
    queryset = live_site_ads()

    if user is None or not user.is_authenticated:
        return queryset.filter(audience=SiteAd.Audience.EVERYONE)

    visible = Q(audience=SiteAd.Audience.EVERYONE) | Q(audience=SiteAd.Audience.LOGGED_IN)

    account = getattr(user, 'customer_account', None)
    if account is not None:
        visible |= Q(
            audience=SiteAd.Audience.SPECIFIC,
            recipients__id=account.crm_customer_id,
        )

    # distinct() because the recipients join can duplicate rows.
    return queryset.filter(visible).distinct()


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


class AdCampaignSummaryView(APIView):
    """GET /api/advertising/campaigns/summary/ - totals across every campaign.

    The list endpoint is paginated at 20, so summing it in the browser silently
    ignores everything past the first page. These totals are computed by the
    database over the full table instead.
    """

    permission_classes = [IsAuthenticated, IsStaffUser]

    def get(self, request):
        totals = AdCampaign.objects.aggregate(
            total_campaigns=Count('id'),
            total_budget=Sum('budget'),
            total_spent=Sum('amount_spent'),
            total_leads=Sum('leads_generated'),
        )
        total_spent = totals['total_spent'] or 0
        total_leads = totals['total_leads'] or 0

        return Response({
            'total_campaigns': totals['total_campaigns'] or 0,
            'total_budget': totals['total_budget'] or 0,
            'total_spent': total_spent,
            'total_leads': total_leads,
            'cost_per_lead': 0 if not total_leads else round(total_spent / total_leads, 2),
        })


class SiteAdSummaryView(APIView):
    """GET /api/advertising/site-ads/summary/ - totals across every storefront advert."""

    permission_classes = [IsAuthenticated, IsAdminOrAdvertising]

    def get(self, request):
        totals = SiteAd.objects.aggregate(
            total_ads=Count('id'),
            total_impressions=Sum('impressions'),
            total_clicks=Sum('clicks'),
        )
        total_impressions = totals['total_impressions'] or 0
        total_clicks = totals['total_clicks'] or 0

        return Response({
            'total_ads': totals['total_ads'] or 0,
            'live_now': live_site_ads().count(),
            'total_impressions': total_impressions,
            'total_clicks': total_clicks,
            'click_through_rate': (
                0 if not total_impressions
                else round((total_clicks / total_impressions) * 100, 2)
            ),
        })


class SiteAdListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/advertising/site-ads/ - list or create storefront banners."""

    serializer_class = SiteAdSerializer
    permission_classes = [IsAuthenticated, IsAdminOrAdvertising]
    parser_classes = [MultiPartParser, FormParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'headline', 'body']
    ordering_fields = ['created_at', 'priority', 'impressions', 'clicks', 'start_date']

    def get_queryset(self):
        queryset = SiteAd.objects.select_related('created_by', 'campaign', 'link_bike')
        ad_status = self.request.query_params.get('status')
        placement = self.request.query_params.get('placement')

        if ad_status:
            queryset = queryset.filter(status=ad_status)
        if placement:
            queryset = queryset.filter(placement=placement)

        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class SiteAdDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/PATCH/DELETE /api/advertising/site-ads/<id>/ - manage one banner."""

    queryset = SiteAd.objects.select_related('created_by', 'campaign', 'link_bike')
    serializer_class = SiteAdSerializer
    permission_classes = [IsAuthenticated, IsAdminOrAdvertising]
    parser_classes = [MultiPartParser, FormParser]
    lookup_field = 'id'


class PublicSiteAdListView(generics.ListAPIView):
    """GET /api/shop/ads/ - public banners for the storefront.

    Open to anonymous shoppers, so it never exposes budget or spend data and
    is not paginated: the storefront asks for one slot at a time. When a valid
    token is sent the viewer is identified, which is what makes adverts aimed
    at specific customers possible.
    """

    serializer_class = PublicSiteAdSerializer
    permission_classes = [AllowAny]
    authentication_classes = [OptionalJWTAuthentication]
    pagination_class = None

    def get_queryset(self):
        queryset = ads_for_viewer(self.request.user)
        placement = self.request.query_params.get('placement')
        if placement:
            queryset = queryset.filter(placement=placement)
        return queryset[:5]


class SiteAdImpressionView(APIView):
    """POST /api/shop/ads/<id>/impression/ - record that a shopper saw the ad."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, id):
        # F() keeps concurrent page loads from overwriting each other's count.
        updated = SiteAd.objects.filter(id=id).update(impressions=F('impressions') + 1)
        if not updated:
            return Response({'detail': 'Ad not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SiteAdClickView(APIView):
    """POST /api/shop/ads/<id>/click/ - record a click and return the destination."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, id):
        ad = SiteAd.objects.select_related('link_bike').filter(id=id).first()
        if ad is None:
            return Response({'detail': 'Ad not found.'}, status=status.HTTP_404_NOT_FOUND)

        SiteAd.objects.filter(id=id).update(clicks=F('clicks') + 1)
        return Response({'target_url': ad.target_url}, status=status.HTTP_200_OK)
