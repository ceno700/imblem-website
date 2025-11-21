from rest_framework.routers import DefaultRouter
from apps.projects.api.v1.viewsets import (
    ProjectViewSet,
    ProjectMediaViewSet,
    ProjectSaleViewSet
)

router = DefaultRouter()
router.register("project", ProjectViewSet, basename="project")
router.register("project-media", ProjectMediaViewSet, basename="project-media")
router.register("project-sale", ProjectSaleViewSet, basename="project-sale")


urlpatterns = [] + router.urls
