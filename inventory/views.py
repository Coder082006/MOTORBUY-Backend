from rest_framework import filters, generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from users.permissions import IsStaffUser

from .models import Motorbike, MotorbikeModel
from .serializers import MotorbikeModelSerializer, MotorbikeSerializer


class MotorbikeModelListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/inventory/models/ - list or create motorbike model templates."""

    queryset = MotorbikeModel.objects.all()
    serializer_class = MotorbikeModelSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]


class MotorbikeListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/inventory/ - list bikes in stock or add a new bike."""

    serializer_class = MotorbikeSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['model__brand', 'model__model_name', 'color', 'chassis_number']
    ordering_fields = ['price', 'created_at', 'status']

    def get_queryset(self):
        queryset = Motorbike.objects.select_related('model', 'added_by').all()
        status = self.request.query_params.get('status')
        brand = self.request.query_params.get('brand')

        if status:
            queryset = queryset.filter(status=status)
        if brand:
            queryset = queryset.filter(model__brand__iexact=brand)

        return queryset

    def perform_create(self, serializer):
        serializer.save(added_by=self.request.user)


class MotorbikeDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/inventory/<id>/ - retrieve, update, or delete one bike."""

    queryset = Motorbike.objects.select_related('model', 'added_by').all()
    serializer_class = MotorbikeSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    lookup_field = 'id'


