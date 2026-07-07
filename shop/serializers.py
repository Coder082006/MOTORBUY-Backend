from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.utils import timezone
from uuid import uuid4
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from customers.models import Customer
from inventory.models import Motorbike
from inventory.serializers import MotorbikeModelSerializer
from sales.models import Lead, Sale

from .models import CartItem, CustomerAccount, Order, ProductReview, ShopPayment


CustomUser = get_user_model()


class ShopUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone']
        read_only_fields = fields


class ShopCustomerSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = Customer
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'region',
            'district',
            'address',
            'created_at',
            'profile_picture',
            'has_photo',
            'initials',
            'avatar_color',
            'onboarding_completed',
            'onboarding_skipped',
            'use_case',
            'budget_range',
            'preferred_brands',
            'preferred_features',
            'riding_experience',
            'heard_from',
        ]
        read_only_fields = ['id', 'full_name']


class ShopRegisterSerializer(serializers.Serializer):
    username = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=15)
    password = serializers.CharField(write_only=True)
    password2 = serializers.CharField(write_only=True)
    region = serializers.CharField(max_length=100, required=False, allow_blank=True)
    district = serializers.CharField(max_length=100, required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        username = attrs.get('username') or attrs['email']
        if CustomUser.objects.filter(username=username).exists():
            raise serializers.ValidationError({'username': 'A user with this username already exists.'})
        if CustomUser.objects.filter(email=attrs['email']).exists():
            raise serializers.ValidationError({'email': 'A user with this email already exists.'})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        username = validated_data.pop('username', '') or validated_data['email']
        region = validated_data.pop('region', '')
        district = validated_data.pop('district', '')
        address = validated_data.pop('address', '')

        user = CustomUser(
            username=username,
            email=validated_data['email'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            phone=validated_data['phone'],
            role=CustomUser.Role.CUSTOMER,
        )
        user.set_password(password)
        user.save()

        customer = Customer.objects.create(
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            email=validated_data['email'],
            phone=validated_data['phone'],
            region=region,
            district=district,
            address=address,
            status=Customer.Status.PROSPECT,
            customer_type=Customer.CustomerType.INDIVIDUAL,
        )
        account = CustomerAccount.objects.create(user=user, crm_customer=customer)
        return account


class ShopLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        request = self.context.get('request')
        username = attrs['username']
        password = attrs['password']
        user = authenticate(request, username=username, password=password)
        if user is None:
            user_by_email = CustomUser.objects.filter(email=username).first()
            if user_by_email:
                user = authenticate(request, username=user_by_email.username, password=password)
        if user is None:
            raise serializers.ValidationError({'detail': 'Invalid username or password.'})
        if not user.is_active:
            raise serializers.ValidationError({'detail': 'This account is disabled.'})
        if user.role != CustomUser.Role.CUSTOMER:
            raise serializers.ValidationError({'detail': 'Use staff login for staff accounts.'})
        attrs['user'] = user
        return attrs


class ShopProfileSerializer(serializers.ModelSerializer):
    customer = ShopCustomerSerializer(source='customer_account.crm_customer')

    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone', 'customer']
        read_only_fields = ['id', 'username', 'role']

    def update(self, instance, validated_data):
        account_data = validated_data.pop('customer_account', {})
        customer_data = account_data.get('crm_customer', {}) if account_data else {}
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if customer_data and hasattr(instance, 'customer_account'):
            customer = instance.customer_account.crm_customer
            for attr, value in customer_data.items():
                setattr(customer, attr, value)
            customer.save()
        return instance


class ProductReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='crm_customer.full_name')
    motorbike_name = serializers.SerializerMethodField()

    def get_motorbike_name(self, obj):
        return str(obj.motorbike.model)

    class Meta:
        model = ProductReview
        fields = [
            'id',
            'order',
            'motorbike',
            'motorbike_name',
            'customer_name',
            'rating',
            'comment',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'order', 'motorbike', 'motorbike_name', 'customer_name', 'created_at', 'updated_at']

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError('Rating must be between 1 and 5.')
        return value


class ShopProductSerializer(serializers.ModelSerializer):
    model_detail = MotorbikeModelSerializer(source='model', read_only=True)
    reviews = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    available_stock = serializers.SerializerMethodField()

    def get_reviews(self, obj):
        queryset = obj.shop_reviews.select_related('crm_customer', 'motorbike__model')[:5]
        return ProductReviewSerializer(queryset, many=True, context=self.context).data

    def get_average_rating(self, obj):
        reviews = list(obj.shop_reviews.all())
        if not reviews:
            return None
        return round(sum(review.rating for review in reviews) / len(reviews), 1)

    def get_available_stock(self, obj):
        return obj.stock_quantity if obj.status == Motorbike.Status.AVAILABLE else 0

    class Meta:
        model = Motorbike
        fields = ['id', 'model_detail', 'color', 'year', 'price', 'stock_quantity', 'available_stock', 'status', 'image', 'notes', 'average_rating', 'reviews']
        read_only_fields = fields


class CartItemSerializer(serializers.ModelSerializer):
    motorbike_detail = ShopProductSerializer(source='motorbike', read_only=True)

    class Meta:
        model = CartItem
        fields = ['id', 'motorbike', 'motorbike_detail', 'quantity', 'created_at', 'updated_at']
        read_only_fields = ['id', 'motorbike_detail', 'created_at', 'updated_at']

    def validate_motorbike(self, value):
        if value.status != Motorbike.Status.AVAILABLE or value.stock_quantity <= 0:
            raise serializers.ValidationError('This motorbike is not available for cart.')
        return value

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('Quantity must be at least 1.')
        return value

    def validate(self, attrs):
        motorbike = attrs.get('motorbike') or getattr(self.instance, 'motorbike', None)
        quantity = attrs.get('quantity') or getattr(self.instance, 'quantity', 1)
        if motorbike and quantity > motorbike.stock_quantity:
            raise serializers.ValidationError({
                'quantity': f'Only {motorbike.stock_quantity} unit(s) are available.'
            })
        return attrs

    def create(self, validated_data):
        account = self.context['request'].user.customer_account
        quantity = validated_data.get('quantity', 1)
        item, _ = CartItem.objects.get_or_create(
            customer_account=account,
            motorbike=validated_data['motorbike'],
            defaults={'quantity': quantity},
        )
        if not _:
            item.quantity = min(item.quantity + quantity, item.motorbike.stock_quantity)
            item.save(update_fields=['quantity', 'updated_at'])
        return item


class ShopPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShopPayment
        fields = [
            'id',
            'order',
            'amount',
            'method',
            'status',
            'mpesa_transaction_id',
            'mpesa_phone',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class ShopOrderSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(source='total_amount', max_digits=12, decimal_places=2, read_only=True)
    motorbike_name = serializers.SerializerMethodField()
    transaction_id = serializers.CharField(read_only=True)
    customer_order_number = serializers.IntegerField(read_only=True)
    motorbike_detail = ShopProductSerializer(source='motorbike', read_only=True)
    customer_name = serializers.ReadOnlyField(source='crm_customer.full_name')
    payments = ShopPaymentSerializer(many=True, read_only=True)
    review = ProductReviewSerializer(read_only=True)

    def get_motorbike_name(self, obj):
        return str(obj.motorbike.model)

    class Meta:
        model = Order
        fields = [
            'id',
            'motorbike',
            'motorbike_detail',
            'motorbike_name',
            'quantity',
            'customer_order_number',
            'customer_name',
            'status',
            'payment_method',
            'total_amount',
            'amount',
            'transaction_id',
            'delivery_address',
            'delivery_city',
            'delivery_region',
            'phone',
            'notes',
            'payments',
            'review',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'status', 'total_amount', 'amount', 'customer_order_number', 'transaction_id', 'customer_name', 'created_at', 'updated_at']

    def validate_motorbike(self, value):
        if value.status != Motorbike.Status.AVAILABLE or value.stock_quantity <= 0:
            raise serializers.ValidationError('This motorbike is not available for ordering.')
        return value

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError('Quantity must be at least 1.')
        return value

    def validate(self, attrs):
        motorbike = attrs.get('motorbike')
        quantity = attrs.get('quantity', 1)
        if motorbike and quantity > motorbike.stock_quantity:
            raise serializers.ValidationError({
                'quantity': f'Only {motorbike.stock_quantity} unit(s) are available.'
            })
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        request = self.context['request']
        account = request.user.customer_account
        motorbike = validated_data['motorbike']
        quantity = validated_data.get('quantity', 1)
        payment_method = validated_data.pop('payment_method', Order.PaymentMethod.DEMO)
        last_order = (
            Order.objects.filter(customer_account=account)
            .order_by('-customer_order_number')
            .first()
        )
        next_number = last_order.customer_order_number + 1 if last_order else 1
        order = Order.objects.create(
            customer_account=account,
            crm_customer=account.crm_customer,
            customer_order_number=next_number,
            total_amount=motorbike.price * quantity,
            status=Order.Status.PENDING,
            payment_method=payment_method,
            **validated_data,
        )
        motorbike.stock_quantity = max(motorbike.stock_quantity - quantity, 0)
        if motorbike.stock_quantity <= 0:
            motorbike.status = Motorbike.Status.RESERVED
            motorbike.save(update_fields=['stock_quantity', 'status', 'updated_at'])
        else:
            motorbike.save(update_fields=['stock_quantity', 'updated_at'])
        CartItem.objects.filter(customer_account=account, motorbike=motorbike).delete()
        return order


class StaffOrderSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(source='total_amount', max_digits=12, decimal_places=2, read_only=True)
    motorbike_name = serializers.SerializerMethodField()
    motorbike_detail = ShopProductSerializer(source='motorbike', read_only=True)
    customer = ShopCustomerSerializer(source='crm_customer', read_only=True)
    payments = ShopPaymentSerializer(many=True, read_only=True)

    def get_motorbike_name(self, obj):
        return str(obj.motorbike.model)

    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['id', 'customer_account', 'crm_customer', 'motorbike', 'customer_order_number', 'total_amount', 'amount', 'transaction_id', 'created_at', 'updated_at']

    def update(self, instance, validated_data):
        previous_status = instance.status
        instance = super().update(instance, validated_data)
        if instance.status == Order.Status.CANCELLED and previous_status != Order.Status.CANCELLED:
            instance.motorbike.stock_quantity += instance.quantity
            if instance.motorbike.status in [Motorbike.Status.RESERVED, Motorbike.Status.SOLD]:
                instance.motorbike.status = Motorbike.Status.AVAILABLE
            instance.motorbike.save(update_fields=['stock_quantity', 'status', 'updated_at'])
        return instance

def crm_payment_method_for_order(order):
    notes = (order.notes or '').lower()
    if 'm-pesa' in notes or 'mpesa' in notes:
        return Sale.PaymentMethod.MPESA
    if 'bank' in notes or 'card' in notes:
        return Sale.PaymentMethod.BANK_TRANSFER
    if order.payment_method == Order.PaymentMethod.INSTALLMENT:
        return Sale.PaymentMethod.INSTALLMENT
    if order.payment_method == Order.PaymentMethod.MPESA:
        return Sale.PaymentMethod.MPESA
    if order.payment_method == Order.PaymentMethod.BANK_TRANSFER:
        return Sale.PaymentMethod.BANK_TRANSFER
    return Sale.PaymentMethod.CASH


def ensure_crm_sale_for_order(order):
    lead, _ = Lead.objects.get_or_create(
        customer=order.crm_customer,
        bike_interested=order.motorbike,
        defaults={
            'stage': Lead.Stage.CLOSED_WON,
        'notes': f'Online order #{order.customer_order_number} created from shop checkout. Quantity: {order.quantity}.',
        },
    )
    if lead.stage != Lead.Stage.CLOSED_WON:
        lead.stage = Lead.Stage.CLOSED_WON
        lead.save(update_fields=['stage', 'updated_at'])

    sale, created = Sale.objects.get_or_create(
        lead=lead,
        defaults={
            'customer': order.crm_customer,
            'motorbike': order.motorbike,
            'sale_price': order.total_amount,
            'payment_method': crm_payment_method_for_order(order),
            'sale_date': timezone.localdate(order.created_at) if order.created_at else timezone.localdate(),
            'notes': (
                f'Online customer order #{order.customer_order_number}. '
                f'Global order #{order.id}. Reference: {order.transaction_id or "N/A"}.'
            ),
        },
    )
    if order.motorbike.stock_quantity <= 0 and (created or order.motorbike.status != Motorbike.Status.SOLD):
        order.motorbike.status = Motorbike.Status.SOLD
        order.motorbike.save(update_fields=['status', 'updated_at'])
    return sale

def token_response(user, request):
    refresh = RefreshToken.for_user(user)
    account = getattr(user, 'customer_account', None)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': ShopUserSerializer(user, context={'request': request}).data,
        'customer': ShopCustomerSerializer(account.crm_customer, context={'request': request}).data if account else None,
    }


def send_sms_confirmation(order):
    customer_name = order.crm_customer.full_name or order.customer_account.user.username
    message = (
        f"Dear {customer_name}, your order #{order.customer_order_number} "
        f"for {order.motorbike.model} has been confirmed. "
        f"Amount: TZS {order.total_amount}. "
        f"Transaction ID: {order.transaction_id}. "
        f"Thank you for shopping with us!"
    )
    # TODO: REAL SMS GATEWAY INTEGRATION POINT
    # Replace the line below with Africa's Talking or Twilio API call
    print(f"[SMS DEMO] To: {order.phone} | Message: {message}")


def send_email_confirmation(order):
    email = order.customer_account.user.email or order.crm_customer.email
    if not email:
        print(f"[EMAIL DEMO] Skipped order #{order.customer_order_number}: no email configured")
        return
    print(
        f"[EMAIL DEMO] To: {email} | Order #{order.customer_order_number} "
        f"confirmed | Transaction: {order.transaction_id}"
    )






