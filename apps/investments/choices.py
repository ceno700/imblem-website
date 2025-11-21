from django.db import models


class InvestmentStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    COMMITTED = 'committed', 'Committed'
    FUNDED = 'funded', 'Funded'
    REFUNDED = 'refunded', 'Refunded'
    FAILED = 'failed', 'Failed'


class PayoutStatus(models.TextChoices):
    CALCULATED = 'calculated', 'Calculated'
    PROCESSING = 'processing', 'Processing'
    COMPLETED = 'completed', 'Completed'
    FAILED = 'failed', 'Failed'