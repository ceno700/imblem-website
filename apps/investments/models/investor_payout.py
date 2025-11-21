from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.utils.auth_user import User
from apps.utils.created_updated_at import CreatedUpdatedAt
from apps.utils.created_updated_by import CreatedUpdatedBy


class InvestorPayout(CreatedUpdatedAt, CreatedUpdatedBy):
    payout = models.ForeignKey(
        'Payout',
        on_delete=models.PROTECT,
        related_name='investor_payouts'
    )
    investment = models.ForeignKey(
        'Investment',
        on_delete=models.PROTECT,
        related_name='payouts_received'
    )
    investor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='payouts_received'
    )

    amount = models.DecimalField(
        max_digits=16,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Individual investor's payout amount"
    )

    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        help_text=(
            "Transaction ID or reference from payment processor "
            "(e.g., Stripe transfer ID, bank wire confirmation)"
        )
    )

    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.investor.email} - ${self.amount} ({self.payout.project.title})"

    @property
    def ownership_share(self):
        """Calculate investor's ownership share percentage"""
        project = self.payout.project
        if project.target_amount > 0:
            return (self.investment.amount / project.target_amount) * 100
        return 0

    @property
    def period_display(self):
        """Display the period this payout covers"""
        return f"{self.payout.period_start} to {self.payout.period_end}"
