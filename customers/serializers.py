from rest_framework import serializers

from .models import Customer


class CustomerSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    initials = serializers.ReadOnlyField()
    avatar_color = serializers.ReadOnlyField()
    has_photo = serializers.ReadOnlyField()
    assigned_to_name = serializers.SerializerMethodField()
    shop_orders = serializers.SerializerMethodField()
    sales_history = serializers.SerializerMethodField()
    leads_history = serializers.SerializerMethodField()
    loans_history = serializers.SerializerMethodField()
    payments_history = serializers.SerializerMethodField()
    service_history = serializers.SerializerMethodField()
    activity_summary = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by']

    def get_assigned_to_name(self, obj):
        if not obj.assigned_to:
            return None
        return obj.assigned_to.get_full_name() or obj.assigned_to.username

    def get_shop_orders(self, obj):
        from shop.models import Order

        return [
            {
                'id': order.id,
                'customer_order_number': order.customer_order_number,
                'motorbike': str(order.motorbike),
                'amount': order.total_amount,
                'status': order.status,
                'payment_method': order.payment_method,
                'transaction_id': order.transaction_id,
                'phone': order.phone,
                'delivery_address': order.delivery_address,
                'delivery_city': order.delivery_city,
                'delivery_region': order.delivery_region,
                'created_at': order.created_at,
            }
            for order in Order.objects.select_related('motorbike', 'motorbike__model')
            .filter(crm_customer=obj)
            .order_by('-created_at')[:20]
        ]

    def get_sales_history(self, obj):
        from sales.models import Sale

        return [
            {
                'id': sale.id,
                'motorbike': str(sale.motorbike),
                'sale_price': sale.sale_price,
                'payment_method': sale.payment_method,
                'sale_date': sale.sale_date,
                'salesperson_name': sale.salesperson.get_full_name() if sale.salesperson else None,
                'notes': sale.notes,
            }
            for sale in Sale.objects.select_related('motorbike', 'motorbike__model', 'salesperson')
            .filter(customer=obj)
            .order_by('-created_at')[:20]
        ]

    def get_leads_history(self, obj):
        from sales.models import Lead

        return [
            {
                'id': lead.id,
                'bike_interested': str(lead.bike_interested) if lead.bike_interested else None,
                'stage': lead.stage,
                'assigned_to_name': lead.assigned_to.get_full_name() if lead.assigned_to else None,
                'follow_up_date': lead.follow_up_date,
                'notes': lead.notes,
                'created_at': lead.created_at,
            }
            for lead in Lead.objects.select_related('bike_interested', 'bike_interested__model', 'assigned_to')
            .filter(customer=obj)
            .order_by('-created_at')[:20]
        ]

    def get_loans_history(self, obj):
        from financing.models import LoanApplication

        return [
            {
                'id': loan.id,
                'loan_amount': loan.loan_amount,
                'down_payment': loan.down_payment,
                'monthly_installment': loan.monthly_installment,
                'duration_months': loan.duration_months,
                'status': loan.status,
                'created_at': loan.created_at,
            }
            for loan in LoanApplication.objects.filter(customer=obj).order_by('-created_at')[:20]
        ]

    def get_payments_history(self, obj):
        from financing.models import Payment
        from shop.models import ShopPayment

        loan_payments = [
            {
                'id': payment.id,
                'source': 'financing',
                'amount': payment.amount,
                'method': payment.method,
                'status': payment.status,
                'transaction_id': payment.mpesa_transaction_id,
                'date': payment.payment_date,
            }
            for payment in Payment.objects.select_related('loan')
            .filter(loan__customer=obj)
            .order_by('-payment_date')[:20]
        ]
        shop_payments = [
            {
                'id': payment.id,
                'source': 'online_order',
                'amount': payment.amount,
                'method': payment.method,
                'status': payment.status,
                'transaction_id': payment.mpesa_transaction_id or payment.order.transaction_id,
                'date': payment.created_at,
            }
            for payment in ShopPayment.objects.select_related('order')
            .filter(order__crm_customer=obj)
            .order_by('-created_at')[:20]
        ]
        return sorted(loan_payments + shop_payments, key=lambda item: item['date'], reverse=True)[:20]

    def get_service_history(self, obj):
        from service.models import ServiceRecord

        return [
            {
                'id': record.id,
                'motorbike': str(record.motorbike),
                'service_type': record.service_type,
                'status': record.status,
                'total_cost': record.total_cost,
                'received_date': record.received_date,
                'completed_date': record.completed_date,
                'technician_name': record.technician.get_full_name() if record.technician else None,
            }
            for record in ServiceRecord.objects.select_related('motorbike', 'motorbike__model', 'technician')
            .filter(customer=obj)
            .order_by('-created_at')[:20]
        ]

    def get_activity_summary(self, obj):
        from financing.models import LoanApplication, Payment
        from sales.models import Lead, Sale
        from service.models import ServiceRecord
        from shop.models import Order, ShopPayment

        return {
            'orders_count': Order.objects.filter(crm_customer=obj).count(),
            'paid_orders_count': Order.objects.filter(crm_customer=obj, status__in=['paid', 'paid_demo']).count(),
            'sales_count': Sale.objects.filter(customer=obj).count(),
            'leads_count': Lead.objects.filter(customer=obj).count(),
            'loans_count': LoanApplication.objects.filter(customer=obj).count(),
            'service_records_count': ServiceRecord.objects.filter(customer=obj).count(),
            'online_payments_count': ShopPayment.objects.filter(order__crm_customer=obj).count(),
            'loan_payments_count': Payment.objects.filter(loan__customer=obj).count(),
        }

class CustomerMeSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    initials = serializers.ReadOnlyField()
    avatar_color = serializers.ReadOnlyField()
    has_photo = serializers.ReadOnlyField()

    class Meta:
        model = Customer
        fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'alt_phone',
            'region',
            'district',
            'address',
            'budget',
            'preferred_bike_type',
            'notes',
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
        read_only_fields = [
            'id',
            'first_name',
            'last_name',
            'full_name',
            'email',
            'phone',
            'budget',
            'created_at',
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


class CustomerOnboardingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            'onboarding_completed',
            'onboarding_skipped',
            'use_case',
            'budget_range',
            'preferred_brands',
            'preferred_features',
            'riding_experience',
            'heard_from',
            'alt_phone',
            'region',
            'district',
            'address',
            'preferred_bike_type',
            'notes',
        ]

    def update(self, instance, validated_data):
        instance.onboarding_completed = validated_data.get('onboarding_completed', True)
        instance.onboarding_skipped = validated_data.get('onboarding_skipped', False)
        for field in [
            'use_case',
            'budget_range',
            'preferred_brands',
            'preferred_features',
            'riding_experience',
            'heard_from',
            'alt_phone',
            'region',
            'district',
            'address',
            'preferred_bike_type',
            'notes',
        ]:
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.save()
        return instance
