from django.contrib import admin

from .models import CartItem, CustomerAccount, Order, ProductReview, ShopPayment


@admin.register(CustomerAccount)
class CustomerAccountAdmin(admin.ModelAdmin):
    list_display = ('user', 'crm_customer', 'created_at')
    search_fields = ('user__username', 'user__email', 'crm_customer__phone')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_order_number', 'crm_customer', 'motorbike', 'status', 'payment_method', 'total_amount', 'created_at')
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('crm_customer__first_name', 'crm_customer__last_name', 'crm_customer__phone')


@admin.register(ShopPayment)
class ShopPaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'method', 'status', 'amount', 'created_at')
    list_filter = ('method', 'status', 'created_at')


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_account', 'motorbike', 'created_at')
    search_fields = ('customer_account__crm_customer__first_name', 'customer_account__crm_customer__last_name', 'motorbike__model__model_name')


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'crm_customer', 'motorbike', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('crm_customer__first_name', 'crm_customer__last_name', 'motorbike__model__model_name', 'comment')

