from django.contrib import admin

from .models import ServiceRecord, SparePart


@admin.register(ServiceRecord)
class ServiceRecordAdmin(admin.ModelAdmin):
    list_display = (
        'customer',
        'motorbike',
        'service_type',
        'status',
        'technician',
        'service_cost',
        'parts_cost',
        'received_date',
    )
    list_filter = ('status', 'service_type')
    search_fields = ('customer__first_name', 'customer__last_name', 'motorbike__chassis_number')
    ordering = ('-created_at',)


@admin.register(SparePart)
class SparePartAdmin(admin.ModelAdmin):
    list_display = ('name', 'part_number', 'quantity_in_stock', 'unit_price')
    search_fields = ('name', 'part_number')
    ordering = ('name',)
