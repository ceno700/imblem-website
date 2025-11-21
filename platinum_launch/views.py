from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom token view that uses email for authentication
    and returns user data along with tokens
    """
    serializer_class = CustomTokenObtainPairSerializer
