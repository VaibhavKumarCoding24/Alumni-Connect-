from rest_framework import serializers

from .models import Query, Answer


def get_display_name(user):
    if not user:
        return None

    full_name = f"{user.first_name} {user.last_name}".strip()
    return full_name or user.email.split("@")[0]


def build_user_identity(user):
    if not user:
        return None

    full_name = get_display_name(user)
    return {
        "id": user.id,
        "custom_id": user.custom_id,
        "email": user.email,
        "role": user.role,
        "name": full_name,
        "uid": user.custom_id,
    }


class QuerySerializer(serializers.ModelSerializer):
    student = serializers.SerializerMethodField()
    accepted_by = serializers.SerializerMethodField()
    student_name = serializers.SerializerMethodField()
    student_email = serializers.SerializerMethodField()
    accepted_by_name = serializers.SerializerMethodField()
    accepted_by_email = serializers.SerializerMethodField()

    class Meta:
        model = Query
        fields = [
            "id",
            "query_id",
            "title",
            "description",
            "status",
            "student",
            "student_name",
            "student_email",
            "accepted_by",
            "accepted_by_name",
            "accepted_by_email",
            "created_at",
        ]

    def get_student(self, obj):
        return build_user_identity(obj.student)

    def get_student_name(self, obj):
        return get_display_name(obj.student)

    def get_student_email(self, obj):
        return obj.student.email if obj.student else None

    def get_accepted_by(self, obj):
        return build_user_identity(obj.accepted_by)

    def get_accepted_by_name(self, obj):
        return get_display_name(obj.accepted_by)

    def get_accepted_by_email(self, obj):
        return obj.accepted_by.email if obj.accepted_by else None


class AnswerSerializer(serializers.ModelSerializer):
    alumni = serializers.SerializerMethodField()
    alumni_name = serializers.SerializerMethodField()
    alumni_email = serializers.SerializerMethodField()

    class Meta:
        model = Answer
        fields = [
            "id",
            "query",
            "alumni",
            "alumni_name",
            "alumni_email",
            "content",
            "created_at",
        ]

    def get_alumni(self, obj):
        return build_user_identity(obj.alumni)

    def get_alumni_name(self, obj):
        return get_display_name(obj.alumni)

    def get_alumni_email(self, obj):
        return obj.alumni.email if obj.alumni else None
