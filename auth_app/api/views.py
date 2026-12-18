"""Public entry points that issue an API token."""

from django.contrib.auth.models import update_last_login
from django.db import transaction
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from .serializers import LoginSerializer, RegistrationSerializer


def account_response(user):
    """Return the format expected by the sign-in and registration forms."""
    token, _ = Token.objects.get_or_create(user=user)
    return {
        "token": token.key,
        "fullname": user.get_full_name(),
        "email": user.email,
        "user_id": user.pk,
    }


class RegistrationView(GenericAPIView):
    """Provide the public registration endpoint."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = RegistrationSerializer

    @transaction.atomic
    def post(self, request):
        """Create an account and return its authentication token."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            account_response(serializer.save()),
            status=status.HTTP_201_CREATED,
        )


class LoginView(GenericAPIView):
    """Provide the public login endpoint."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    serializer_class = LoginSerializer

    def post(self, request):
        """Authenticate credentials and return the user token."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        update_last_login(None, user)
        return Response(account_response(user))
