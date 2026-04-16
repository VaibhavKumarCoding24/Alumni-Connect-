import secrets
from decimal import Decimal
from uuid import uuid4

from django.conf import settings
from django.db import models
from django.utils import timezone

from events.models import Event
from queries.models import Query


User = settings.AUTH_USER_MODEL


class VerificationToken(models.Model):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
        (EXPIRED, "Expired"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="verification_tokens")
    token = models.CharField(max_length=24, unique=True, editable=False)
    purpose = models.CharField(max_length=80, default="ALUMNI_VERIFICATION")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    expires_at = models.DateTimeField()
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_verification_tokens",
    )
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.token:
            self.token = secrets.token_hex(6).upper()
        if not self.expires_at:
            self.expires_at = timezone.now() + timezone.timedelta(days=7)
        super().save(*args, **kwargs)

    @property
    def is_valid(self):
        return self.status == self.PENDING and self.expires_at > timezone.now()

    def mark_expired_if_needed(self):
        if self.status == self.PENDING and self.expires_at <= timezone.now():
            self.status = self.EXPIRED
            self.save(update_fields=["status"])


class AdminApprovalLog(models.Model):
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="approval_logs")
    admin = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="admin_actions")
    action = models.CharField(max_length=80)
    notes = models.TextField(blank=True, default="")
    verification_token = models.ForeignKey(
        VerificationToken,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_logs",
    )
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ChatConversation(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="student_conversations")
    alumni = models.ForeignKey(User, on_delete=models.CASCADE, related_name="alumni_conversations")
    query = models.ForeignKey(Query, on_delete=models.SET_NULL, null=True, blank=True, related_name="conversations")
    topic = models.CharField(max_length=200, blank=True, default="")
    slug = models.CharField(max_length=36, unique=True, editable=False)
    last_message_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_message_at", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = str(uuid4())
        super().save(*args, **kwargs)


class ChatMessage(models.Model):
    conversation = models.ForeignKey(ChatConversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_chat_messages")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class JobPosting(models.Model):
    FULL_TIME = "FULL_TIME"
    INTERN = "INTERN"
    CONTRACT = "CONTRACT"

    EMPLOYMENT_CHOICES = [
        (FULL_TIME, "Full Time"),
        (INTERN, "Internship"),
        (CONTRACT, "Contract"),
    ]

    alumni = models.ForeignKey(User, on_delete=models.CASCADE, related_name="job_postings")
    title = models.CharField(max_length=160)
    company = models.CharField(max_length=120)
    location = models.CharField(max_length=120, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    branch_preference = models.CharField(max_length=120, blank=True, default="")
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_CHOICES, default=FULL_TIME)
    description = models.TextField()
    application_link = models.URLField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class JobApplication(models.Model):
    APPLIED = "APPLIED"
    REVIEWING = "REVIEWING"
    SHORTLISTED = "SHORTLISTED"
    REJECTED = "REJECTED"

    STATUS_CHOICES = [
        (APPLIED, "Applied"),
        (REVIEWING, "Reviewing"),
        (SHORTLISTED, "Shortlisted"),
        (REJECTED, "Rejected"),
    ]

    job = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="applications")
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="job_applications")
    statement = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=APPLIED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("job", "student")
        ordering = ["-created_at"]


class MentorshipFeedback(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="mentorship_feedbacks")
    alumni = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_mentorship_feedbacks")
    query = models.ForeignKey(Query, on_delete=models.SET_NULL, null=True, blank=True, related_name="feedbacks")
    rating = models.PositiveSmallIntegerField(default=5)
    feedback = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class EventFeedback(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="feedbacks")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="event_feedbacks")
    rating = models.PositiveSmallIntegerField(default=5)
    feedback = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("event", "user")
        ordering = ["-created_at"]


class Donation(models.Model):
    PLEDGED = "PLEDGED"
    RECEIVED = "RECEIVED"

    STATUS_CHOICES = [
        (PLEDGED, "Pledged"),
        (RECEIVED, "Received"),
    ]

    alumni = models.ForeignKey(User, on_delete=models.CASCADE, related_name="donations")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    purpose = models.CharField(max_length=160)
    note = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=RECEIVED)
    contributed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-contributed_at"]
