from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, ValidationError

from .jwt import CustomTokenObtainPairSerializer
from .permissions import IsStudent, IsAlumni
from .models import StudentProfile, AlumniProfile
from .serializers import SignupSerializer


class SignupView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        full_name = " ".join(f"{user.first_name} {user.last_name}".split()) or user.email.split("@")[0]

        return Response(
            {
                "message": "User created successfully",
                "name": full_name,
                "uid": user.custom_id,
            },
            status=status.HTTP_201_CREATED
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CustomTokenObtainPairSerializer(data=request.data)

        try:
            serializer.is_valid(raise_exception=True)
            return Response(serializer.validated_data, status=status.HTTP_200_OK)
        except (AuthenticationFailed, ValidationError) as exc:
            detail = getattr(exc, "detail", {"detail": "Login failed"})
            return Response(detail, status=status.HTTP_401_UNAUTHORIZED)
        except Exception as exc:
            return Response(
                {
                    "detail": "Login server error",
                    "error": str(exc),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class StudentProfileView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def post(self, request):
        profile, _ = StudentProfile.objects.update_or_create(
            user=request.user,
            defaults={
                "department": request.data["department"],
                "branch": request.data.get("branch", ""),
                "graduation_year": request.data["graduation_year"],
                "bio": request.data.get("bio", ""),
                "domain_interest": request.data.get("domain_interest", ""),
                "project_interest": request.data.get("project_interest", ""),
                "location": request.data.get("location", ""),
                "skills": request.data.get("skills", []),
                "current_cgpa": request.data.get("current_cgpa"),
                "current_attendance": request.data.get("current_attendance"),
                "profile_picture_url": request.data.get("profile_picture_url", ""),
                "linkedin_url": request.data.get("linkedin_url", ""),
                "profile_import_source": request.data.get("profile_import_source", ""),
            },
        )
        return Response({"message": "Student profile saved", "id": profile.id})


class AlumniProfileView(APIView):
    permission_classes = [IsAuthenticated, IsAlumni]

    def post(self, request):
        profile, _ = AlumniProfile.objects.update_or_create(
            user=request.user,
            defaults={
                "passing_year": request.data.get("passing_year"),
                "company": request.data["company"],
                "designation": request.data["designation"],
                "experience": request.data["experience"],
                "branch": request.data.get("branch", ""),
                "domain_expertise": request.data.get("domain_expertise", ""),
                "project_focus": request.data.get("project_focus", ""),
                "location": request.data.get("location", ""),
                "skills": request.data.get("skills", []),
                "help_topics": request.data.get("help_topics", []),
                "profile_picture_url": request.data.get("profile_picture_url", ""),
                "linkedin_url": request.data.get("linkedin_url", ""),
                "profile_import_source": request.data.get("profile_import_source", ""),
            },
        )
        return Response({"message": "Alumni profile saved", "id": profile.id})
