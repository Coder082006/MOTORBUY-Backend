from django.contrib import admin

from .models import LoanApplication, Payment


@admin.register(LoanApplication)
class LoanApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'customer',
        'loan_amount',
        'monthly_installment',
        'duration_months',
        'status',
        'created_at',
    )
    list_filter = ('status',)
    search_fields = ('customer__first_name', 'customer__last_name', 'customer__phone')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'loan',
        'amount',
        'method',
        'status',
        'mpesa_transaction_id',
        'payment_date',
    )
    list_filter = ('method', 'status')
    search_fields = ('mpesa_transaction_id', 'loan__customer__first_name')
