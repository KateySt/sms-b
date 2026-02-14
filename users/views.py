import jwt
from django.conf import settings
from django.contrib.auth import get_user_model, authenticate
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from sms.views import Pagination
from users.models import Student, Teacher, Parent
from users.serializers import StudentRegisterSerializer, UserSerializer, \
    TeacherRegisterSerializer, ParentRegisterSerializer, StudentSerializer, TeacherSerializer, ParentSerializer, \
    MeSerializer
from users.utils import create_access_token, create_refresh_token

User = get_user_model()


class RegisterStudentView(APIView):
    permission_classes = [AllowAny]
    serializer_class = StudentRegisterSerializer

    @extend_schema(
        auth=[],
        request=StudentRegisterSerializer,
        responses={201: UserSerializer},
        tags=["Auth"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class StudentsView(ListAPIView):
    queryset = Student.objects.select_related('user', 'classroom').all()
    permission_classes = [AllowAny]
    serializer_class = StudentSerializer
    pagination_class = Pagination

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['classroom__id']
    search_fields = ['user__first_name', 'user__last_name', 'user__email']
    ordering_fields = ['user__first_name', 'user__last_name']


class RegisterTeacherView(APIView):
    permission_classes = [AllowAny]
    serializer_class = TeacherRegisterSerializer

    @extend_schema(
        auth=[],
        request=TeacherRegisterSerializer,
        responses={201: UserSerializer},
        tags=["Auth"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class TeachersView(ListAPIView):
    queryset = Teacher.objects.select_related('user').all()
    permission_classes = [AllowAny]
    serializer_class = TeacherSerializer
    pagination_class = Pagination

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['user__first_name', 'user__last_name', 'user__email']
    ordering_fields = ['user__first_name', 'user__last_name']


class RegisterParentView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ParentRegisterSerializer

    @extend_schema(
        auth=[],
        request=ParentRegisterSerializer,
        responses={201: UserSerializer},
        tags=["Auth"],
    )
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class ParentsView(ListAPIView):
    queryset = Parent.objects.select_related('user').prefetch_related('children__user').all()
    permission_classes = [AllowAny]
    serializer_class = ParentSerializer
    pagination_class = Pagination

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['user__first_name', 'user__last_name', 'user__email']
    ordering_fields = ['user__first_name', 'user__last_name']


class MeView(APIView):

    def get(self, request):
        user = request.user
        serializer = MeSerializer(user, context={"request": request})
        return Response(serializer.data)


class LoginView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(auth=[], tags=["Auth"])
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        user = authenticate(username=email, password=password)

        if not user:
            return Response({"error": "Invalid credentials"}, status=401)

        access_token = create_access_token(user)
        refresh_token = create_refresh_token(user)

        response = Response({
            "message": "Logged in successfully"
        }, status=200)

        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()
        )

        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()
        )

        return response


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(auth=[], tags=["Auth"])
    def post(self, request):
        refresh_token = request.COOKIES.get("refresh_token")
        if not refresh_token:
            return Response({"error": "Refresh token missing"}, status=401)

        try:
            payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=["HS256"])
            if payload.get("token_type") != "refresh":
                raise AuthenticationFailed("Invalid token type")
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("Token expired")
        except jwt.InvalidTokenError:
            raise AuthenticationFailed("Invalid token")

        user = User.objects.filter(id=payload.get("id")).first()
        if not user:
            return Response({"error": "User not found"}, status=404)

        access_token = create_access_token(user)

        response = Response({"message": "Token refreshed"})
        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()
        )
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(auth=[], tags=["Auth"])
    def post(self, request):
        response = Response({"message": "Logged out successfully"})
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        return response
