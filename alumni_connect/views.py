from collections import Counter

from django.db.models import Avg, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import AlumniProfile, StudentProfile, User
from accounts.permissions import IsAlumni, IsStudent
from events.models import Event
from queries.models import Query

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
from .serializers import (
    AdminApprovalLogSerializer,
    AlumniProfileSerializer,
    ChatConversationSerializer,
    ChatMessageSerializer,
    DonationSerializer,
    EventFeedbackSerializer,
    JobApplicationSerializer,
    JobPostingSerializer,
    MentorshipFeedbackSerializer,
    NetworkConnectionSerializer,
    StudentProfileSerializer,
    VerificationTokenSerializer,
)


def _safe_list(value):
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return []


def _match_score(student_profile, alumni_profile):
    student_terms = {
        student_profile.branch.lower(),
        student_profile.domain_interest.lower(),
        student_profile.project_interest.lower(),
        *[skill.lower() for skill in _safe_list(student_profile.skills)],
    }
    alumni_terms = {
        alumni_profile.branch.lower(),
        alumni_profile.domain_expertise.lower(),
        alumni_profile.project_focus.lower(),
        *[skill.lower() for skill in _safe_list(alumni_profile.skills)],
    }
    student_terms.discard("")
    alumni_terms.discard("")
    return len(student_terms.intersection(alumni_terms))


class AlumniConnectOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_students = StudentProfile.objects.count()
        total_alumni = AlumniProfile.objects.count()
        verified_alumni = AlumniProfile.objects.filter(verified=True).count()
        open_jobs = JobPosting.objects.filter(is_active=True).count()
        donations_total = Donation.objects.filter(status=Donation.RECEIVED).aggregate(total=Sum("amount"))["total"] or 0

        recommended_matches = []
        if request.user.role == User.STUDENT and hasattr(request.user, "student_profile"):
            student_profile = request.user.student_profile
            alumni_candidates = AlumniProfile.objects.select_related("user").filter(verified=True)
            scored = []
            for profile in alumni_candidates:
                score = _match_score(student_profile, profile)
                if score > 0:
                    scored.append((profile, score))
            scored.sort(key=lambda item: (-item[1], -(item[0].experience or 0)))
            recommended_matches = [
                {
                    **AlumniProfileSerializer(profile).data,
                    "match_score": score,
                    "match_reason": f"{profile.domain_expertise} + {profile.project_focus}",
                }
                for profile, score in scored[:5]
            ]
        elif request.user.role == User.ALUMNI and hasattr(request.user, "alumni_profile"):
            alumni_profile = request.user.alumni_profile
            student_candidates = StudentProfile.objects.select_related("user")
            scored = []
            for profile in student_candidates:
                score = _match_score(profile, alumni_profile)
                if score > 0:
                    scored.append((profile, score))
            scored.sort(key=lambda item: (-item[1], item[0].graduation_year))
            recommended_matches = [
                {
                    **StudentProfileSerializer(profile).data,
                    "match_score": score,
                    "match_reason": f"{profile.domain_interest} + {profile.project_interest}",
                }
                for profile, score in scored[:5]
            ]

        return Response(
            {
                "counts": {
                    "students": total_students,
                    "alumni": total_alumni,
                    "verified_alumni": verified_alumni,
                    "open_jobs": open_jobs,
                    "donations_total": float(donations_total),
                },
                "recommended_matches": recommended_matches,
                "feature_groups": [
                    {"title": "Verification", "items": ["Verified badge", "Token validation", "Approval logs"]},
                    {"title": "Collaboration", "items": ["Live chat", "Query matching", "Advanced directory"]},
                    {"title": "Growth", "items": ["Jobs", "Feedback", "LinkedIn import", "Donations"]},
                ],
            }
        )


class AlumniDirectorySearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = request.query_params.get("role", "alumni").upper()
        branch = request.query_params.get("branch", "").strip()
        domain = request.query_params.get("domain", "").strip()
        company = request.query_params.get("company", "").strip()
        skills = [skill.strip().lower() for skill in request.query_params.getlist("skills") if skill.strip()]
        location = request.query_params.get("location", "").strip()

        if role == User.STUDENT:
            queryset = StudentProfile.objects.select_related("user")
            if branch:
                queryset = queryset.filter(branch__icontains=branch)
            if domain:
                queryset = queryset.filter(domain_interest__icontains=domain)
            if location:
                queryset = queryset.filter(location__icontains=location)
            results = [
                profile
                for profile in queryset
                if not skills or set(skills).intersection({item.lower() for item in _safe_list(profile.skills)})
            ]
            return Response(StudentProfileSerializer(results, many=True).data)

        queryset = AlumniProfile.objects.select_related("user")
        if branch:
            queryset = queryset.filter(branch__icontains=branch)
        if domain:
            queryset = queryset.filter(Q(domain_expertise__icontains=domain) | Q(project_focus__icontains=domain))
        if company:
            queryset = queryset.filter(company__icontains=company)
        if location:
            queryset = queryset.filter(location__icontains=location)
        results = [
            profile
            for profile in queryset
            if not skills or set(skills).intersection({item.lower() for item in _safe_list(profile.skills)})
        ]
        return Response(AlumniProfileSerializer(results, many=True).data)


class AlumniAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_queries = Query.objects.count()
        completed_queries = Query.objects.filter(status=Query.COMPLETED).count()
        success_rate = round((completed_queries / total_queries) * 100, 1) if total_queries else 0
        active_alumni = (
            AlumniProfile.objects.filter(
                Q(user__accepted_queries__isnull=False)
                | Q(user__sent_chat_messages__isnull=False)
                | Q(user__job_postings__isnull=False)
            )
            .distinct()
            .count()
        )
        total_registrations = sum(event.registered_users.count() for event in Event.objects.all())
        avg_mentorship_rating = MentorshipFeedback.objects.aggregate(avg=Avg("rating"))["avg"] or 0
        avg_event_rating = EventFeedback.objects.aggregate(avg=Avg("rating"))["avg"] or 0
        top_domains = Counter(
            profile.domain_expertise for profile in AlumniProfile.objects.exclude(domain_expertise="")
        ).most_common(5)
        event_participation = [
            {"event": event.title, "participants": event.registered_users.count()}
            for event in Event.objects.order_by("-date")[:5]
        ]

        return Response(
            {
                "summary": {
                    "active_alumni": active_alumni,
                    "query_success_rate": success_rate,
                    "event_participation_total": total_registrations,
                    "avg_mentorship_rating": round(avg_mentorship_rating, 1),
                    "avg_event_rating": round(avg_event_rating, 1),
                },
                "charts": {
                    "alumni_activity_stats": {
                        "labels": ["Verified", "Active mentors", "Job posters"],
                        "values": [
                            AlumniProfile.objects.filter(verified=True).count(),
                            active_alumni,
                            JobPosting.objects.values("alumni").distinct().count(),
                        ],
                    },
                    "query_success_rate": {
                        "labels": ["Open", "Accepted", "Completed"],
                        "values": [
                            Query.objects.filter(status=Query.OPEN).count(),
                            Query.objects.filter(status=Query.ACCEPTED).count(),
                            completed_queries,
                        ],
                    },
                    "event_participation": event_participation,
                    "top_domains": [{"domain": domain, "count": count} for domain, count in top_domains],
                },
            }
        )


class VerificationTokenView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tokens = VerificationToken.objects.filter(user=request.user).order_by("-created_at")
        return Response(VerificationTokenSerializer(tokens, many=True).data)

    def post(self, request):
        token = VerificationToken.objects.create(
            user=request.user,
            purpose=request.data.get("purpose", "ALUMNI_VERIFICATION"),
            metadata={
                "linkedin_url": request.data.get("linkedin_url", ""),
                "company": request.data.get("company", ""),
            },
        )
        return Response(VerificationTokenSerializer(token).data, status=status.HTTP_201_CREATED)


class VerificationValidateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token_value = request.data.get("token", "").strip().upper()
        token = get_object_or_404(VerificationToken, token=token_value)
        token.mark_expired_if_needed()
        return Response(
            {
                "token": token.token,
                "status": token.status,
                "is_valid": token.is_valid,
                "expires_at": token.expires_at,
                "user_id": token.user_id,
            }
        )


class VerificationApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, token_id):
        if request.user.role != User.ADMIN:
            return Response({"detail": "Admin access required"}, status=status.HTTP_403_FORBIDDEN)

        token = get_object_or_404(VerificationToken, id=token_id)
        action = request.data.get("action", "approve").lower()
        notes = request.data.get("notes", "")
        token.mark_expired_if_needed()

        if action == "approve" and token.is_valid:
            token.status = VerificationToken.APPROVED
            token.approved_at = timezone.now()
            token.approved_by = request.user
            token.save(update_fields=["status", "approved_at", "approved_by"])
            if hasattr(token.user, "alumni_profile"):
                token.user.alumni_profile.verified = True
                token.user.alumni_profile.save(update_fields=["verified"])
            log_action = "VERIFICATION_APPROVED"
        else:
            token.status = VerificationToken.REJECTED
            token.approved_by = request.user
            token.save(update_fields=["status", "approved_by"])
            log_action = "VERIFICATION_REJECTED"

        log = AdminApprovalLog.objects.create(
            target_user=token.user,
            admin=request.user,
            action=log_action,
            notes=notes,
            verification_token=token,
            payload={"token": token.token, "purpose": token.purpose},
        )
        return Response({"token": VerificationTokenSerializer(token).data, "log": AdminApprovalLogSerializer(log).data})


class ApprovalLogListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = AdminApprovalLog.objects.select_related("target_user", "admin").order_by("-created_at")
        if request.user.role != User.ADMIN:
            queryset = queryset.filter(target_user=request.user)
        return Response(AdminApprovalLogSerializer(queryset, many=True).data)


class ChatConversationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = ChatConversation.objects.select_related("student", "alumni").prefetch_related("messages")
        queryset = queryset.filter(Q(student=request.user) | Q(alumni=request.user))
        return Response(ChatConversationSerializer(queryset, many=True, context={"request": request}).data)

    def post(self, request):
        alumni = get_object_or_404(User, id=request.data.get("alumni_id"), role=User.ALUMNI)
        student = request.user
        if request.user.role == User.ALUMNI:
            student = get_object_or_404(User, id=request.data.get("student_id"), role=User.STUDENT)
            alumni = request.user
        if student.role != User.STUDENT:
            return Response({"detail": "A student participant is required"}, status=status.HTTP_400_BAD_REQUEST)

        query = Query.objects.filter(id=request.data.get("query_id")).first()
        conversation = ChatConversation.objects.create(
            student=student,
            alumni=alumni,
            query=query,
            topic=request.data.get("topic", ""),
        )
        return Response(ChatConversationSerializer(conversation, context={"request": request}).data, status=status.HTTP_201_CREATED)


class ChatMessageListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        conversation = get_object_or_404(ChatConversation, id=conversation_id)
        if request.user not in [conversation.student, conversation.alumni]:
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        conversation.messages.exclude(sender=request.user).filter(is_read=False).update(is_read=True)
        return Response(ChatMessageSerializer(conversation.messages.all(), many=True).data)

class NetworkConnectionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        # Find all conversations involving this user
        conversations = ChatConversation.objects.filter(Q(student=user) | Q(alumni=user)).select_related("student", "alumni")
        
        connections = set()
        for convo in conversations:
            if convo.student != user:
                connections.add(convo.student)
            if convo.alumni != user:
                connections.add(convo.alumni)
                
        serializer = NetworkConnectionSerializer(list(connections), many=True)
        return Response({
            "count": len(connections),
            "connections": serializer.data
        })

    def post(self, request, conversation_id):
        conversation = get_object_or_404(ChatConversation, id=conversation_id)
        if request.user not in [conversation.student, conversation.alumni]:
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        message_text = (request.data.get("message") or "").strip()
        if not message_text:
            return Response({"detail": "Message is required"}, status=status.HTTP_400_BAD_REQUEST)
        message = ChatMessage.objects.create(conversation=conversation, sender=request.user, message=message_text)
        conversation.last_message_at = message.created_at
        conversation.save(update_fields=["last_message_at"])
        return Response(ChatMessageSerializer(message).data, status=status.HTTP_201_CREATED)


class JobPostingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = JobPosting.objects.select_related("alumni").all()
        if request.user.role == User.ALUMNI:
            queryset = queryset.filter(Q(alumni=request.user) | Q(is_active=True))
        else:
            queryset = queryset.filter(is_active=True)
        return Response(JobPostingSerializer(queryset, many=True).data)

    def post(self, request):
        if request.user.role != User.ALUMNI:
            return Response({"detail": "Only alumni can post jobs"}, status=status.HTTP_403_FORBIDDEN)
        serializer = JobPostingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = serializer.save(alumni=request.user)
        return Response(JobPostingSerializer(job).data, status=status.HTTP_201_CREATED)


class JobApplyView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request, job_id):
        job = get_object_or_404(JobPosting, id=job_id, is_active=True)
        application, created = JobApplication.objects.get_or_create(
            job=job,
            student=request.user,
            defaults={"statement": request.data.get("statement", "")},
        )
        if not created:
            application.statement = request.data.get("statement", application.statement)
            application.save(update_fields=["statement"])
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(JobApplicationSerializer(application).data, status=response_status)


class JobApplicationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = JobApplication.objects.select_related("job", "student", "job__alumni")
        if request.user.role == User.STUDENT:
            queryset = queryset.filter(student=request.user)
        elif request.user.role == User.ALUMNI:
            queryset = queryset.filter(job__alumni=request.user)
        else:
            queryset = queryset.none()
        return Response(JobApplicationSerializer(queryset, many=True).data)


class MentorshipFeedbackView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        queryset = MentorshipFeedback.objects.select_related("student", "alumni").filter(student=request.user)
        return Response(MentorshipFeedbackSerializer(queryset, many=True).data)

    def post(self, request):
        alumni = get_object_or_404(User, id=request.data.get("alumni_id"), role=User.ALUMNI)
        feedback = MentorshipFeedback.objects.create(
            student=request.user,
            alumni=alumni,
            query=Query.objects.filter(id=request.data.get("query_id")).first(),
            rating=int(request.data.get("rating", 5)),
            feedback=request.data.get("feedback", ""),
        )
        return Response(MentorshipFeedbackSerializer(feedback).data, status=status.HTTP_201_CREATED)


class EventFeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = EventFeedback.objects.select_related("user", "event").filter(user=request.user)
        return Response(EventFeedbackSerializer(queryset, many=True).data)

    def post(self, request):
        event = get_object_or_404(Event, id=request.data.get("event_id"))
        feedback, _ = EventFeedback.objects.update_or_create(
            event=event,
            user=request.user,
            defaults={
                "rating": int(request.data.get("rating", 5)),
                "feedback": request.data.get("feedback", ""),
            },
        )
        return Response(EventFeedbackSerializer(feedback).data, status=status.HTTP_201_CREATED)


