from django.urls import path

from .views import (
    LoanDetailView,
    LoanListCreateView,
    MpesaCallbackView,
    MpesaSTKPushView,
    PaymentListCreateView,
)


urlpatterns = [
    path('financing/loans/', LoanListCreateView.as_view(), name='loan_list_create'),
    path('financing/loans/<int:id>/', LoanDetailView.as_view(), name='loan_detail'),
    path('financing/payments/', PaymentListCreateView.as_view(), name='payment_list_create'),
    path('financing/mpesa/stk-push/', MpesaSTKPushView.as_view(), name='mpesa_stk_push'),
    path('financing/mpesa/callback/', MpesaCallbackView.as_view(), name='mpesa_callback'),
]
