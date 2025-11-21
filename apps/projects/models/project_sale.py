from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.utils.created_updated_at import CreatedUpdatedAt
from apps.utils.created_updated_by import CreatedUpdatedBy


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
