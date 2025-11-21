from rest_framework.response import Response
from apps.projects.models import Project, ProjectMedia, ProjectSale
from apps.projects.api.v1.serializers import (
    ProjectSerializer,
    ProjectMediaSerializer,
    ProjectSaleSerializer
)
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import (
    IsAuthenticatedOrReadOnly,
    IsAuthenticated
)
from rest_framework import status
from rest_framework.decorators import action
from apps.utils.pagination import getPagination
import mimetypes


class ProjectViewSet(ModelViewSet):
    """
    A viewset for viewing and editing project instances.
    """
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def create(self, request, *args, **kwargs):
        """
        Handle the creation of a new project instance.
        """
        serializer = self.serializer_class(data=request.data,
                                           context={'request': request})
        if serializer.is_valid():
            project = serializer.save()
            files = request.FILES.getlist('file')
            caption = request.data.get('caption', '')

            for file in files:
                mime = mimetypes.guess_type(file.name)[0]
                media_type = "video" if mime and mime.startswith("video") else "image"

                ProjectMedia.objects.create(
                    project=project,
                    file=file,
                    caption=caption,
                    media_type=media_type,
                    uploader=request.user if request.user.is_authenticated else None
                )
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Handle the update of an existing project instance.
        """
        instance = self.get_object()
        serializer = self.serializer_class(instance, data=request.data,
                                           partial=True,
                                           context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["get"], name="client uers")
    def get_user_projects(self, request):
        """
        Retrieve projects created by the authenticated user.
        """
        user = request.user
        if not user.is_authenticated:
            return Response({"detail": "Authentication credentials were not provided."},
                            status=status.HTTP_401_UNAUTHORIZED)

        user_projects = Project.objects.filter(created_by=user)
        return getPagination(user_projects, request, self.serializer_class, True)


class ProjectMediaViewSet(ModelViewSet):
    """
    A viewset for viewing and editing project media instances.
    """
    queryset = ProjectMedia.objects.all()
    serializer_class = ProjectMediaSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def create(self, request, *args, **kwargs):
        """
        Handle the creation of a new project media instance.
        """
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProjectSaleViewSet(ModelViewSet):
    """
    ViewSet for managing project sales.
    Pitchers can add sales for their released projects.
    """
    queryset = ProjectSale.objects.all()
    serializer_class = ProjectSaleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return sales for projects owned by current user"""
        user = self.request.user
        return ProjectSale.objects.filter(
            project__created_by=user
        ).select_related('project').order_by('-sale_date', '-created_at')

    def create(self, request, *args, **kwargs):
        """
        Handle the creation of a new project media instance.
        """
        serializer = self.serializer_class(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Handle the update of an existing project instance.
        """
        instance = self.get_object()
        serializer = self.serializer_class(instance, data=request.data,
                                           partial=True,
                                           context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["get"], url_path="by-project/(?P<project_id>[^/.]+)")
    def by_project(self, request, project_id=None):
        """Get all sales for a specific project"""
        sales = self.get_queryset().filter(project_id=project_id)
        return getPagination(sales, request, self.serializer_class, True)
