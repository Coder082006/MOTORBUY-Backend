import base64
from datetime import datetime
from decimal import Decimal

from django.conf import settings
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from users.permissions import IsStaffUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LoanApplication, Payment
from .serializers import LoanApplicationSerializer, PaymentSerializer


class LoanListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/financing/loans/ - list loan applications or create one."""

    serializer_class = LoanApplicationSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = LoanApplication.objects.select_related(
            'customer',
            'sale',
            'approved_by',
        ).all()
        loan_status = self.request.query_params.get('status')
        customer = self.request.query_params.get('customer')

        if loan_status:
            queryset = queryset.filter(status=loan_status)
        if customer:
            queryset = queryset.filter(customer_id=customer)

        return queryset


class LoanDetailView(generics.RetrieveUpdateAPIView):
    """GET/PUT /api/financing/loans/<id>/ - retrieve or update one loan."""

    queryset = LoanApplication.objects.select_related('customer', 'sale', 'approved_by').all()
    serializer_class = LoanApplicationSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'


class PaymentListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/financing/payments/ - list payments or create one."""

    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = Payment.objects.select_related(
            'loan',
            'loan__customer',
            'confirmed_by',
        ).all()
        loan = self.request.query_params.get('loan')

        if loan:
            queryset = queryset.filter(loan_id=loan)

        return queryset


class MpesaSTKPushView(APIView):
    """POST /api/financing/mpesa/stk-push/ - request an M-Pesa STK push."""

    permission_classes = [IsAuthenticated, IsStaffUser]

    def post(self, request):
        try:
            import requests
        except ImportError:
            return Response(
                {'detail': 'The requests package is required for M-Pesa STK Push.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        loan_id = request.data.get('loan_id')
        phone = request.data.get('phone')
        amount = request.data.get('amount')

        if not loan_id or not phone or not amount:
            return Response(
                {'detail': 'loan_id, phone, and amount are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            loan = LoanApplication.objects.get(id=loan_id)
            amount_decimal = Decimal(str(amount))
        except LoanApplication.DoesNotExist:
            return Response(
                {'detail': 'Loan not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception:
            return Response(
                {'detail': 'Amount must be a valid number.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_response = requests.get(
            'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials',
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
            timeout=30,
        )
        if token_response.status_code != status.HTTP_200_OK:
            return Response(token_response.json(), status=token_response.status_code)

        access_token = token_response.json().get('access_token')
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password_text = f'{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}'
        password = base64.b64encode(password_text.encode()).decode()

        payload = {
            'BusinessShortCode': settings.MPESA_SHORTCODE,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(amount_decimal),
            'PartyA': phone,
            'PartyB': settings.MPESA_SHORTCODE,
            'PhoneNumber': phone,
            'CallBackURL': settings.MPESA_CALLBACK_URL,
            'AccountReference': f'LOAN-{loan.id}',
            'TransactionDesc': f'Loan payment for {loan.customer.full_name}',
        }
        stk_response = requests.post(
            'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest',
            json=payload,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=30,
        )
        return Response(stk_response.json(), status=stk_response.status_code)


class MpesaCallbackView(APIView):
    """POST /api/financing/mpesa/callback/ - receive Safaricom STK callback data."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        callback = request.data.get('Body', {}).get('stkCallback', {})
        result_code = callback.get('ResultCode')

        if result_code == 0:
            account_reference = callback.get('AccountReference', '')
            metadata_items = callback.get('CallbackMetadata', {}).get('Item', [])
            metadata = {item.get('Name'): item.get('Value') for item in metadata_items}

            loan_id = account_reference.replace('LOAN-', '', 1)
            try:
                loan = LoanApplication.objects.get(id=loan_id)
                Payment.objects.create(
                    loan=loan,
                    amount=metadata.get('Amount'),
                    method=Payment.Method.MPESA,
                    status=Payment.Status.CONFIRMED,
                    mpesa_transaction_id=metadata.get('MpesaReceiptNumber', ''),
                    mpesa_phone=str(metadata.get('PhoneNumber', '')),
                    notes='Created automatically from M-Pesa callback.',
                )
            except (LoanApplication.DoesNotExist, ValueError, TypeError):
                pass

        return Response(
            {'ResultCode': 0, 'ResultDesc': 'Accepted'},
            status=status.HTTP_200_OK,
        )


