from django.contrib import admin

from .models import Promotion, SMSCampaign


@admin.register(SMSCampaign)
class SMSCampaignAdmin(admin.ModelAdmin):
    list_display = ('title', 'status', 'total_sent', 'total_failed', 'sent_at', 'created_at')
    list_filter = ('status',)
    search_fields = ('title', 'message')


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'status',
        'discount_percentage',
        'discount_amount',
        'start_date',
        'end_date',
    )
    list_filter = ('status',)
    search_fields = ('title', 'description')
