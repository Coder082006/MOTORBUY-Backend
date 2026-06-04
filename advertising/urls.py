from django.urls import path

from .views import AdCampaignDetailView, AdCampaignListCreateView


urlpatterns = [
    path('advertising/campaigns/', AdCampaignListCreateView.as_view(), name='ad_campaign_list_create'),
    path('advertising/campaigns/<int:id>/', AdCampaignDetailView.as_view(), name='ad_campaign_detail'),
]
