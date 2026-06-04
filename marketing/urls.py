from django.urls import path

from .views import (
    PromotionDetailView,
    PromotionListCreateView,
    SMSCampaignDetailView,
    SMSCampaignListCreateView,
    SendSMSCampaignView,
)


urlpatterns = [
    path('marketing/sms/', SMSCampaignListCreateView.as_view(), name='sms_campaign_list_create'),
    path('marketing/sms/<int:id>/', SMSCampaignDetailView.as_view(), name='sms_campaign_detail'),
    path('marketing/sms/<int:id>/send/', SendSMSCampaignView.as_view(), name='send_sms_campaign'),
    path('marketing/promotions/', PromotionListCreateView.as_view(), name='promotion_list_create'),
    path('marketing/promotions/<int:id>/', PromotionDetailView.as_view(), name='promotion_detail'),
]
