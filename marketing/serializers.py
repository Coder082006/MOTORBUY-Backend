from rest_framework import serializers

from .models import Promotion, SMSCampaign


class SMSCampaignSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    recipient_count = serializers.SerializerMethodField()

    class Meta:
        model = SMSCampaign
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'total_sent', 'total_failed', 'created_by']

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username

    def get_recipient_count(self, obj):
        return obj.recipients.count()


class PromotionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Promotion
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'created_by']
