import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.utils.created_updated_at import CreatedUpdatedAt
from apps.utils.created_updated_by import CreatedUpdatedBy


class RevenueReport(CreatedUpdatedAt, CreatedUpdatedBy):
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.PROTECT,
        related_name='revenue_reports'
    )

    period_start = models.DateField()
    period_end = models.DateField()

    gross_revenue = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total revenue from all sources (streaming, sales, etc.)"
    )
    deductible_costs = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Verifiable costs (distribution fees, manufacturing, etc.)"
    )
    net_revenue = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Gross revenue minus deductible costs"
    )

    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.project.title} - {self.period_start} to {self.period_end}"

    def save(self, *args, **kwargs):
        """Auto-calculate net_revenue on save"""
        self.net_revenue = self.gross_revenue - self.deductible_costs
        super().save(*args, **kwargs)

    @property
    def investor_pool_amount(self):
        """Calculate 30% investor pool from net revenue"""
        return self.net_revenue * Decimal('0.30')
