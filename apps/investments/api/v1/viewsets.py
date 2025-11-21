import stripe
from django.conf import settings
from django.http import JsonResponse
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.investments.models.investment import Investment
from apps.investments.models.revenue_report import RevenueReport
from apps.investments.models.payout import Payout
from apps.investments.models.investor_payout import InvestorPayout
from apps.investments.choices import InvestmentStatus, PayoutStatus
from apps.projects.models import Project
from .serializers import (
    InvestmentSerializer,
    CreateCheckoutSessionSerializer,
    RevenueReportSerializer,
    PayoutSerializer,
    PayoutListSerializer,
    InvestorPayoutSerializer
)
from apps.investments.utils import (
    generate_payout_from_revenue_report,
    calculate_investor_payouts,
    mark_investor_payout_as_paid
)
from apps.utils.pagination import getPagination
from decimal import Decimal
from datetime import datetime
from django.db.models import Sum
from dateutil.relativedelta import relativedelta
from django.db.models.functions import TruncMonth

stripe.api_key = settings.STRIPE_SECRET_KEY


class InvestmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing investments.
    """
    serializer_class = InvestmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Return investments for the current user.
        Admins can see all investments.
        """
        user = self.request.user
        if user.is_staff:
            return Investment.objects.all().select_related('user', 'project')
        return Investment.objects.filter(user=user).select_related('project')

    @action(detail=False, methods=["get"], name="user investments")
    def get_user_investments(self, request):
        """
        Retrieve investments for the authenticated user.
        """
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        user_investments = Investment.objects.filter(
            user=user
        ).select_related('project')
        return getPagination(
            user_investments, request, self.serializer_class, True
        )

    @action(detail=False, methods=["get"], name="growth data")
    def growth_data(self, request):
        """
        Get investment growth data for the last 6 months for chart display.
        Returns monthly cumulative invested amounts and actual returns from payouts.
        """
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Get last 6 months
        today = datetime.now()
        months_data = []

        for i in range(5, -1, -1):
            month_date = today - relativedelta(months=i)
            month_start = month_date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            month_end = month_start + relativedelta(months=1)
            month_name = month_date.strftime('%b')

            # Calculate total invested up to end of this month
            total_invested = Investment.objects.filter(
                user=user,
                created_at__lt=month_end
            ).aggregate(total=Sum('amount'))['total'] or 0

            # Calculate actual returns from investor payouts received up to this month
            total_returns = InvestorPayout.objects.filter(
                investor=user,
                paid=True,
                paid_at__lt=month_end
            ).aggregate(total=Sum('amount'))['total'] or 0

            months_data.append({
                'month': month_name,
                'invested': round(float(total_invested)),
                'returns': round(float(total_returns))
            })

        return Response(months_data, status=status.HTTP_200_OK)


