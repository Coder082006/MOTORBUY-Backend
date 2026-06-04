from django.urls import path

from .views import CustomerDetailView, CustomerListCreateView, CustomerMeView, CustomerOnboardingView


urlpatterns = [
    path('customers/me/', CustomerMeView.as_view(), name='customer_me'),
    path('customers/me/onboarding/', CustomerOnboardingView.as_view(), name='customer_me_onboarding'),
    path('customers/', CustomerListCreateView.as_view(), name='customer_list_create'),
    path('customers/<int:id>/', CustomerDetailView.as_view(), name='customer_detail'),
]

