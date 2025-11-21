from django.db import models


class UserRole(models.TextChoices):
    INVESTOR = 'investor', 'Investor'
    ADMIN = 'admin', 'Admin'
    PITCHER = 'pitcher', 'Pitcher'