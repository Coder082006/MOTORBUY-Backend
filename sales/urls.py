from django.urls import path

from .views import (
    LeadDetailView,
    LeadListCreateView,
    SaleDetailView,
    SaleListCreateView,
)


urlpatterns = [
    path('sales/leads/', LeadListCreateView.as_view(), name='lead_list_create'),
    path('sales/leads/<int:id>/', LeadDetailView.as_view(), name='lead_detail'),
    path('sales/', SaleListCreateView.as_view(), name='sale_list_create'),
    path('sales/<int:id>/', SaleDetailView.as_view(), name='sale_detail'),
]
