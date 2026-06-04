from rest_framework import serializers

from .models import ServiceRecord, SparePart


class ServiceRecordSerializer(serializers.ModelSerializer):
    customer_name = serializers.ReadOnlyField(source='customer.full_name')
    customer_phone = serializers.ReadOnlyField(source='customer.phone')
    technician_name = serializers.SerializerMethodField()
    total_cost = serializers.ReadOnlyField()

    class Meta:
        model = ServiceRecord
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'received_date']

    def get_technician_name(self, obj):
        if not obj.technician:
            return None
        return obj.technician.get_full_name() or obj.technician.username


class SparePartSerializer(serializers.ModelSerializer):
    class Meta:
        model = SparePart
        fields = '__all__'
        read_only_fields = ['id', 'created_at']
