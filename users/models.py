from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin / Manager'
        SALES = 'sales', 'Sales Team'
        FINANCING = 'financing', 'Financing Team'
        ADVERTISING = 'advertising', 'Advertising Team'
        MARKETING = 'marketing', 'Marketing Team'
        SERVICE = 'service', 'Service Team'
        CUSTOMER = 'customer', 'Customer'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.SALES,
    )
    phone = models.CharField(max_length=15, blank=True)
    profile_picture = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        full_name = self.get_full_name() or self.username
        return f'{full_name} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_staff_member(self):
        return self.role != self.Role.CUSTOMER

    @property
    def is_sales(self):
        return self.role == self.Role.SALES

    @property
    def is_financing(self):
        return self.role == self.Role.FINANCING

    @property
    def is_advertising(self):
        return self.role == self.Role.ADVERTISING

    @property
    def is_marketing(self):
        return self.role == self.Role.MARKETING

    @property
    def is_service(self):
        return self.role == self.Role.SERVICE


class LoginOTP(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='login_otps',
    )
    challenge_token = models.CharField(max_length=64, unique=True)
    code_hash = models.CharField(max_length=128)
    purpose = models.CharField(max_length=30, default='login')
    delivery = models.CharField(max_length=20, default='email')
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_used(self):
        return self.used_at is not None

