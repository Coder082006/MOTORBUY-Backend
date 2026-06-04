from django.db import models

from users.models import CustomUser


class AdCampaign(models.Model):
    class Platform(models.TextChoices):
        FACEBOOK = 'facebook', 'Facebook'
        INSTAGRAM = 'instagram', 'Instagram'
        GOOGLE = 'google', 'Google Ads'
        TV = 'tv', 'Television'
        RADIO = 'radio', 'Radio'
        NEWSPAPER = 'newspaper', 'Newspaper'
        BILLBOARD = 'billboard', 'Billboard'
        WHATSAPP = 'whatsapp', 'WhatsApp'
        OTHER = 'other', 'Other'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ACTIVE = 'active', 'Active'
        PAUSED = 'paused', 'Paused'
        COMPLETED = 'completed', 'Completed'

    title = models.CharField(max_length=200)
    platform = models.CharField(max_length=20, choices=Platform.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    budget = models.DecimalField(max_digits=12, decimal_places=2)
    amount_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    target_audience = models.TextField(blank=True)
    description = models.TextField(blank=True)
    leads_generated = models.IntegerField(default=0)
    created_by = models.ForeignKey(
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
        return f'{self.title} - {self.get_platform_display()}'

    @property
    def cost_per_lead(self):
        if self.leads_generated == 0:
            return 0
        return self.amount_spent / self.leads_generated

    @property
    def budget_remaining(self):
        return self.budget - self.amount_spent