class ProfileImportView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        linkedin_url = request.data.get("linkedin_url", "")
        profile_payload = request.data.get("profile", {})
        import_source = request.data.get("source", "LinkedIn")

        if request.user.role == User.STUDENT:
            profile, _ = StudentProfile.objects.get_or_create(
                user=request.user,
                defaults={
                    "department": request.data.get("department", "Engineering"),
                    "graduation_year": request.data.get("graduation_year", timezone.now().year + 1),
                },
            )
            profile.linkedin_url = linkedin_url
            profile.profile_import_source = import_source
            profile.bio = profile_payload.get("headline", profile.bio)
            profile.location = profile_payload.get("location", profile.location)
            profile.skills = profile_payload.get("skills", profile.skills)
            profile.save()
            return Response(StudentProfileSerializer(profile).data)

        profile, _ = AlumniProfile.objects.get_or_create(
            user=request.user,
            defaults={
                "company": request.data.get("company", "Independent"),
                "designation": request.data.get("designation", "Mentor"),
                "experience": request.data.get("experience", 1),
            },
        )
        profile.linkedin_url = linkedin_url
        profile.profile_import_source = import_source
        profile.location = profile_payload.get("location", profile.location)
        profile.skills = profile_payload.get("skills", profile.skills)
        profile.domain_expertise = profile_payload.get("domain", profile.domain_expertise)
        profile.save()
        return Response(AlumniProfileSerializer(profile).data)


class DonationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = Donation.objects.select_related("alumni")
        if request.user.role == User.ALUMNI:
            queryset = queryset.filter(alumni=request.user)
        summary = Donation.objects.filter(status=Donation.RECEIVED).aggregate(total=Sum("amount"))
        return Response(
            {
                "summary": {
                    "total_received": float(summary["total"] or 0),
                    "contributors": Donation.objects.values("alumni").distinct().count(),
                },
                "items": DonationSerializer(queryset, many=True).data,
            }
        )

    def post(self, request):
        if request.user.role != User.ALUMNI:
            return Response({"detail": "Only alumni can contribute"}, status=status.HTTP_403_FORBIDDEN)
        donation = Donation.objects.create(
            alumni=request.user,
            amount=request.data.get("amount", 0),
            purpose=request.data.get("purpose", "Alumni contribution"),
            note=request.data.get("note", ""),
            status=request.data.get("status", Donation.RECEIVED),
        )
        return Response(DonationSerializer(donation).data, status=status.HTTP_201_CREATED)


class AlumniDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsAlumni]

    def get(self, request):
        alumni = request.user
        open_queries = Query.objects.filter(status=Query.OPEN).count()
        my_jobs = JobPosting.objects.filter(alumni=alumni).count()
        active_chats = ChatConversation.objects.filter(alumni=alumni).count()
        contribution_total = Donation.objects.filter(alumni=alumni, status=Donation.RECEIVED).aggregate(total=Sum("amount"))["total"] or 0
        average_rating = MentorshipFeedback.objects.filter(alumni=alumni).aggregate(avg=Avg("rating"))["avg"] or 0

        tiles = [
            {"label": "Mentor Queue", "icon": "chatbox-ellipses-outline", "badge": open_queries, "accent": "#FF8B5E", "route": "AluminiQuery"},
            {"label": "Live Chats", "icon": "paper-plane-outline", "badge": active_chats, "accent": "#E59A56", "route": "AlumniConnect"},
            {"label": "Jobs Posted", "icon": "briefcase-outline", "badge": my_jobs, "accent": "#D88C49", "route": "JobScreen"},
            {"label": "Impact", "icon": "heart-outline", "badge": f"INR {int(contribution_total)}", "accent": "#7AA67A", "route": "DonationsScreen"},
            {"label": "Ratings", "icon": "star-outline", "badge": round(average_rating, 1), "accent": "#F2A65A", "route": "AlumniConnect"},
            {"label": "Events", "icon": "calendar-outline", "badge": alumni.registered_events.count(), "accent": "#F0A56A", "route": "AlumniEventsPreview"},
        ]
        return Response(
            {
                "headline": {
                    "title": "Alumni command center",
                    "subtitle": "Track mentoring impact, jobs, live conversations, and contributions from one dashboard.",
                },
                "stats": {
                    "open_queries": open_queries,
                    "active_chats": active_chats,
                    "jobs_posted": my_jobs,
                    "contributions": float(contribution_total),
                    "avg_rating": round(average_rating, 1),
                },
                "tiles": tiles,
            }
        )
