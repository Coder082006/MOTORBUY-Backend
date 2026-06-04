from django.db import models

from customers.models import Customer
from inventory.models import Motorbike
from users.models import CustomUser


class Lead(models.Model):
    class Stage(models.TextChoices):
        INQUIRY = 'inquiry', 'Inquiry'
        SHOWROOM_VISIT = 'showroom_visit', 'Showroom Visit'
        TEST_RIDE = 'test_ride', 'Test Ride'
        NEGOTIATION = 'negotiation', 'Negotiation'
        CLOSED_WON = 'closed_won', 'Closed - Won'
        CLOSED_LOST = 'closed_lost', 'Closed - Lost'

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='leads',
    )
    bike_interested = models.ForeignKey(
        Motorbike,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    stage = models.CharField(
        max_length=30,
        choices=Stage.choices,
        default=Stage.INQUIRY,
    )
    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    notes = models.TextField(blank=True)
    follow_up_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.customer.full_name} - {self.get_stage_display()}'


class Sale(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = 'cash', 'Cash'
        MPESA = 'mpesa', 'M-Pesa'
        INSTALLMENT = 'installment', 'Installment / Loan'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'

    lead = models.OneToOneField(
        Lead,
        on_delete=models.CASCADE,
        related_name='sale',
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='purchases',
    )
    motorbike = models.OneToOneField(
        Motorbike,
        on_delete=models.CASCADE,
        related_name='sale',
    )
    salesperson = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    sale_price = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
    )
    sale_date = models.DateField()
    delivery_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.customer.full_name} - {self.motorbike}'
