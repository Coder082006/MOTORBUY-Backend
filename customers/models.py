from django.db import models

from users.models import CustomUser


class Customer(models.Model):
    AVATAR_COLORS = [
        'E8620A',  # Orange
        '0D2B55',  # Navy
        '2E86AB',  # Blue
        'A23B72',  # Purple
        '27AE60',  # Green
        'E74C3C',  # Red
        'F39C12',  # Yellow
        '8E44AD',  # Violet
    ]

    class CustomerType(models.TextChoices):
        INDIVIDUAL = 'individual', 'Individual'
        BUSINESS = 'business', 'Business'

    class Status(models.TextChoices):
        PROSPECT = 'prospect', 'Prospect'
        ACTIVE = 'active', 'Active Customer'
        INACTIVE = 'inactive', 'Inactive'

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=15)
    alt_phone = models.CharField(max_length=15, blank=True)
    id_number = models.CharField(max_length=20, unique=True, blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='customers/',
        blank=True,
        null=True,          
    )

    region = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)

    customer_type = models.CharField(
        max_length=20,
        choices=CustomerType.choices,
        default=CustomerType.INDIVIDUAL,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PROSPECT,
    )
    budget = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    preferred_bike_type = models.CharField(max_length=100, blank=True)
    how_heard = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    onboarding_completed = models.BooleanField(default=False)
    onboarding_skipped = models.BooleanField(default=False)
    use_case = models.CharField(max_length=50, blank=True)
    budget_range = models.CharField(max_length=50, blank=True)
    preferred_brands = models.TextField(blank=True)
    preferred_features = models.JSONField(default=list, blank=True)
    riding_experience = models.CharField(max_length=30, blank=True)
    heard_from = models.CharField(max_length=50, blank=True)

    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_customers',
    )
    created_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_customers',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.full_name} - {self.phone}'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    @property
    def initials(self):
        if not self.first_name or not self.last_name:
            return '??'
        return f'{self.first_name[0]}{self.last_name[0]}'.upper()

    @property
    def avatar_color(self):
        if not self.first_name:
            return self.AVATAR_COLORS[0]
        index = ord(self.first_name[0].upper()) % len(self.AVATAR_COLORS)
        return self.AVATAR_COLORS[index]

    @property
    def has_photo(self):
        return bool(self.profile_picture)

