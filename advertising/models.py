from django.db import models
from django.utils import timezone

from customers.models import Customer
from inventory.models import Motorbike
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
        MOTORBUY = 'motorbuy', 'Motorbuy Website'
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


class SiteAd(models.Model):
    """A promotional banner shown to shoppers on the Motorbuy storefront itself.

    Unlike AdCampaign - which only records money spent on outside platforms -
    a SiteAd is real creative that gets served to the ecommerce frontend and
    can therefore be measured (impressions / clicks) rather than typed in.
    """

    class Placement(models.TextChoices):
        BOTTOM_RIGHT = 'bottom_right', 'Floating - Bottom Right'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ACTIVE = 'active', 'Active'
        PAUSED = 'paused', 'Paused'

    class Audience(models.TextChoices):
        EVERYONE = 'everyone', 'Everyone, including signed-out visitors'
        LOGGED_IN = 'logged_in', 'All signed-in customers'
        SPECIFIC = 'specific', 'Specific customers only'

    campaign = models.ForeignKey(
        AdCampaign,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='site_ads',
        help_text='Optional spend campaign this banner belongs to.',
    )
    title = models.CharField(
        max_length=200,
        help_text='Internal name, also used as the image alt text.',
    )
    image = models.ImageField(upload_to='ads/')

    headline = models.CharField(max_length=120, blank=True)
    headline_sw = models.CharField(max_length=120, blank=True)
    body = models.CharField(max_length=250, blank=True)
    body_sw = models.CharField(max_length=250, blank=True)
    cta_text = models.CharField(max_length=40, blank=True)
    cta_text_sw = models.CharField(max_length=40, blank=True)

    placement = models.CharField(
        max_length=30,
        choices=Placement.choices,
        default=Placement.BOTTOM_RIGHT,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    priority = models.PositiveSmallIntegerField(
        default=0,
        help_text='Higher priority wins when several ads share a slot.',
    )
    start_date = models.DateField()
    end_date = models.DateField()

    link_bike = models.ForeignKey(
        Motorbike,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='site_ads',
        help_text='Send shoppers to this bike. Takes precedence over link URL.',
    )
    link_url = models.CharField(
        max_length=500,
        blank=True,
        help_text='External or internal URL used when no bike is selected.',
    )

    audience = models.CharField(
        max_length=20,
        choices=Audience.choices,
        default=Audience.EVERYONE,
        help_text='Who this advert is shown to on the storefront.',
    )
    recipients = models.ManyToManyField(
        Customer,
        blank=True,
        related_name='targeted_site_ads',
        help_text='Only used when the audience is "Specific customers only".',
    )

    dismissible = models.BooleanField(default=True)
    impressions = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)

    created_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='site_ads',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-priority', '-created_at']

    def __str__(self):
        return f'{self.title} - {self.get_placement_display()}'

    @property
    def is_live(self):
        """Serving state is derived from dates, never from a hand-flipped flag."""
        today = timezone.localdate()
        return (
            self.status == self.Status.ACTIVE
            and self.start_date <= today <= self.end_date
        )

    @property
    def schedule_state(self):
        today = timezone.localdate()
        if self.status != self.Status.ACTIVE:
            return self.status
        if today < self.start_date:
            return 'scheduled'
        if today > self.end_date:
            return 'expired'
        return 'live'

    @property
    def click_through_rate(self):
        if not self.impressions:
            return 0
        return round((self.clicks / self.impressions) * 100, 2)

    @property
    def target_url(self):
        if self.link_bike_id:
            return f'/purchase/{self.link_bike_id}'
        return self.link_url
