from django.db import transaction
from rest_framework import filters, generics

from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser

from inventory.models import Motorbike
from .models import Lead, Sale
from .serializers import LeadSerializer, SaleSerializer


class LeadListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/sales/leads/ - list leads or create a new sales lead."""

    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['customer__first_name', 'customer__last_name', 'customer__phone']
    ordering_fields = ['created_at', 'stage']

    def get_queryset(self):
        queryset = Lead.objects.select_related(
            'customer',
            'bike_interested',
            'assigned_to',
        ).all()
        stage = self.request.query_params.get('stage')
        assigned_to = self.request.query_params.get('assigned_to')

        if stage:
            queryset = queryset.filter(stage=stage)
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)

        return queryset


class LeadDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/sales/leads/<id>/ - manage one sales lead."""

    queryset = Lead.objects.select_related('customer', 'bike_interested', 'assigned_to').all()
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


class SaleListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/sales/ - list sales or create a confirmed sale."""

    serializer_class = SaleSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = Sale.objects.select_related(
            'lead',
            'customer',
            'motorbike',
            'salesperson',
        ).all()
        payment_method = self.request.query_params.get('payment_method')

        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        sale = serializer.save(salesperson=self.request.user)
        sale.motorbike.status = Motorbike.Status.SOLD
        sale.motorbike.save(update_fields=['status', 'updated_at'])


class SaleDetailView(generics.RetrieveUpdateAPIView):
    """GET/PUT /api/sales/<id>/ - retrieve or update one confirmed sale."""

    queryset = Sale.objects.select_related('lead', 'customer', 'motorbike', 'salesperson').all()
    serializer_class = SaleSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


