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
        StudentProfile.objects.create(
            user=request.user,
            department=request.data["department"],
            graduation_year=request.data["graduation_year"],
            bio=request.data.get("bio", "")
        )
        return Response({"message": "Student profile created"})


class AlumniProfileView(APIView):
    permission_classes = [IsAuthenticated, IsAlumni]

    def post(self, request):
        AlumniProfile.objects.create(
            user=request.user,
            company=request.data["company"],
            designation=request.data["designation"],
            experience=request.data["experience"]
        )
        return Response({"message": "Alumni profile created"})
