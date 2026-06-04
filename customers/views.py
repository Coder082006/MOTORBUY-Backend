from rest_framework import filters, generics, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from users.permissions import IsCustomerUser, IsStaffUser

from .models import Customer
from .serializers import CustomerMeSerializer, CustomerOnboardingSerializer, CustomerSerializer


class CustomerListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/customers/ - list customers or create a new customer."""

    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['first_name', 'last_name', 'phone', 'email', 'region']
    ordering_fields = ['created_at', 'first_name', 'status']

    def get_queryset(self):
        queryset = Customer.objects.all()
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class CustomerDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/customers/<id>/ - retrieve, update, or delete one customer."""

    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'




class CustomerMeView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/customers/me/ - customer ecommerce profile and photo upload."""

    serializer_class = CustomerMeSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]
    parser_classes = [MultiPartParser, FormParser]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        return self.request.user.customer_account.crm_customer


class CustomerOnboardingView(APIView):
    """PATCH /api/customers/me/onboarding/ - save first-login customer questionnaire."""

    permission_classes = [IsAuthenticated, IsCustomerUser]

    def patch(self, request):
        customer = request.user.customer_account.crm_customer
        serializer = CustomerOnboardingSerializer(customer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(CustomerMeSerializer(customer, context={'request': request}).data, status=status.HTTP_200_OK)

    def post(self, request):
        return self.patch(request)

