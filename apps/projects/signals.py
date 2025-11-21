"""
Signals for automatic updates when project sales change.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db.models import Sum
from decimal import Decimal
from apps.projects.models import ProjectSale


@receiver(post_save, sender=ProjectSale)
def update_project_sales_on_save(sender, instance, created, **kwargs):
    """Update project total_sales when a sale is added or updated"""
    project = instance.project

    total_sales = project.sales.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    project.total_sales = total_sales
    project.save(update_fields=['total_sales'])


@receiver(post_delete, sender=ProjectSale)
def update_project_sales_on_delete(sender, instance, **kwargs):
    """Update project total_sales when a sale is deleted"""
    project = instance.project

    total_sales = project.sales.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    project.total_sales = total_sales
    project.save(update_fields=['total_sales'])
