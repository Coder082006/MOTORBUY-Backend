from django.contrib import admin

from .models import AdCampaign, SiteAd


@admin.register(AdCampaign)
class AdCampaignAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'platform',
        'status',
        'budget',
        'amount_spent',
        'leads_generated',
        'cost_per_lead',
        'created_at',
    )
    list_filter = ('platform', 'status')
    search_fields = ('title', 'description')
    ordering = ('-created_at',)


@admin.register(SiteAd)
class SiteAdAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'placement',
        'status',
        'schedule_state',
        'priority',
        'start_date',
        'end_date',
        'impressions',
        'clicks',
        'click_through_rate',
    )
    list_filter = ('placement', 'status')
    search_fields = ('title', 'headline', 'body')
    readonly_fields = ('impressions', 'clicks', 'created_at', 'updated_at')
    ordering = ('-priority', '-created_at')
