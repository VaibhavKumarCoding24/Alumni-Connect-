# api/serializers.py

from rest_framework import serializers
from django.db import transaction
from django.contrib.auth.password_validation import validate_password

from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "role"]


class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    name = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ("name", "email", "password", "role")

    def validate(self, data):
        name = " ".join(data.get("name", "").split())
        if not name:
            raise serializers.ValidationError({"name": "Name is required"})

        role = data.get("role")
        if role not in [User.STUDENT, User.ALUMNI]:
            raise serializers.ValidationError({"role": "Invalid role"})

        return data

    @transaction.atomic
    def create(self, validated_data):
        name = " ".join(validated_data.pop("name").split())
        role = validated_data.pop("role")
        password = validated_data.pop("password")

        parts = name.split(" ", 1)
        first_name = parts[0]
        last_name = parts[1] if len(parts) > 1 else ""

        user = User.objects.create_user(
            email=validated_data["email"],
            password=password,
            role=role,
            first_name=first_name,
            last_name=last_name,
        )

        return user
