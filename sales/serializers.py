from rest_framework import serializers

from .models import Lead, Sale


class LeadSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='customer.full_name')
    customer_phone = serializers.ReadOnlyField(source='customer.phone')
    bike_interested_name = serializers.SerializerMethodField()
    assigned_to_name = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_bike_interested_name(self, obj):
        if not obj.bike_interested:
            return None
        return str(obj.bike_interested)

    def get_assigned_to_name(self, obj):
        if not obj.assigned_to:
            return None
        return obj.assigned_to.get_full_name() or obj.assigned_to.username


class SaleSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='customer.full_name')
    motorbike_name = serializers.SerializerMethodField()
    salesperson_name = serializers.SerializerMethodField()

    class Meta:
        model = Sale
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'salesperson']

    def get_motorbike_name(self, obj):
        return str(obj.motorbike)

    def get_salesperson_name(self, obj):
        if not obj.salesperson:
            return None
        return obj.salesperson.get_full_name() or obj.salesperson.username


