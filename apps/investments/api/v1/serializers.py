from rest_framework import serializers
from apps.investments.models.investment import Investment
from apps.investments.models.revenue_report import RevenueReport
from apps.investments.models.payout import Payout
from apps.investments.models.investor_payout import InvestorPayout
from apps.projects.models import Project
from apps.projects.api.v1.serializers import InvestedProjectSerializer
from apps.projects.choices import ProjectStatus
from django.db.models import Sum
from apps.projects.models import ProjectSale


class InvestmentSerializer(serializers.ModelSerializer):
    """
    Serializer for the Investment model.
    """
    project_data = InvestedProjectSerializer(source='project', read_only=True)
    investor_name = serializers.CharField(source='user.name', read_only=True)
    investor_email = serializers.CharField(source='user.email', read_only=True)
    ownership_percentage = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = Investment
        fields = [
            'id',
            'user',
            'project',
            'project_data',
            'investor_name',
            'investor_email',
            'amount',
            'units',
            'status',
            'ownership_percentage',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'user', 'status', 'created_at', 'updated_at']

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['user'] = user
        validated_data['created_by'] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class CreateCheckoutSessionSerializer(serializers.Serializer):
    """
    Serializer for creating a Stripe Checkout Session.
    """
    project_id = serializers.IntegerField()
    amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=0.01
    )
    units = serializers.DecimalField(
        max_digits=14, decimal_places=4, min_value=0.0001, default=1.0
    )

    def validate_project_id(self, value):
        """
        Check that the project exists and is in fundraising status.
        """
        try:
            project = Project.objects.get(id=value)
        except Project.DoesNotExist:
            raise serializers.ValidationError("Project not found.")

        if project.status != 'fundraising':
            raise serializers.ValidationError(
                "Project is not currently accepting investments."
            )

        return value

    def validate_amount(self, value):
        """
        Validate the investment amount.
        """
        if value < 1:
            raise serializers.ValidationError(
                "Minimum investment amount is $1."
            )

        return value


class RevenueReportSerializer(serializers.ModelSerializer):
    """
    Serializer for RevenueReport model.
    """
    project_title = serializers.CharField(
        source='project.title',
        read_only=True
    )
    investor_pool_amount = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = RevenueReport
        fields = [
            'id', 'project', 'project_title', 'period_start',
            'period_end', 'gross_revenue', 'deductible_costs',
            'net_revenue', 'investor_pool_amount', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'net_revenue', 'investor_pool_amount',
            'created_at', 'updated_at'
        ]

    def validate(self, data):
        """
        Validate that:
        1. Project is released
        2. period_end is after period_start
        3. gross_revenue doesn't exceed actual sales in that period
        4. Total reported revenue doesn't exceed total project sales
        """
        request = self.context.get('request')
        project = data.get('project')

        if self.instance:
            project = self.instance.project

        if not project:
            raise serializers.ValidationError({
                'project': 'Project is required'
            })

        if project.status != ProjectStatus.RELEASED:
            raise serializers.ValidationError({
                'project': (
                    f'Revenue reports can only be created for released '
                    f'projects. Current status: {project.status}'
                )
            })

        period_start = data.get('period_start', self.instance.period_start
                                if self.instance else None)
        period_end = data.get('period_end', self.instance.period_end
                              if self.instance else None)

        if period_start and period_end and period_end <= period_start:
            raise serializers.ValidationError({
                'period_end': 'Period end must be after period start'
            })

        # Validate gross_revenue against actual sales
        gross_revenue = data.get('gross_revenue')
        if gross_revenue and period_start and period_end:
            # Calculate actual sales in this period
            actual_sales_in_period = ProjectSale.objects.filter(
                project=project,
                sale_date__gte=period_start,
                sale_date__lte=period_end
            ).aggregate(total=Sum('amount'))['total'] or 0

            if gross_revenue > actual_sales_in_period:
                raise serializers.ValidationError({
                    'gross_revenue': (
                        f'Gross revenue (${gross_revenue}) cannot exceed actual sales '
                        f'in this period (${actual_sales_in_period}). '
                        f'Please ensure you have recorded all sales for this period first.'
                    )
                })

            # Validate total reported revenue doesn't exceed total project sales
            # Get sum of all other revenue reports for this project (excluding current one)
            existing_reports = RevenueReport.objects.filter(project=project)
            if self.instance:
                # Exclude current instance when updating
                existing_reports = existing_reports.exclude(id=self.instance.id)

            total_reported = existing_reports.aggregate(
                total=Sum('gross_revenue')
            )['total'] or 0

            new_total = total_reported + gross_revenue

            if new_total > project.total_sales:
                raise serializers.ValidationError({
                    'gross_revenue': (
                        f'Total reported revenue across all reports (${new_total}) '
                        f'would exceed total project sales (${project.total_sales}). '
                        f'Already reported: ${total_reported}. '
                        f'Available to report: ${project.total_sales - total_reported}.'
                    )
                })

        return data

    def create(self, validated_data):
        """Set created_by to current user"""
        user = self.context['request'].user
        validated_data['created_by'] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """Set updated_by to current user"""
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class InvestorPayoutSerializer(serializers.ModelSerializer):
    """
    Serializer for InvestorPayout model.
    """
    investor_name = serializers.CharField(
        source='investor.name',
        read_only=True
    )
    investor_email = serializers.CharField(
        source='investor.email',
        read_only=True
    )
    project_title = serializers.CharField(
        source='payout.project.title',
        read_only=True
    )
    ownership_share = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    period_display = serializers.CharField(read_only=True)

    class Meta:
        model = InvestorPayout
        fields = [
            'id', 'payout', 'investment', 'investor',
            'investor_name', 'investor_email', 'project_title',
            'amount', 'ownership_share', 'period_display',
            'paid', 'paid_at', 'payment_reference', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'payout', 'investment', 'investor', 'amount',
            'created_at', 'updated_at'
        ]


class PayoutSerializer(serializers.ModelSerializer):
    """
    Serializer for Payout model.
    """
    project_title = serializers.CharField(
        source='project.title',
        read_only=True
    )
    investor_payouts = InvestorPayoutSerializer(many=True, read_only=True)
    total_investors = serializers.IntegerField(read_only=True)
    total_paid = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True
    )
    is_fully_paid = serializers.BooleanField(read_only=True)

    class Meta:
        model = Payout
        fields = [
            'id', 'project', 'project_title', 'revenue_report',
            'period_start', 'period_end', 'total_payout', 'status',
            'total_investors', 'total_paid', 'is_fully_paid',
            'investor_payouts', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at'
        ]

    def validate(self, data):
        """
        Validate payout data
        """
        period_start = data.get('period_start', self.instance.period_start
                                if self.instance else None)
        period_end = data.get('period_end', self.instance.period_end
                              if self.instance else None)

        if period_start and period_end and period_end <= period_start:
            raise serializers.ValidationError({
                'period_end': 'Period end must be after period start'
            })

        return data

    def create(self, validated_data):
        """Set created_by to current user"""
        user = self.context['request'].user
        validated_data['created_by'] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """Set updated_by to current user"""
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)


class PayoutListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for listing payouts without nested data.
    """
    project_title = serializers.CharField(
        source='project.title',
        read_only=True
    )
    total_investors = serializers.IntegerField(read_only=True)
    total_paid = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True
    )
    is_fully_paid = serializers.BooleanField(read_only=True)

    class Meta:
        model = Payout
        fields = [
            'id', 'project', 'project_title', 'period_start',
            'period_end', 'total_payout', 'status', 'total_investors',
            'total_paid', 'is_fully_paid', 'created_at'
        ]
