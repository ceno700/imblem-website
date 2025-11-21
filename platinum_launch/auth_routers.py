from rest_framework_simplejwt.views import TokenRefreshView
from django.urls import path
from .views import CustomTokenObtainPairView

# Define JWT token routes
jwt_patterns = [
    path("token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
