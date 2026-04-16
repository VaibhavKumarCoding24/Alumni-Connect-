from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

from accounts.models import User
from .models import Query, Answer, QueryRejection
from accounts.permissions import IsStudent, IsAlumni
from notifications.models import Notification
from .serializers import AnswerSerializer, QuerySerializer



class QueryListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Student → only their queries
        if user.role == User.STUDENT:
            queries = Query.objects.filter(student=user)

        # Alumni → all queries
        elif user.role == User.ALUMNI:
            rejected_query_ids = QueryRejection.objects.filter(alumni=user).values_list("query_id", flat=True)
            queries = Query.objects.exclude(id__in=rejected_query_ids).filter(
                department=user.alumni_profile.department,
                branch=user.alumni_profile.branch,
                domain_interest=user.alumni_profile.domain_expertise
            )

        else:
            queries = Query.objects.none()

        queries = queries.select_related("student", "accepted_by").order_by("-created_at")
        serializer = QuerySerializer(queries, many=True, context={"request": request})
        return Response(serializer.data)


class CreateQueryView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        department_val = request.data.get("department", "B.Tech")
        branch_val = request.data.get("branch", "")
        domain_val = request.data.get("domain", "")

        query = Query.objects.create(
            student=request.user,
            title=request.data["title"],
            description=request.data["description"],
            department=department_val,
            branch=branch_val,
            domain_interest=domain_val
        )
        student_name = request.user.get_full_name() or request.user.email
        alumni_users = User.objects.filter(
            role=User.ALUMNI,
            alumni_profile__department=department_val,
            alumni_profile__branch=branch_val,
            alumni_profile__domain_expertise=domain_val
        )

        for alumni in alumni_users:
            Notification.objects.create(
                user=alumni,
                title="New Query",
                message=f"{student_name} raised a new query: {query.title or query.query_id}"
            )

        return Response({"id": query.id})


class AcceptQueryView(APIView):
    permission_classes = [IsAuthenticated, IsAlumni]

    def post(self, request, query_id):
        query = Query.objects.get(id=query_id)
        if query.status != Query.OPEN:
            return Response({"message": "This query is no longer available"}, status=status.HTTP_400_BAD_REQUEST)

        query.accepted_by = request.user
        query.status = "ACCEPTED"
        query.save()
        QueryRejection.objects.filter(query=query, alumni=request.user).delete()

        alumni_name = request.user.get_full_name() or request.user.email

        alumni_name = request.user.get_full_name() or request.user.email

        Notification.objects.create(
            user=query.student,
            title="Query Accepted",
            message=f"Your query was accepted by alumni {alumni_name}"
        )

        from alumni_connect.models import ChatConversation
        ChatConversation.objects.get_or_create(
            student=query.student,
            alumni=request.user,
            query=query,
            defaults={"topic": query.title}
        )

        return Response({"message": "Query accepted"})


class RejectQueryView(APIView):
    permission_classes = [IsAuthenticated, IsAlumni]

    def post(self, request, query_id):
        query = get_object_or_404(Query, id=query_id)

        if query.status != Query.OPEN:
            return Response(
                {"message": "Only open queries can be rejected"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        note = (request.data.get("note") or "").strip()
        rejection, created = QueryRejection.objects.update_or_create(
            query=query,
            alumni=request.user,
            defaults={"note": note},
        )
        query.status = "REJECTED"
        query.save(update_fields=["status"])

        alumni_name = request.user.get_full_name() or request.user.email
        student_message = f"{alumni_name} declined your query."
        if note:
            student_message = f"{student_message} Note: {note}"

        Notification.objects.create(
            user=query.student,
            title="Query Declined",
            message=student_message,
        )

        return Response(
            {"message": "Query rejected" if created else "Rejection updated", "note": rejection.note},
            status=status.HTTP_200_OK,
        )


class AnswerQueryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, query_id):
        """
        Only students can view answers
        """
        # Use query_id field instead of pk
        query = get_object_or_404(Query, query_id=query_id)
        answers = Answer.objects.filter(query=query).select_related("alumni")
        serializer = AnswerSerializer(answers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, query_id):
        """
        Only alumni can answer
        """
        # Check if user is alumni
        if not hasattr(request.user, "role") or request.user.role != "ALUMNI":
            return Response(
                {"error": "Only alumni can answer queries"},
                status=status.HTTP_403_FORBIDDEN
            )

        # Use query_id field to get the query
        query = get_object_or_404(Query, query_id=query_id)

        # Create the answer
        answer = Answer.objects.create(
            query=query,
            alumni=request.user,
            content=request.data.get("content")
        )

        # Mark query as completed
        query.status = "COMPLETED"
        query.save()

        from alumni_connect.models import ChatConversation
        ChatConversation.objects.get_or_create(
            student=query.student,
            alumni=request.user,
            query=query,
            defaults={"topic": query.title}
        )

        alumni_name = request.user.get_full_name() or request.user.email
        # Notify the student
        Notification.objects.create(
            user=query.student,
            title="Query Answered",
            message=f'Your query has been answered {alumni_name}'
        )

        return Response(
            {"message": "Answer submitted and query marked as completed"},
            status=status.HTTP_201_CREATED
        )
