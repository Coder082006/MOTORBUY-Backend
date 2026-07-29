import base64
import logging
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.db import transaction
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from inventory.models import Motorbike
from users.auth_otp import otp_challenge_response, verify_login_otp
from users.permissions import IsAdminUser, IsCustomerUser, IsStaffUser

from .models import CartItem, Order, ProductReview, ShopPayment
from .serializers import (
    CartItemSerializer,
    ProductReviewSerializer,
    ShopCustomerSerializer,
    ShopLoginSerializer,
    ShopOrderSerializer,
    ShopProductSerializer,
    ShopProfileSerializer,
    ShopRegisterSerializer,
    StaffOrderSerializer,
    ensure_crm_sale_for_order,
    send_email_confirmation,
    send_sms_confirmation,
    token_response,
)

logger = logging.getLogger(__name__)


class ShopRegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ShopRegisterSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        account = serializer.save()
        return Response(
            token_response(account.user, request),
            status=status.HTTP_201_CREATED,
        )


class ShopLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = ShopLoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        return otp_challenge_response(serializer.validated_data['user'])


class ShopVerifyLoginOTPView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        return verify_login_otp(request, customer_serializer=ShopCustomerSerializer)


class ShopLogoutView(APIView):
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {'detail': 'Invalid refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'detail': 'Logged out successfully.'}, status=status.HTTP_205_RESET_CONTENT)


class ShopProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ShopProfileSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def get_object(self):
        return self.request.user


class ShopProductListView(generics.ListAPIView):
    serializer_class = ShopProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def get_queryset(self):
        queryset = Motorbike.objects.select_related('model').all()
        search = self.request.query_params.get('search')
        brand = self.request.query_params.get('brand')
        if search:
            queryset = queryset.filter(model__model_name__icontains=search) | queryset.filter(model__brand__icontains=search)
        if brand:
            queryset = queryset.filter(model__brand__iexact=brand)
        return queryset.order_by('-created_at')


class ShopProductDetailView(generics.RetrieveAPIView):
    serializer_class = ShopProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    lookup_field = 'id'

    def get_queryset(self):
        return Motorbike.objects.select_related('model').all()


class ShopCartListCreateView(generics.ListCreateAPIView):
    serializer_class = CartItemSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def get_queryset(self):
        return CartItem.objects.select_related(
            'customer_account',
            'motorbike',
            'motorbike__model',
        ).filter(customer_account__user=self.request.user)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ShopCartItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CartItemSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]
    lookup_field = 'id'

    def get_queryset(self):
        return CartItem.objects.filter(customer_account__user=self.request.user)


class ShopOrderListCreateView(generics.ListCreateAPIView):
    serializer_class = ShopOrderSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def get_queryset(self):
        return Order.objects.select_related(
            'customer_account',
            'crm_customer',
            'motorbike',
            'motorbike__model',
        ).prefetch_related('payments').filter(customer_account__user=self.request.user)

    def perform_create(self, serializer):
        # TODO: PAYMENT GATEWAY INTEGRATION POINT
        # Replace demo order creation with real payment verification before creating order
        serializer.save()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ShopOrderDetailView(generics.RetrieveAPIView):
    serializer_class = ShopOrderSerializer
    permission_classes = [IsAuthenticated, IsCustomerUser]
    lookup_field = 'id'

    def get_queryset(self):
        return Order.objects.select_related(
            'customer_account',
            'crm_customer',
            'motorbike',
            'motorbike__model',
        ).prefetch_related('payments').filter(customer_account__user=self.request.user)


class ShopOrderConfirmReceivedView(APIView):
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request, id):
        try:
            order = Order.objects.get(id=id, customer_account__user=request.user)
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        if order.status == Order.Status.CANCELLED:
            return Response({'detail': 'Cancelled orders cannot be confirmed.'}, status=status.HTTP_400_BAD_REQUEST)
        if order.status not in [
            Order.Status.PAID,
            Order.Status.PAID_DEMO,
            Order.Status.PROCESSING,
            Order.Status.OUT_FOR_DELIVERY,
            Order.Status.DELIVERED,
        ]:
            return Response({'detail': 'This order cannot be marked received yet.'}, status=status.HTTP_400_BAD_REQUEST)

        if order.status != Order.Status.DELIVERED:
            order.status = Order.Status.DELIVERED
            order.save(update_fields=['status', 'updated_at'])

        return Response(ShopOrderSerializer(order, context={'request': request}).data, status=status.HTTP_200_OK)


