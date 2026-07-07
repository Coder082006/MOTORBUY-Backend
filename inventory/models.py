from django.db import models

from users.models import CustomUser


class MotorbikeModel(models.Model):
    brand = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100)
    engine_cc = models.IntegerField()
    bike_type = models.CharField(max_length=50)

    def __str__(self):
        return f'{self.brand} {self.model_name} {self.engine_cc}cc'


class Motorbike(models.Model):
    class Color(models.TextChoices):
        RED = 'red', 'Red'
        BLACK = 'black', 'Black'
        BLUE = 'blue', 'Blue'
        WHITE = 'white', 'White'
        SILVER = 'silver', 'Silver'
        GREEN = 'green', 'Green'

    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Available'
        RESERVED = 'reserved', 'Reserved'
        SOLD = 'sold', 'Sold'
        SERVICE = 'service', 'In Service'

    model = models.ForeignKey(
        MotorbikeModel,
        on_delete=models.CASCADE,
        related_name='bikes',
    )
    color = models.CharField(max_length=20, choices=Color.choices)
    year = models.IntegerField()
    chassis_number = models.CharField(max_length=50, unique=True)
    engine_number = models.CharField(max_length=50, unique=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock_quantity = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    image = models.ImageField(upload_to='bikes/', blank=True, null=True)
    notes = models.TextField(blank=True)
    added_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.model} - {self.color} - {self.chassis_number}'
