from django.contrib import admin

from .models import AdCampaign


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
