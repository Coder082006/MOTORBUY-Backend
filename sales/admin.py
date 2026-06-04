from django.contrib import admin

from .models import Lead, Sale


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('customer', 'stage', 'assigned_to', 'follow_up_date', 'created_at')
    list_filter = ('stage',)
    search_fields = ('customer__first_name', 'customer__last_name', 'customer__phone')


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = (
        'customer',
        'motorbike',
        'sale_price',
        'payment_method',
        'salesperson',
        'sale_date',
    )
    list_filter = ('payment_method',)
    search_fields = ('customer__first_name', 'motorbike__chassis_number')
