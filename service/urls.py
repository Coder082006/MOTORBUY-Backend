from django.urls import path

from .views import (
    ServiceRecordDetailView,
    ServiceRecordListCreateView,
    SparePartDetailView,
    SparePartListCreateView,
)


urlpatterns = [
    path('service/records/', ServiceRecordListCreateView.as_view(), name='service_record_list_create'),
    path('service/records/<int:id>/', ServiceRecordDetailView.as_view(), name='service_record_detail'),
    path('service/spare-parts/', SparePartListCreateView.as_view(), name='spare_part_list_create'),
    path('service/spare-parts/<int:id>/', SparePartDetailView.as_view(), name='spare_part_detail'),
]
