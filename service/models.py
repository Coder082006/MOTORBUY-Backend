from django.db import models

from customers.models import Customer
from inventory.models import Motorbike
from users.models import CustomUser


class ServiceRecord(models.Model):
    class ServiceType(models.TextChoices):
        ROUTINE = 'routine', 'Routine Service'
        REPAIR = 'repair', 'Repair'
        WARRANTY = 'warranty', 'Warranty Service'
        INSPECTION = 'inspection', 'Inspection'

    class Status(models.TextChoices):
        RECEIVED = 'received', 'Bike Received'
        DIAGNOSING = 'diagnosing', 'Diagnosing'
        IN_PROGRESS = 'in_progress', 'Work In Progress'
        WAITING_PARTS = 'waiting_parts', 'Waiting for Parts'
        COMPLETED = 'completed', 'Completed'
        DELIVERED = 'delivered', 'Delivered to Customer'

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='service_records',
    )
    motorbike = models.ForeignKey(
        Motorbike,
        on_delete=models.CASCADE,
        related_name='service_records',
    )
    service_type = models.CharField(max_length=20, choices=ServiceType.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RECEIVED,
    )
    description = models.TextField()
    diagnosis = models.TextField(blank=True)
    service_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    parts_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    technician = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='service_jobs',
    )
    received_date = models.DateField(auto_now_add=True)
    estimated_completion = models.DateField(blank=True, null=True)
    completed_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.customer.full_name} - {self.motorbike}'

    @property
    def total_cost(self):
        return self.service_cost + self.parts_cost


class SparePart(models.Model):
    name = models.CharField(max_length=200)
    part_number = models.CharField(max_length=50, blank=True)
    quantity_in_stock = models.IntegerField(default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    service_record = models.ForeignKey(
        ServiceRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parts_used',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} - {self.quantity_in_stock}'
