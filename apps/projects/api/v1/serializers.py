from rest_framework import serializers
from apps.projects.models import Project, ProjectMedia, ProjectSale
from apps.users.choices import UserRole
from apps.projects.choices import ProjectStatus


class ProjectMediaSerializer(serializers.ModelSerializer):
    """
    Serializer for the ProjectMedia model.
    """
    class Meta:
        model = ProjectMedia
        fields = '__all__'


class InvestedProjectSerializer(serializers.ModelSerializer):
    """
    Serializer for projects with investment-specific fields.
    """
    funding_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id',
            'title',
            'artist',
            'description',
            'target_amount',
            'funds_raised',
            'status',
            'funding_percentage',
        ]


class ProjectSerializer(serializers.ModelSerializer):
    """
    Serializer for the Project model.
    """
    media = serializers.SerializerMethodField(read_only=True)
    total_units = serializers.DecimalField(max_digits=14, decimal_places=4, read_only=True)
    units_sold = serializers.DecimalField(max_digits=14, decimal_places=4, read_only=True)
    remaining_units = serializers.DecimalField(max_digits=14, decimal_places=4, read_only=True)
    funding_percentage = serializers.FloatField(read_only=True)

    class Meta:
        model = Project
        fields = '__all__'

    def validate(self, data):
        user = self.context['request'].user
        if user.role != UserRole.PITCHER:
            raise serializers.ValidationError({
                "error": "Only Pitcher users can create projects."
            })
        return data

    def create(self, validated_data):
        user = self.context['request'].user
        validated_data['created_by'] = user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data['updated_by'] = self.context['request'].user
        return super().update(instance, validated_data)

    def get_media(self, obj):
        media_queryset = obj.media.all()
        return ProjectMediaSerializer(media_queryset, many=True).data

    def to_representation(self, instance):
        """Include computed fields in the response"""
        data = super().to_representation(instance)
        data['total_units'] = float(instance.total_units)
        data['units_sold'] = float(instance.units_sold)
        data['remaining_units'] = float(instance.remaining_units)
        return data


class ProjectSaleSerializer(serializers.ModelSerializer):
    """
    Serializer for ProjectSale model.
    Only project owner can create sales.
    """
    project_title = serializers.CharField(
        source='project.title',
        read_only=True
    )

    class Meta:
        model = ProjectSale
        fields = [
            'id', 'project', 'project_title', 'amount',
            'sale_date', 'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, data):
        """
        Validate that:
        1. Project is released
        2. User is the project owner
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
                    f'Sales can only be added to released projects. '
                    f'Current status: {project.status}'
                )
            })

        # Check if user is project owner
        if project.created_by != request.user:
            raise serializers.ValidationError({
                'project': 'Only project owner can add sales'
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
