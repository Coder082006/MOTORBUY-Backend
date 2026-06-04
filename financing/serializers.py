from rest_framework import serializers

from .models import LoanApplication, Payment


class LoanApplicationSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='customer.full_name')
    customer_phone = serializers.ReadOnlyField(source='customer.phone')
    total_payable = serializers.ReadOnlyField()

    class Meta:
        model = LoanApplication
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class PaymentSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='loan.customer.full_name')

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['id', 'payment_date']
