"""
Signals for automatic updates when investments change.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Sum
from decimal import Decimal
from apps.investments.models.investment import Investment


@receiver(post_save, sender=Investment)
def update_project_funds_on_save(sender, instance, created, **kwargs):
    project = instance.project

    total_funded = project.investments.filter(
        status='funded'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    project.funds_raised = total_funded
    project.save(update_fields=['funds_raised'])


@receiver(post_delete, sender=Investment)
def update_project_funds_on_delete(sender, instance, **kwargs):
    project = instance.project

    total_funded = project.investments.filter(
        status='funded'
    ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

    project.funds_raised = total_funded
    project.save(update_fields=['funds_raised'])
