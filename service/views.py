from django.utils import timezone
from rest_framework import filters, generics

from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser

from .models import ServiceRecord, SparePart
from .serializers import ServiceRecordSerializer, SparePartSerializer


class ServiceRecordListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/service/records/ - list service records or create one."""

    serializer_class = ServiceRecordSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        'customer__first_name',
        'customer__last_name',
        'customer__phone',
        'motorbike__chassis_number',
    ]
    ordering_fields = ['created_at', 'status', 'service_type']

    def get_queryset(self):
        queryset = ServiceRecord.objects.select_related(
            'customer',
            'motorbike',
            'technician',
        ).all()
        record_status = self.request.query_params.get('status')
        service_type = self.request.query_params.get('service_type')
        technician = self.request.query_params.get('technician')

        if record_status:
            queryset = queryset.filter(status=record_status)
        if service_type:
            queryset = queryset.filter(service_type=service_type)
        if technician:
            queryset = queryset.filter(technician_id=technician)

        return queryset


class ServiceRecordDetailView(generics.RetrieveUpdateAPIView):
    """GET/PUT /api/service/records/<id>/ - retrieve or update one service record."""

    queryset = ServiceRecord.objects.select_related('customer', 'motorbike', 'technician').all()
    serializer_class = ServiceRecordSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'

    def perform_update(self, serializer):
        previous_status = self.get_object().status
        instance = serializer.save()
        if (
            previous_status != ServiceRecord.Status.COMPLETED
            and instance.status == ServiceRecord.Status.COMPLETED
            and not instance.completed_date
        ):
            instance.completed_date = timezone.localdate()
            instance.save(update_fields=['completed_date', 'updated_at'])


class SparePartListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/service/spare-parts/ - list spare parts or create one."""

    serializer_class = SparePartSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'part_number']
    ordering_fields = ['name', 'quantity_in_stock', 'unit_price']

    def get_queryset(self):
        queryset = SparePart.objects.select_related('service_record').all()
        service_record = self.request.query_params.get('service_record')

        if service_record:
            queryset = queryset.filter(service_record_id=service_record)

        return queryset


class SparePartDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/service/spare-parts/<id>/ - manage one spare part."""

    queryset = SparePart.objects.select_related('service_record').all()
    serializer_class = SparePartSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


