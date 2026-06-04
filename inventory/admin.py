from django.contrib import admin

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
        'status',
        'chassis_number',
        'added_by',
    )
    list_filter = ('status', 'color', 'model__brand')
    search_fields = ('chassis_number', 'engine_number', 'model__brand')
    ordering = ('-created_at',)