class CreateCheckoutSessionView(APIView):
    """
    Create a Stripe Checkout Session for investment payment.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CreateCheckoutSessionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        project_id = serializer.validated_data['project_id']
        amount = Decimal(str(serializer.validated_data['amount']))
        units = Decimal(str(serializer.validated_data.get('units', 1.0)))

        try:
            project = Project.objects.get(id=project_id)
        except Project.DoesNotExist:
            return Response(
                {'error': 'Project not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if project.unit_price <= 0:
            return Response(
                {'error': 'Project unit price is not configured.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        expected_amount = units * project.unit_price
        if abs(expected_amount - amount) > Decimal('0.01'):
            return Response(
                {
                    'error': f'Amount does not match units and project unit price. Expected: ${expected_amount:.2f} for {units} units at ${project.unit_price} per unit.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if units > project.remaining_units:
            return Response(
                {
                    'error': f'Not enough units remaining. Available units: {project.remaining_units:.4f}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        investment = Investment.objects.create(
            user=request.user,
            project=project,
            amount=amount,
            units=units,
            status=InvestmentStatus.PENDING,
            created_by=request.user
        )

        try:
            success_url = f"{settings.FRONTEND_URL}/dashboard/investor/investments?success=true&session_id={{CHECKOUT_SESSION_ID}}"
            cancel_url = f"{settings.FRONTEND_URL}/invest/{project_id}?canceled=true"

            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[
                    {
                        'price_data': {
                            'currency': 'usd',
                            'unit_amount': int(amount * 100),  # Convert to cents
                            'product_data': {
                                'name': f'Investment in {project.title}',
                                'description': f'by {project.artist} - {units} units',
                                'images': [],  # Add project image URL if available
                            },
                        },
                        'quantity': 1,
                    },
                ],
                mode='payment',
                success_url=success_url,
                cancel_url=cancel_url,
                client_reference_id=str(investment.id),
                metadata={
                    'investment_id': str(investment.id),
                    'project_id': str(project.id),
                    'user_id': str(request.user.id),
                },
            )

            return Response({
                'sessionId': checkout_session.id,
                'url': checkout_session.url,
                'investment_id': investment.id
            }, status=status.HTTP_200_OK)

        except stripe.error.StripeError as e:
            investment.delete()
            return Response(
                {'error': f'Stripe error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            investment.delete()
            return Response(
                {'error': f'An error occurred: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@api_view(['POST'])
@permission_classes([AllowAny])
def stripe_webhook(request):
    """
    Stripe webhook handler for payment events.
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    webhook_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
        print("Webhook event:", event)
    except ValueError as e:
        # Invalid payload
        return JsonResponse({'error': 'Invalid payload'}, status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        return JsonResponse({'error': 'Invalid signature'}, status=400)

    # Handle the checkout.session.completed event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        handle_checkout_session_completed(session)

    # Handle the checkout.session.expired event
    elif event['type'] == 'checkout.session.expired':
        session = event['data']['object']
        handle_checkout_session_expired(session)

    # Handle payment_intent.payment_failed event
    elif event['type'] == 'payment_intent.payment_failed':
        payment_intent = event['data']['object']
        handle_payment_intent_failed(payment_intent)

    return JsonResponse({'status': 'success'}, status=200)


def handle_checkout_session_completed(session):
    """
    Handle successful checkout session completion.
    Update investment status to FUNDED.
    """
    investment_id = session.get('client_reference_id') or session.get('metadata', {}).get('investment_id')

    if not investment_id:
        print("Error: No investment_id found in session")
        return

    try:
        investment = Investment.objects.get(id=investment_id)

        investment.status = InvestmentStatus.FUNDED
        investment.save()

        print(f"Investment {investment.id} marked as FUNDED")

    except Investment.DoesNotExist:
        print(f"Error: Investment {investment_id} not found")


def handle_checkout_session_expired(session):
    """
    Handle expired checkout session.
    Update investment status to FAILED or delete it.
    """
    investment_id = session.get('client_reference_id') or session.get('metadata', {}).get('investment_id')

    if not investment_id:
        print("Error: No investment_id found in session")
        return

    try:
        investment = Investment.objects.get(id=investment_id)

        investment.status = InvestmentStatus.FAILED
        investment.save()

        print(f"Investment {investment.id} marked as FAILED (session expired)")

    except Investment.DoesNotExist:
        print(f"Error: Investment {investment_id} not found")


def handle_payment_intent_failed(payment_intent):
    """
    Handle failed payment intent.
    Update investment status to FAILED when payment fails.
    """
    metadata = payment_intent.get('metadata', {})
    investment_id = metadata.get('investment_id')

    if not investment_id:
        print("Error: No investment_id found in payment_intent metadata")
        return

    try:
        investment = Investment.objects.get(id=investment_id)

        investment.status = InvestmentStatus.FAILED
        investment.save()

        last_payment_error = payment_intent.get('last_payment_error', {})
        failure_message = last_payment_error.get('message', 'Payment failed')

        print(f"Investment {investment.id} marked as FAILED - Reason: {failure_message}")

    except Investment.DoesNotExist:
        print(f"Error: Investment {investment_id} not found")


class RevenueReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing revenue reports.
    Only project owners can create reports for their projects.
    """
    serializer_class = RevenueReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Return revenue reports for projects owned by current user.
        """
        user = self.request.user
        return RevenueReport.objects.filter(
            project__created_by=user
        ).select_related('project')

    @action(detail=False, methods=["get"], url_path="by-project/(?P<project_id>[^/.]+)")
    def by_project(self, request, project_id=None):
        """Get all revenue reports for a specific project"""
        reports = self.get_queryset().filter(project_id=project_id)
        return getPagination(reports, request, self.serializer_class, True)

    @action(detail=True, methods=["post"])
    def generate_payout(self, request, pk=None):
        """
        Generate a payout from this revenue report.
        """
        revenue_report = self.get_object()

        # Check if payout already exists
        if hasattr(revenue_report, 'payout') and revenue_report.payout:
            return Response(
                {
                    'error': 'Payout already exists for this revenue report',
                    'payout_id': revenue_report.payout.id
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Generate payout
        payout = generate_payout_from_revenue_report(revenue_report)

        return Response(
            {
                'message': 'Payout generated successfully',
                'payout_id': payout.id,
                'total_payout': float(payout.total_payout),
                'investor_count': payout.total_investors
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=["get"], name="revenue analytics")
    def revenue_analytics(self, request):
        """
        Get revenue analytics data for charts (last 6 months).
        Returns monthly gross revenue, net revenue, and investor payouts.
        """
        user = request.user
        if not user.is_authenticated:
            return Response(
                {"detail": "Authentication credentials were not provided."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Get last 6 months
        today = datetime.now()
        six_months_ago = today - relativedelta(months=6)

        # Get revenue reports for user's projects
        revenue_reports = RevenueReport.objects.filter(
            project__created_by=user,
            period_end__gte=six_months_ago
        ).annotate(
            month=TruncMonth('period_end')
        ).values('month').annotate(
            gross=Sum('gross_revenue'),
            net=Sum('net_revenue')
        ).order_by('month')

        # Calculate payout (30% of net)
        months_data = []
        for report in revenue_reports:
            month_name = report['month'].strftime('%b')
            gross = float(report['gross'] or 0)
            net = float(report['net'] or 0)
            payout = net * 0.3

            months_data.append({
                'month': month_name,
                'gross': round(gross),
                'net': round(net),
                'payout': round(payout)
            })

        return Response(months_data, status=status.HTTP_200_OK)


class PayoutViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing payouts.
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        """Use lightweight serializer for list, full for detail"""
        if self.action == 'list':
            return PayoutListSerializer
        return PayoutSerializer

    def get_queryset(self):
        """
        Return payouts for projects owned by current user.
        """
        user = self.request.user
        return Payout.objects.filter(
            project__created_by=user
        ).select_related(
            'project',
            'revenue_report'
        ).prefetch_related(
            'investor_payouts__investor',
            'investor_payouts__investment'
        ).order_by('-period_end', '-created_at')

    @action(detail=False, methods=["get"], url_path="by-project/(?P<project_id>[^/.]+)")
    def by_project(self, request, project_id=None):
        """Get all payouts for a specific project"""
        payouts = self.get_queryset().filter(project_id=project_id)
        serializer_class = self.get_serializer_class()
        return getPagination(payouts, request, serializer_class, True)

    @action(detail=True, methods=["post"])
    def recalculate_investor_payouts(self, request, pk=None):
        """
        Recalculate investor payouts for this payout.
        Deletes existing unpaid payouts and regenerates them.
        """
        payout = self.get_object()

        # Delete existing unpaid investor payouts
        deleted_count = payout.investor_payouts.filter(
            paid=False
        ).delete()[0]

        # Regenerate investor payouts
        investor_payouts = calculate_investor_payouts(payout)

        return Response(
            {
                'message': 'Investor payouts recalculated',
                'deleted_count': deleted_count,
                'created_count': len(investor_payouts)
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=["post"])
    def mark_processing(self, request, pk=None):
        """Mark payout status as PROCESSING"""
        payout = self.get_object()
        payout.status = PayoutStatus.PROCESSING
        payout.updated_by = request.user
        payout.save()

        return Response(
            {'message': 'Payout marked as processing'},
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=["post"])
    def mark_completed(self, request, pk=None):
        """Mark payout status as COMPLETED"""
        payout = self.get_object()

        # Check if all investor payouts are paid
        if not payout.is_fully_paid:
            return Response(
                {
                    'error': (
                        'Cannot mark as completed. '
                        'Not all investor payouts are paid.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        payout.status = PayoutStatus.COMPLETED
        payout.updated_by = request.user
        payout.save()

        return Response(
            {'message': 'Payout marked as completed'},
            status=status.HTTP_200_OK
        )


class InvestorPayoutViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing investor payouts.
    Investors can view their own payouts.
    Project owners can view payouts for their projects.
    """
    serializer_class = InvestorPayoutSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Return investor payouts based on user role.
        Investors see only their payouts.
        Pitchers see payouts for their projects.
        """
        user = self.request.user

        # Investors see their own payouts
        if user.role == 'investor':
            return InvestorPayout.objects.filter(
                investor=user
            ).select_related(
                'payout__project',
                'investment',
                'investor'
            ).order_by('-payout__period_end', '-created_at')

        # Pitchers see payouts for their projects
        return InvestorPayout.objects.filter(
            payout__project__created_by=user
        ).select_related(
            'payout__project',
            'investment',
            'investor'
        ).order_by('-payout__period_end', '-created_at')

    @action(detail=False, methods=["get"])
    def my_payouts(self, request):
        """Get all payouts for the authenticated investor"""
        user = request.user
        payouts = InvestorPayout.objects.filter(
            investor=user
        ).select_related(
            'payout__project',
            'investment'
        ).order_by('-payout__period_end', '-created_at')

        return getPagination(payouts, request, self.serializer_class, True)

    @action(detail=False, methods=["get"], url_path="by-project/(?P<project_id>[^/.]+)")
    def by_project(self, request, project_id=None):
        """Get all investor payouts for a specific project"""
        user = request.user

        # Investors can only see their own payouts for the project
        if user.role == 'investor':
            payouts = InvestorPayout.objects.filter(
                investor=user,
                payout__project_id=project_id
            ).select_related('payout__project', 'investment')
        else:
            # Pitchers see all payouts for their project
            payouts = InvestorPayout.objects.filter(
                payout__project_id=project_id,
                payout__project__created_by=user
            ).select_related('payout__project', 'investment', 'investor')

        return getPagination(payouts, request, self.serializer_class, True)

    @action(detail=True, methods=["post"])
    def mark_paid(self, request, pk=None):
        """
        Mark an investor payout as paid.
        Only project owners can do this.
        """
        investor_payout = self.get_object()
        payment_reference = request.data.get('payment_reference', None)

        # Only project owner can mark as paid
        if investor_payout.payout.project.created_by != request.user:
            return Response(
                {'error': 'Only project owner can mark payouts as paid'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Mark as paid
        mark_investor_payout_as_paid(
            investor_payout,
            payment_reference=payment_reference,
            user=request.user
        )

        return Response(
            {
                'message': 'Investor payout marked as paid',
                'payout_id': investor_payout.id,
                'paid_at': investor_payout.paid_at
            },
            status=status.HTTP_200_OK
        )
