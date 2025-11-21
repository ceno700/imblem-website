from django.contrib import admin
from apps.investments.models.investment import Investment
from apps.investments.models.investor_payout import InvestorPayout
from apps.investments.models.payout import Payout
from apps.investments.models.revenue_report import RevenueReport


@admin.register(Investment)
class InvestmentAdmin(admin.ModelAdmin):
    list_display = [
        'user_email', 'project_title', 'amount', 'units',
        'status', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'project']
    search_fields = ['user__email', 'user__name', 'project__title']
    readonly_fields = ['id', 'created_at', 'updated_at', 'ownership_percentage_display']
    ordering = ['-created_at']
    raw_id_fields = ['user', 'project']

    fieldsets = (
        ('Investment Details', {
            'fields': ('id', 'user', 'project', 'amount', 'units', 'ownership_percentage_display')
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Investor'
    user_email.admin_order_field = 'user__email'

    def project_title(self, obj):
        return obj.project.title
    project_title.short_description = 'Project'
    project_title.admin_order_field = 'project__title'

    def ownership_percentage_display(self, obj):
        return f"{obj.ownership_percentage:.4f}%"
    ownership_percentage_display.short_description = 'Ownership %'


@admin.register(RevenueReport)
class RevenueReportAdmin(admin.ModelAdmin):
    list_display = [
        'project', 'period_start', 'period_end',
        'gross_revenue', 'deductible_costs', 'net_revenue',
        'investor_pool_display', 'created_at'
    ]
    list_filter = ['project', 'period_start', 'created_at']
    search_fields = ['project__title', 'notes']
    readonly_fields = [
        'id', 'net_revenue', 'investor_pool_display',
        'created_at', 'updated_at'
    ]
    ordering = ['-period_end']
    raw_id_fields = ['project']

    fieldsets = (
        ('Report Period', {
            'fields': ('id', 'project', 'period_start', 'period_end')
        }),
        ('Financial Details', {
            'fields': (
                'gross_revenue', 'deductible_costs',
                'net_revenue', 'investor_pool_display'
            )
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def investor_pool_display(self, obj):
        return f"${obj.investor_pool_amount:,.2f}"
    investor_pool_display.short_description = '30% Investor Pool'


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = [
        'project', 'period_start', 'period_end',
        'total_payout', 'status', 'total_investors_display',
        'created_at'
    ]
    list_filter = ['status', 'project', 'period_start', 'created_at']
    search_fields = ['project__title', 'notes']
    readonly_fields = [
        'id', 'total_investors_display', 'total_paid_display',
        'is_fully_paid', 'created_at', 'updated_at'
    ]
    ordering = ['-period_end']
    raw_id_fields = ['project', 'revenue_report']

    fieldsets = (
        ('Payout Details', {
            'fields': (
                'id', 'project', 'revenue_report',
                'period_start', 'period_end'
            )
        }),
        ('Amount & Status', {
            'fields': (
                'total_payout', 'status',
                'total_investors_display', 'total_paid_display',
                'is_fully_paid'
            )
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def total_investors_display(self, obj):
        return obj.total_investors
    total_investors_display.short_description = 'Total Investors'

    def total_paid_display(self, obj):
        return f"${obj.total_paid:,.2f}"
    total_paid_display.short_description = 'Total Paid'


@admin.register(InvestorPayout)
class InvestorPayoutAdmin(admin.ModelAdmin):
    list_display = [
        'investor_email', 'project_title', 'amount',
        'ownership_display', 'paid', 'paid_at', 'created_at'
    ]
    list_filter = ['paid', 'payout__project', 'created_at']
    search_fields = [
        'investor__email', 'investor__name',
        'payout__project__title', 'payment_reference'
    ]
    readonly_fields = [
        'id', 'ownership_display', 'period_display',
        'created_at', 'updated_at'
    ]
    ordering = ['-created_at']
    raw_id_fields = ['payout', 'investment', 'investor']

    fieldsets = (
        ('Payout Information', {
            'fields': (
                'id', 'payout', 'investment', 'investor',
                'period_display', 'ownership_display'
            )
        }),
        ('Payment Details', {
            'fields': (
                'amount', 'paid', 'paid_at', 'payment_reference'
            )
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def investor_email(self, obj):
        return obj.investor.email
    investor_email.short_description = 'Investor'
    investor_email.admin_order_field = 'investor__email'

    def project_title(self, obj):
        return obj.payout.project.title
    project_title.short_description = 'Project'

    def ownership_display(self, obj):
        return f"{obj.ownership_share:.4f}%"
    ownership_display.short_description = 'Ownership %'
