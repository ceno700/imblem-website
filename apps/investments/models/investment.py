import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.investments.choices import InvestmentStatus
from apps.utils.auth_user import User
from apps.utils.created_updated_by import CreatedUpdatedBy
from apps.utils.created_updated_at import CreatedUpdatedAt


class Investment(CreatedUpdatedAt, CreatedUpdatedBy):
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='investments'
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.PROTECT,
        related_name='investments'
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    units = models.DecimalField(
        max_digits=14,
        decimal_places=4,
        validators=[MinValueValidator(Decimal('0.0001'))]
    )

    status = models.CharField(
        max_length=20,
        choices=InvestmentStatus.choices,
        default=InvestmentStatus.PENDING
    )

    def __str__(self):
        return f"{self.user.email} - ${self.amount} in {self.project.title}"

    @property
    def ownership_percentage(self):
        """Calculate investor's ownership percentage in the project"""
        if self.project.target_amount > 0:
            return (self.amount / self.project.target_amount) * 100
        return 0
