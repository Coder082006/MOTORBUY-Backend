from django.urls import path

from .views import (
    AdCampaignDetailView,
    AdCampaignListCreateView,
    AdCampaignSummaryView,
    PublicSiteAdListView,
    SiteAdClickView,
    SiteAdDetailView,
    SiteAdImpressionView,
    SiteAdListCreateView,
    SiteAdSummaryView,
)


urlpatterns = [
    path('advertising/campaigns/', AdCampaignListCreateView.as_view(), name='ad_campaign_list_create'),
    path('advertising/campaigns/summary/', AdCampaignSummaryView.as_view(), name='ad_campaign_summary'),
    path('advertising/campaigns/<int:id>/', AdCampaignDetailView.as_view(), name='ad_campaign_detail'),

    # CRM-side management of storefront banners.
    path('advertising/site-ads/', SiteAdListCreateView.as_view(), name='site_ad_list_create'),
    path('advertising/site-ads/summary/', SiteAdSummaryView.as_view(), name='site_ad_summary'),
    path('advertising/site-ads/<int:id>/', SiteAdDetailView.as_view(), name='site_ad_detail'),

    # Public storefront serving + measurement.
    path('shop/ads/', PublicSiteAdListView.as_view(), name='shop_site_ads'),
    path('shop/ads/<int:id>/impression/', SiteAdImpressionView.as_view(), name='shop_site_ad_impression'),
    path('shop/ads/<int:id>/click/', SiteAdClickView.as_view(), name='shop_site_ad_click'),
]
