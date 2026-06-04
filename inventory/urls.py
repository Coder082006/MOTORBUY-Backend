from django.urls import path

from .views import (
    MotorbikeDetailView,
    MotorbikeListCreateView,
    MotorbikeModelListCreateView,
)


urlpatterns = [
    path('inventory/models/', MotorbikeModelListCreateView.as_view(), name='motorbike_model_list_create'),
    path('inventory/', MotorbikeListCreateView.as_view(), name='motorbike_list_create'),
    path('inventory/<int:id>/', MotorbikeDetailView.as_view(), name='motorbike_detail'),
]
