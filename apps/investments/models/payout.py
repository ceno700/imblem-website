from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.utils.created_updated_at import CreatedUpdatedAt
from apps.utils.created_updated_by import CreatedUpdatedBy
from apps.investments.choices import PayoutStatus


class Payout(CreatedUpdatedAt, CreatedUpdatedBy):
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.PROTECT,
        related_name='payouts'
    )

    revenue_report = models.OneToOneField(
        'RevenueReport',
        on_delete=models.PROTECT,
        related_name='payout',
        null=True,
        blank=True,
        help_text="Associated revenue report for this payout"
    )

    period_start = models.DateField()
    period_end = models.DateField()

    total_payout = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="30% of net revenue to be distributed to investors"
    )

    status = models.CharField(
        max_length=20,
        choices=PayoutStatus.choices,
        default=PayoutStatus.CALCULATED
    )
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.project.title} - Payout for {self.period_start} to {self.period_end}"

    @property
    def total_investors(self):
        """Count of investors who will receive payout"""
        return self.investor_payouts.count()

    @property
    def total_paid(self):
        """Sum of all completed investor payouts"""
        return self.investor_payouts.filter(paid=True).aggregate(
            total=models.Sum('amount')
        )['total'] or Decimal('0.00')

    @property
    def is_fully_paid(self):
        """Check if all investor payouts are completed"""
        return self.investor_payouts.filter(paid=False).count() == 0
