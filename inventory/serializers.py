from rest_framework import serializers

from .models import Motorbike, MotorbikeModel


class MotorbikeModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = MotorbikeModel
        fields = '__all__'


class MotorbikeSerializer(serializers.ModelSerializer):
    model_detail = MotorbikeModelSerializer(source='model', read_only=True)

    class Meta:
        model = Motorbike
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'added_by']
