"""Validate registration and sign-in data."""

from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    """The user fields shared by invitations, boards and tasks."""

    fullname = serializers.CharField(source="get_full_name", read_only=True)

    class Meta:
        """Expose only public account fields."""

        model = User
        fields = ("id", "email", "fullname")
        read_only_fields = fields


class RegistrationSerializer(serializers.ModelSerializer):
    """Validate sign-up data and create a Django user."""

    fullname = serializers.CharField(max_length=150, write_only=True)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True
    )
    repeated_password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True
    )

    class Meta:
        """Define the fields accepted during sign-up."""

        model = User
        fields = ("fullname", "email", "password", "repeated_password")

    def validate_email(self, value):
        """Normalize the email and reject existing accounts."""
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Email is already registered.")
        return email

    def validate(self, attrs):
        """Require both password fields to match."""
        if attrs["password"] != attrs["repeated_password"]:
            raise serializers.ValidationError(
                {"repeated_password": "The passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        """Create an account and handle duplicate emails."""
        try:
            with transaction.atomic():
                return self.create_account(validated_data)
        except IntegrityError as error:
            raise serializers.ValidationError(
                {"email": "Email is already registered."}
            ) from error

    def create_account(self, data):
        """Use Django's user manager so the password is stored as a hash."""
        first_name, _, last_name = " ".join(
            data["fullname"].split()
        ).partition(" ")
        return User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
            first_name=first_name,
            last_name=last_name,
        )


class LoginSerializer(serializers.Serializer):
    """Validate credentials for an existing account."""

    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True
    )

    def validate(self, attrs):
        """Authenticate the user associated with the submitted email."""
        email = attrs["email"].lower()
        account = User.objects.filter(email__iexact=email).first()
        user = authenticate(
            self.context.get("request"),
            username=account.username if account else email,
            password=attrs["password"],
        )
        if account is None or user is None:
            raise serializers.ValidationError("Invalid email or password.")
        return {"user": user}
