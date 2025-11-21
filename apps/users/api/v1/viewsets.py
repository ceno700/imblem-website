from rest_framework import viewsets, status, permissions
from rest_framework.response import Response
from .serializers import UserSerializer
from apps.users.models import User


class UserRegisterViewSet(viewsets.ModelViewSet):
    """
    Public signup for investors.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.AllowAny]
        elif self.action in ['partial_update', 'update']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAdminUser]
        user_permissions = [permission() for permission in permission_classes]
        return user_permissions

    def create(self, request, *args, **kwargs):
        """
        Handle the creation of a new user instance.
        """
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, *args, **kwargs):
        """
        Handle the update of an existing user instance.
        """
        instance = self.get_object()
        if request.user != instance and not request.user.is_staff:
            return Response(
                {"detail": "You do not have permission to edit this user."},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = self.serializer_class(instance, data=request.data,
                                           partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)