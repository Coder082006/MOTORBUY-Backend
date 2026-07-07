from django.contrib import admin
from django.utils.html import format_html

from .models import Motorbike, MotorbikeModel


@admin.register(MotorbikeModel)
class MotorbikeModelAdmin(admin.ModelAdmin):
    list_display = ('brand', 'model_name', 'engine_cc', 'bike_type')
    search_fields = ('brand', 'model_name')


@admin.register(Motorbike)
class MotorbikeAdmin(admin.ModelAdmin):
    list_display = (
        'model',
        'color',
        'year',
        'price',
        'stock_quantity',
        'image_thumbnail',
        'status',
        'chassis_number',
        'added_by',
    )
    list_filter = ('status', 'color', 'model__brand')
    search_fields = ('chassis_number', 'engine_number', 'model__brand')
    ordering = ('-created_at',)

    def image_thumbnail(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="80" height="60" style="object-fit:cover; border-radius:4px;" />',
                obj.image.url,
            )
        return ''
    image_thumbnail.short_description = 'Image'
