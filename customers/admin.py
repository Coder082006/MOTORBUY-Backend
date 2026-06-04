from django.contrib import admin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'phone',
        'status',
        'customer_type',
        'region',
        'assigned_to',
        'created_at',
    )
    list_filter = ('status', 'customer_type', 'region')
    search_fields = ('first_name', 'last_name', 'phone', 'email')
    ordering = ('-created_at',)
