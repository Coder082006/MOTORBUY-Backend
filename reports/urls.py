from django.urls import path

from .views import (
    AdvertisingReportView,
    DashboardSummaryView,
    FinancingReportView,
    InventoryReportView,
    MarketingReportView,
    SalesReportView,
)


urlpatterns = [
    path('reports/dashboard/', DashboardSummaryView.as_view(), name='reports_dashboard'),
    path('reports/sales/', SalesReportView.as_view(), name='reports_sales'),
    path('reports/inventory/', InventoryReportView.as_view(), name='reports_inventory'),
    path('reports/financing/', FinancingReportView.as_view(), name='reports_financing'),
    path('reports/advertising/', AdvertisingReportView.as_view(), name='reports_advertising'),
    path('reports/marketing/', MarketingReportView.as_view(), name='reports_marketing'),
]