class ShopOrderReviewView(APIView):
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request, id):
        try:
            order = Order.objects.select_related('customer_account', 'crm_customer', 'motorbike').get(
                id=id,
                customer_account__user=request.user,
            )
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        if order.status != Order.Status.DELIVERED:
            return Response({'detail': 'You can review this motorbike after delivery is confirmed.'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ProductReviewSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        review, _ = ProductReview.objects.update_or_create(
            order=order,
            defaults={
                'customer_account': order.customer_account,
                'crm_customer': order.crm_customer,
                'motorbike': order.motorbike,
                'rating': serializer.validated_data['rating'],
                'comment': serializer.validated_data.get('comment', ''),
            },
        )
        return Response(ProductReviewSerializer(review, context={'request': request}).data, status=status.HTTP_200_OK)


class ShopProductReviewListView(generics.ListAPIView):
    serializer_class = ProductReviewSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def get_queryset(self):
        return ProductReview.objects.select_related(
            'customer_account',
            'crm_customer',
            'motorbike',
            'motorbike__model',
        ).filter(motorbike_id=self.kwargs['id'])

class ShopOrderCompleteDemoPaymentView(APIView):
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request, id):
        try:
            order = Order.objects.select_related(
                'customer_account',
                'crm_customer',
                'motorbike',
                'motorbike__model',
            ).prefetch_related('payments').get(id=id, customer_account__user=request.user)
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        if order.status == Order.Status.CANCELLED:
            return Response(
                {'detail': 'Cannot pay for a cancelled order.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if order.status not in [Order.Status.PAID, Order.Status.PAID_DEMO]:
            # TODO: PAYMENT GATEWAY INTEGRATION POINT
            # Replace demo order payment with real payment verification before marking paid

            # Commit the paid status + payment record on their own. This MUST NOT be
            # coupled to the CRM/SMS/email side-effects below: if one of those raised
            # inside the same transaction, the payment would roll back and the order
            # would stay "Pending" even though the customer saw a success screen.
            with transaction.atomic():
                order.status = Order.Status.PAID_DEMO
                order.payment_method = Order.PaymentMethod.DEMO
                order.transaction_id = order.transaction_id or f"DEMO-{uuid4().hex[:8].upper()}"
                order.save(update_fields=['status', 'payment_method', 'transaction_id', 'updated_at'])

                ShopPayment.objects.create(
                    order=order,
                    amount=order.total_amount,
                    method=Order.PaymentMethod.DEMO,
                    status=ShopPayment.Status.CONFIRMED,
                    mpesa_phone=request.data.get('phone') or order.phone,
                    raw_response={'demo': True, 'transaction_id': order.transaction_id},
                )

            # Post-payment side-effects. A failure here is logged but never undoes the
            # payment above, so a paid order can never revert to "Pending".
            try:
                with transaction.atomic():
                    ensure_crm_sale_for_order(order)
            except Exception:
                logger.exception("Failed to create CRM sale for paid order #%s", order.id)
            try:
                send_sms_confirmation(order)
            except Exception:
                logger.exception("Failed to send SMS confirmation for order #%s", order.id)
            try:
                send_email_confirmation(order)
            except Exception:
                logger.exception("Failed to send email confirmation for order #%s", order.id)

        serializer = ShopOrderSerializer(order, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)

class StaffOrderListView(generics.ListAPIView):
    serializer_class = StaffOrderSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]

    def get_queryset(self):
        queryset = Order.objects.select_related(
            'customer_account',
            'crm_customer',
            'motorbike',
            'motorbike__model',
        ).prefetch_related('payments')
        order_status = self.request.query_params.get('status')
        if order_status:
            queryset = queryset.filter(status=order_status)
        return queryset


class StaffOrderDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = StaffOrderSerializer
    permission_classes = [IsAuthenticated, IsStaffUser]
    lookup_field = 'id'

    def get_queryset(self):
        return Order.objects.select_related(
            'customer_account',
            'crm_customer',
            'motorbike',
            'motorbike__model',
        ).prefetch_related('payments')


class ShopOrderMpesaSTKPushView(APIView):
    permission_classes = [IsAuthenticated, IsCustomerUser]

    def post(self, request, id):
        try:
            order = Order.objects.get(id=id, customer_account__user=request.user)
        except Order.DoesNotExist:
            return Response({'detail': 'Order not found.'}, status=status.HTTP_404_NOT_FOUND)

        if order.status == Order.Status.CANCELLED:
            return Response(
                {'detail': 'Cannot pay for a cancelled order.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        phone = request.data.get('phone') or order.phone
        amount = Decimal(str(order.total_amount))
        payment = ShopPayment.objects.create(
            order=order,
            amount=amount,
            method=Order.PaymentMethod.MPESA,
            status=ShopPayment.Status.PENDING,
            mpesa_phone=phone,
        )

        try:
            import requests
        except ImportError:
            return Response(
                {
                    'detail': 'The requests package is required for M-Pesa STK Push.',
                    'payment_id': payment.id,
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        token_response_data = requests.get(
            'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials',
            auth=(settings.MPESA_CONSUMER_KEY, settings.MPESA_CONSUMER_SECRET),
            timeout=30,
        )
        if token_response_data.status_code != status.HTTP_200_OK:
            payment.raw_response = token_response_data.json()
            payment.status = ShopPayment.Status.FAILED
            payment.save(update_fields=['raw_response', 'status', 'updated_at'])
            return Response(token_response_data.json(), status=token_response_data.status_code)

        access_token = token_response_data.json().get('access_token')
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password_text = f'{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}'
        password = base64.b64encode(password_text.encode()).decode()
        payload = {
            'BusinessShortCode': settings.MPESA_SHORTCODE,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(amount),
            'PartyA': phone,
            'PartyB': settings.MPESA_SHORTCODE,
            'PhoneNumber': phone,
            'CallBackURL': getattr(settings, 'SHOP_MPESA_CALLBACK_URL', settings.MPESA_CALLBACK_URL),
            'AccountReference': f'ORDER-{order.id}',
            'TransactionDesc': f'Motorbuy order #{order.id}',
        }
        stk_response = requests.post(
            'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest',
            json=payload,
            headers={'Authorization': f'Bearer {access_token}'},
            timeout=30,
        )
        body = stk_response.json()
        payment.raw_response = body
        payment.mpesa_checkout_request_id = body.get('CheckoutRequestID', '')
        payment.save(update_fields=['raw_response', 'mpesa_checkout_request_id', 'updated_at'])
        return Response({'payment_id': payment.id, **body}, status=stk_response.status_code)


class ShopMpesaCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @transaction.atomic
    def post(self, request):
        callback = request.data.get('Body', {}).get('stkCallback', {})
        result_code = callback.get('ResultCode')
        checkout_request_id = callback.get('CheckoutRequestID', '')
        payment = ShopPayment.objects.filter(mpesa_checkout_request_id=checkout_request_id).select_related('order').first()
        if payment:
            payment.raw_response = request.data
            if result_code == 0:
                metadata_items = callback.get('CallbackMetadata', {}).get('Item', [])
                metadata = {item.get('Name'): item.get('Value') for item in metadata_items}
                payment.status = ShopPayment.Status.CONFIRMED
                payment.mpesa_transaction_id = metadata.get('MpesaReceiptNumber', '')
                payment.mpesa_phone = str(metadata.get('PhoneNumber', payment.mpesa_phone))
                payment.order.status = Order.Status.PAID
                payment.order.save(update_fields=['status', 'updated_at'])
            else:
                payment.status = ShopPayment.Status.FAILED
            payment.save()
        return Response({'ResultCode': 0, 'ResultDesc': 'Accepted'}, status=status.HTTP_200_OK)






