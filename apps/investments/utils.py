from decimal import Decimal
from apps.investments.models.payout import Payout
from apps.investments.models.investor_payout import InvestorPayout
from apps.investments.models.investment import Investment
from apps.investments.choices import PayoutStatus, InvestmentStatus
from django.utils import timezone


def generate_payout_from_revenue_report(revenue_report):
    """
    Generate a Payout record from a RevenueReport.
    Also auto-generates InvestorPayout records.

    Args:
        revenue_report: RevenueReport instance

    Returns:
        Payout instance
    """
    # Check if payout already exists for this revenue report
    if hasattr(revenue_report, 'payout') and revenue_report.payout:
        return revenue_report.payout

    # Create the payout
    payout = Payout.objects.create(
        project=revenue_report.project,
        revenue_report=revenue_report,
        period_start=revenue_report.period_start,
        period_end=revenue_report.period_end,
        total_payout=revenue_report.investor_pool_amount,
        status=PayoutStatus.CALCULATED,
        created_by=revenue_report.created_by
    )

    # Generate investor payouts
    calculate_investor_payouts(payout)

    return payout


def calculate_investor_payouts(payout):
    """
    Calculate and create InvestorPayout records for all investors
    in the project.

    Args:
        payout: Payout instance

    Returns:
        List of created InvestorPayout instances
    """
    project = payout.project
    total_payout = payout.total_payout

    # Get all FUNDED investments for this project
    investments = Investment.objects.filter(
        project=project,
        status=InvestmentStatus.FUNDED
    ).select_related('user')

    investor_payouts = []

    for investment in investments:
        # Calculate investor's share based on ownership percentage
        # Share = (investment_amount / target_amount) * total_payout
        if project.target_amount > 0:
            ownership_ratio = (
                investment.amount / project.target_amount
            )
            payout_amount = ownership_ratio * total_payout
        else:
            payout_amount = Decimal('0.00')

        # Create investor payout
        investor_payout = InvestorPayout.objects.create(
            payout=payout,
            investment=investment,
            investor=investment.user,
            amount=payout_amount,
            paid=False,
            created_by=payout.created_by
        )
        investor_payouts.append(investor_payout)

    return investor_payouts


def mark_investor_payout_as_paid(
    investor_payout,
    payment_reference=None,
    user=None
):
    """
    Mark an InvestorPayout as paid and optionally add payment reference.

    Args:
        investor_payout: InvestorPayout instance
        payment_reference: Optional transaction reference
        user: User who is marking it as paid

    Returns:
        Updated InvestorPayout instance
    """
    investor_payout.paid = True
    investor_payout.paid_at = timezone.now()

    if payment_reference:
        investor_payout.payment_reference = payment_reference

    if user:
        investor_payout.updated_by = user

    investor_payout.save()

    # Check if all payouts in the parent Payout are now paid
    parent_payout = investor_payout.payout
    if parent_payout.is_fully_paid:
        parent_payout.status = PayoutStatus.COMPLETED
        if user:
            parent_payout.updated_by = user
        parent_payout.save()

    return investor_payout
