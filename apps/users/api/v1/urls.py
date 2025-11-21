from rest_framework.routers import DefaultRouter
from apps.users.api.v1.viewsets import UserRegisterViewSet

router = DefaultRouter()
router.register('register/user', UserRegisterViewSet,
                basename='investor-register')


urlpatterns = [] + router.urls
