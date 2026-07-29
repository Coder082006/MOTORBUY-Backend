from rest_framework import serializers

from .models import AdCampaign, SiteAd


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


class SiteAdSerializer(serializers.ModelSerializer):
    """Full record used by the CRM advertising screen."""

    is_live = serializers.ReadOnlyField()
    schedule_state = serializers.ReadOnlyField()
    click_through_rate = serializers.ReadOnlyField()
    target_url = serializers.ReadOnlyField()
    campaign_title = serializers.ReadOnlyField(source='campaign.title')
    created_by_name = serializers.SerializerMethodField()
    recipient_count = serializers.SerializerMethodField()

    class Meta:
        model = SiteAd
        fields = '__all__'
        read_only_fields = [
            'id',
            'impressions',
            'clicks',
            'created_at',
            'updated_at',
            'created_by',
        ]

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username

    def get_recipient_count(self, obj):
        return obj.recipients.count()

    def validate(self, attrs):
        start_date = attrs.get('start_date') or getattr(self.instance, 'start_date', None)
        end_date = attrs.get('end_date') or getattr(self.instance, 'end_date', None)
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({
                'end_date': 'End date cannot be earlier than the start date.',
            })

        audience = attrs.get('audience') or getattr(self.instance, 'audience', None)
        if audience == SiteAd.Audience.SPECIFIC:
            recipients = attrs.get('recipients')
            if recipients is None and self.instance is not None:
                recipients = self.instance.recipients.all()
            if not recipients:
                raise serializers.ValidationError({
                    'recipients': 'Select at least one customer for a targeted advert.',
                })
        elif audience is not None:
            # A non-targeted advert must not keep a stale recipient list behind,
            # otherwise switching back to "specific" silently reuses old names.
            attrs['recipients'] = []

        return attrs


class PublicSiteAdSerializer(serializers.ModelSerializer):
    """Trimmed payload served to the public storefront.

    Deliberately excludes campaign, budget, spend, and counter fields so that
    nothing commercially sensitive reaches an unauthenticated browser.
    """

    target_url = serializers.ReadOnlyField()

    class Meta:
        model = SiteAd
        fields = [
            'id',
            'title',
            'image',
            'headline',
            'headline_sw',
            'body',
            'body_sw',
            'cta_text',
            'cta_text_sw',
            'placement',
            'target_url',
            'dismissible',
        ]
        read_only_fields = fields
