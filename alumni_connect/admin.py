from django.contrib import admin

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


admin.site.register(VerificationToken)
admin.site.register(AdminApprovalLog)
admin.site.register(ChatConversation)
admin.site.register(ChatMessage)
admin.site.register(JobPosting)
admin.site.register(JobApplication)
admin.site.register(MentorshipFeedback)
admin.site.register(EventFeedback)
admin.site.register(Donation)
