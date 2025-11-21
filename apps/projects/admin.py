from django.contrib import admin
from .models import Project, ProjectMedia, ProjectSale


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'artist', 'target_amount', 'funds_raised', 'total_sales',
        'funding_percentage_display', 'status', 'release_date', 'created_at'
    ]
    list_filter = ['status', 'created_at', 'release_date']
    search_fields = ['title', 'artist', 'description']
    readonly_fields = [
        'id', 'funds_raised', 'total_sales', 'created_at',
        'updated_at', 'funding_percentage_display'
    ]
    ordering = ['-created_at']

    fieldsets = (
        ('Project Information', {
            'fields': ('id', 'title', 'artist', 'description')
        }),
        ('Financial Details', {
            'fields': (
                'target_amount', 'funds_raised', 'total_sales',
                'funding_percentage_display', 'unit_price'
            )
        }),
        ('Status & Dates', {
            'fields': ('status', 'release_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )

    def funding_percentage_display(self, obj):
        return f"{obj.funding_percentage:.2f}%"
    funding_percentage_display.short_description = 'Funding %'


@admin.register(ProjectSale)
class ProjectSaleAdmin(admin.ModelAdmin):
    list_display = ['project_title', 'amount', 'sale_date', 'description_short', 'created_at']
    list_filter = ['sale_date', 'created_at', 'project']
    search_fields = ['project__title', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']
    ordering = ['-sale_date', '-created_at']
    raw_id_fields = ['project']

    fieldsets = (
        ('Sale Information', {
            'fields': ('id', 'project', 'amount', 'sale_date', 'description')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )

    def project_title(self, obj):
        return obj.project.title
    project_title.short_description = 'Project'
    project_title.admin_order_field = 'project__title'

    def description_short(self, obj):
        return obj.description[:50] + '...' if len(obj.description) > 50 else obj.description
    description_short.short_description = 'Description'


admin.site.register(ProjectMedia)
