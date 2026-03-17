# api/jwt.py

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.contrib.auth import authenticate

from .models import User


def split_name(name):
    cleaned_name = " ".join((name or "").split())
    if not cleaned_name:
        return "", ""

    parts = cleaned_name.split(" ", 1)
    return parts[0], parts[1] if len(parts) > 1 else ""


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    name = serializers.CharField(required=True, allow_blank=False)

    def validate(self, attrs):
        entered_name = " ".join(attrs.get("name", "").split())
        data = super().validate(attrs)
        saved_name = " ".join(f"{self.user.first_name} {self.user.last_name}".split())

        if not saved_name:
            first_name, last_name = split_name(entered_name)
            self.user.first_name = first_name
            self.user.last_name = last_name
            self.user.save(update_fields=["first_name", "last_name"])
            saved_name = entered_name

        if entered_name.lower() != saved_name.lower():
            raise serializers.ValidationError({"name": "Name does not match this account"})

        data["role"] = self.user.role
        data["user_id"] = self.user.id
        data["name"] = saved_name or self.user.email.split("@")[0]
        data["uid"] = self.user.custom_id
        return data
