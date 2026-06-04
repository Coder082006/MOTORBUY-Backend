from rest_framework import serializers

from .models import AdCampaign


class AdCampaignSerializer(serializers.ModelSerializer):
    cost_per_lead = serializers.ReadOnlyField()
    budget_remaining = serializers.ReadOnlyField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AdCampaign
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by']

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username
