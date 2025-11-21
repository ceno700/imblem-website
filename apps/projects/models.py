from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from .choices import ProjectStatus, MediaType
from apps.utils.created_updated_at import CreatedUpdatedAt
from apps.utils.created_updated_by import CreatedUpdatedBy
from ..utils.auth_user import User
import mimetypes


class Project(CreatedUpdatedAt, CreatedUpdatedBy):
    title = models.CharField(max_length=255)
    artist = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    target_amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    funds_raised = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))])
    total_sales = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0.00'), validators=[MinValueValidator(Decimal('0.00'))], help_text="Total sales revenue after project release")

    status = models.CharField(max_length=20, choices=ProjectStatus.choices, default=ProjectStatus.FUNDRAISING)
    release_date = models.DateField(null=True, blank=True)

    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))], null=False, blank=False)

    def __str__(self):
        return f"{self.title} by {self.artist}"

    @property
    def funding_percentage(self):
        """Calculate funding progress percentage"""
        if self.target_amount > 0:
            return (self.funds_raised / self.target_amount) * 100
        return 0

    @property
    def is_fully_funded(self):
        """Check if project reached funding goal"""
        return self.funds_raised >= self.target_amount

    @property
    def remaining_amount(self):
        """Calculate remaining amount to reach goal"""
        return max(self.target_amount - self.funds_raised, Decimal('0.00'))

    @property
    def total_units(self):
        """Total units available for this project"""
        if not self.unit_price or self.unit_price == 0:
            return Decimal('0.00')
        return self.target_amount / self.unit_price

    @property
    def units_sold(self):
        """Units already invested"""
        return sum(inv.units for inv in self.investments.all())

    @property
    def remaining_units(self):
        """Remaining units available for investment"""
        return max(self.total_units - self.units_sold, Decimal('0.0000'))


class ProjectMedia(models.Model):
    project = models.ForeignKey(
        "Project",
        related_name="media",
        on_delete=models.CASCADE
    )
    media_type = models.CharField(max_length=10, choices=MediaType.choices, blank=True)
    file = models.FileField(upload_to="projects/media/")
    caption = models.CharField(max_length=255, blank=True)
    uploader = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_media'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.media_type:
            mime = mimetypes.guess_type(self.file.name)[0]
            if mime:
                self.media_type = "video" if mime.startswith("video") else "image"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.media_type.capitalize()} - {self.project.title}"


class ProjectSale(CreatedUpdatedAt, CreatedUpdatedBy):
    """
    Track individual sales entries for released projects.
    Each record represents a sale transaction reported by the pitcher.
    """
    project = models.ForeignKey(
        'Project',
        on_delete=models.PROTECT,
        related_name='sales'
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Sales revenue amount"
    )

    sale_date = models.DateField(
        help_text="Date when the sale occurred"
    )

    description = models.TextField(
        blank=True,
        help_text="Description of the sale (e.g., 'Spotify streaming revenue', 'Physical album sales')"
    )

    class Meta:
        ordering = ['-sale_date', '-created_at']
        verbose_name = 'Project Sale'
        verbose_name_plural = 'Project Sales'

    def __str__(self):
        return f"{self.project.title} - ${self.amount} on {self.sale_date}"
