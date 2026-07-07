from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    ShopCartItemDetailView,
    ShopCartListCreateView,
    ShopLoginView,
    ShopLogoutView,
    ShopMpesaCallbackView,
    ShopOrderDetailView,
    ShopOrderCompleteDemoPaymentView,
    ShopOrderConfirmReceivedView,
    ShopOrderListCreateView,
    ShopOrderMpesaSTKPushView,
    ShopOrderReviewView,
    ShopProductDetailView,
    ShopProductListView,
    ShopProductReviewListView,
    ShopProfileView,
    ShopRegisterView,
    ShopVerifyLoginOTPView,
    StaffOrderDetailView,
    StaffOrderListView,
)

urlpatterns = [
    path('shop/auth/register/', ShopRegisterView.as_view(), name='shop_auth_register'),
    path('shop/auth/login/', ShopLoginView.as_view(), name='shop_auth_login'),
    path('shop/auth/verify-otp/', ShopVerifyLoginOTPView.as_view(), name='shop_auth_verify_login_otp'),
    path('shop/auth/logout/', ShopLogoutView.as_view(), name='shop_auth_logout'),
    path('shop/auth/token/refresh/', TokenRefreshView.as_view(), name='shop_auth_token_refresh'),
    path('shop/auth/profile/', ShopProfileView.as_view(), name='shop_auth_profile'),
    path('shop/products/', ShopProductListView.as_view(), name='shop_products'),
    path('shop/products/<int:id>/', ShopProductDetailView.as_view(), name='shop_product_detail'),
    path('shop/products/<int:id>/reviews/', ShopProductReviewListView.as_view(), name='shop_product_reviews'),
    path('shop/cart/', ShopCartListCreateView.as_view(), name='shop_cart'),
    path('shop/cart/<int:id>/', ShopCartItemDetailView.as_view(), name='shop_cart_item_detail'),
    path('shop/orders/', ShopOrderListCreateView.as_view(), name='shop_orders'),
    path('shop/orders/<int:id>/', ShopOrderDetailView.as_view(), name='shop_order_detail'),
    path('shop/orders/<int:id>/complete-demo-payment/', ShopOrderCompleteDemoPaymentView.as_view(), name='shop_order_complete_demo_payment'),
    path('shop/orders/<int:id>/confirm-received/', ShopOrderConfirmReceivedView.as_view(), name='shop_order_confirm_received'),
    path('shop/orders/<int:id>/review/', ShopOrderReviewView.as_view(), name='shop_order_review'),
    path('shop/orders/<int:id>/mpesa/stk-push/', ShopOrderMpesaSTKPushView.as_view(), name='shop_order_mpesa_stk_push'),
    path('shop/mpesa/callback/', ShopMpesaCallbackView.as_view(), name='shop_mpesa_callback'),
    path('orders/', StaffOrderListView.as_view(), name='staff_orders'),
    path('orders/<int:id>/', StaffOrderDetailView.as_view(), name='staff_order_detail'),
]

