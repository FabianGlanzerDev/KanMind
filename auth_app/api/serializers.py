"""Validate account registration data."""

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import serializers

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    fullname = serializers.CharField(max_length=150, write_only=True)
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True
    )
    repeated_password = serializers.CharField(
        max_length=128, trim_whitespace=False, write_only=True
    )

    class Meta:
        model = User
        fields = ("fullname", "email", "password", "repeated_password")

    def validate_email(self, value):
        email = value.lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("Email is already registered.")
        return email

    def validate(self, attrs):
        if attrs["password"] != attrs["repeated_password"]:
            raise serializers.ValidationError(
                {"repeated_password": "The passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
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
