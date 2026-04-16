from rest_framework import serializers

from accounts.models import AlumniProfile, StudentProfile, User

from .models import (
    AdminApprovalLog,
    ChatConversation,
    ChatMessage,
    Donation,
    EventFeedback,
    JobApplication,
    JobPosting,
    MentorshipFeedback,
    VerificationToken,
)


def user_display(user):
    full_name = f"{user.first_name} {user.last_name}".strip()
    return full_name or user.email.split("@")[0]


class CompactUserSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    profile_picture_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "custom_id", "email", "role", "name", "profile_picture_url"]

    def get_name(self, obj):
        return user_display(obj)

    def get_profile_picture_url(self, obj):
        if obj.role == User.ALUMNI and hasattr(obj, "alumni_profile"):
            return obj.alumni_profile.profile_picture_url
        if obj.role == User.STUDENT and hasattr(obj, "student_profile"):
            return obj.student_profile.profile_picture_url
        return ""


class NetworkConnectionSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    profile = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ["id", "custom_id", "email", "role", "name", "profile"]
        
    def get_name(self, obj):
        return user_display(obj)
        
    def get_profile(self, obj):
        if obj.role == User.ALUMNI and hasattr(obj, "alumni_profile"):
            # Exclude user object to prevent circular/redundant data
            data = AlumniProfileSerializer(obj.alumni_profile).data
            data.pop("user", None)
            return data
        if obj.role == User.STUDENT and hasattr(obj, "student_profile"):
            data = StudentProfileSerializer(obj.student_profile).data
            data.pop("user", None)
            return data
        return None


class StudentProfileSerializer(serializers.ModelSerializer):
    user = CompactUserSerializer(read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            "user",
            "department",
            "branch",
            "graduation_year",
            "bio",
            "domain_interest",
            "project_interest",
            "location",
            "skills",
            "current_cgpa",
            "current_attendance",
            "profile_picture_url",
            "linkedin_url",
            "profile_import_source",
        ]


class AlumniProfileSerializer(serializers.ModelSerializer):
    user = CompactUserSerializer(read_only=True)

    class Meta:
        model = AlumniProfile
        fields = [
            "user",
            "passing_year",
            "company",
            "designation",
            "experience",
            "verified",
            "branch",
            "domain_expertise",
            "project_focus",
            "location",
            "skills",
            "help_topics",
            "profile_picture_url",
            "linkedin_url",
            "profile_import_source",
        ]


class VerificationTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = VerificationToken
        fields = [
            "id",
            "token",
            "purpose",
            "status",
            "expires_at",
            "approved_at",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["token", "status", "approved_at", "created_at"]


class AdminApprovalLogSerializer(serializers.ModelSerializer):
    target_user = CompactUserSerializer(read_only=True)
    admin = CompactUserSerializer(read_only=True)

    class Meta:
        model = AdminApprovalLog
        fields = ["id", "target_user", "admin", "action", "notes", "payload", "created_at"]


class ChatMessageSerializer(serializers.ModelSerializer):
    sender = CompactUserSerializer(read_only=True)

    class Meta:
        model = ChatMessage
        fields = ["id", "sender", "message", "is_read", "created_at"]


class ChatConversationSerializer(serializers.ModelSerializer):
    student = CompactUserSerializer(read_only=True)
    alumni = CompactUserSerializer(read_only=True)
    messages = ChatMessageSerializer(many=True, read_only=True)
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = ChatConversation
        fields = [
            "id",
            "slug",
            "student",
            "alumni",
            "query",
            "topic",
            "last_message_at",
            "created_at",
            "unread_count",
            "messages",
        ]

    def get_unread_count(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return 0
        return obj.messages.exclude(sender=user).filter(is_read=False).count()


class JobPostingSerializer(serializers.ModelSerializer):
    alumni = CompactUserSerializer(read_only=True)
    application_count = serializers.IntegerField(source="applications.count", read_only=True)

    class Meta:
        model = JobPosting
        fields = [
            "id",
            "alumni",
            "title",
            "company",
            "location",
            "skills",
            "branch_preference",
            "employment_type",
            "description",
            "application_link",
            "is_active",
            "application_count",
            "created_at",
        ]


class JobApplicationSerializer(serializers.ModelSerializer):
    student = CompactUserSerializer(read_only=True)
    job = JobPostingSerializer(read_only=True)

    class Meta:
        model = JobApplication
        fields = ["id", "job", "student", "statement", "status", "created_at"]


class MentorshipFeedbackSerializer(serializers.ModelSerializer):
    student = CompactUserSerializer(read_only=True)
    alumni = CompactUserSerializer(read_only=True)

    class Meta:
        model = MentorshipFeedback
        fields = ["id", "student", "alumni", "query", "rating", "feedback", "created_at"]


class EventFeedbackSerializer(serializers.ModelSerializer):
    user = CompactUserSerializer(read_only=True)

    class Meta:
        model = EventFeedback
        fields = ["id", "event", "user", "rating", "feedback", "created_at"]


class DonationSerializer(serializers.ModelSerializer):
    alumni = CompactUserSerializer(read_only=True)

    class Meta:
        model = Donation
        fields = ["id", "alumni", "amount", "purpose", "note", "status", "contributed_at"]
