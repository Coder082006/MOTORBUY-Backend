from django.contrib.auth import authenticate
from django.db.models import Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .auth_otp import otp_challenge_response, verify_login_otp
from .models import CustomUser
from .permissions import IsAdminUser
from .serializers import ChangePasswordSerializer, RegisterSerializer, UserSerializer


class LoginView(APIView):
    """POST /api/auth/login/ - authenticate a user and return JWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')

        if not username or not password:
            return Response(
                {'detail': 'Username and password are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        login_user = CustomUser.objects.filter(
            Q(username__iexact=username) | Q(email__iexact=username)
        ).first()
        auth_username = login_user.username if login_user else username
        user = authenticate(request, username=auth_username, password=password)
        if user is None:
            inactive_user = login_user or CustomUser.objects.filter(username=username).first()
            if (
                inactive_user
                and inactive_user.check_password(password)
                and not inactive_user.is_active
            ):
                return Response(
                    {'detail': 'This account is disabled.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if user is None:
            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {'detail': 'This account is disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.role == CustomUser.Role.CUSTOMER:
            return Response(
                {'detail': 'Use customer shop login for customer accounts.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        return otp_challenge_response(user)


class VerifyLoginOTPView(APIView):
    """POST /api/auth/verify-otp/ - verify staff login OTP and return JWT tokens."""

    permission_classes = [AllowAny]

    def post(self, request):
        response = verify_login_otp(request)
        if response.status_code != status.HTTP_200_OK:
            return response

        user_role = response.data.get('user', {}).get('role')
        if user_role == CustomUser.Role.CUSTOMER:
            return Response(
                {'detail': 'Use customer shop login for customer accounts.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return response


class LogoutView(APIView):
    """POST /api/auth/logout/ - blacklist the submitted refresh token."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'detail': 'Refresh token is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {'detail': 'Invalid refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {'detail': 'Logged out successfully.'},
            status=status.HTTP_205_RESET_CONTENT,
        )


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ - allow admins to create staff accounts."""

    queryset = CustomUser.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [IsAdminUser]


class ProfileView(generics.RetrieveUpdateAPIView):
    """GET/PUT /api/auth/profile/ - retrieve or update the logged-in user."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/ - change the logged-in user's password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {'detail': 'Password changed successfully.'},
            status=status.HTTP_200_OK,
        )


class UserListView(generics.ListAPIView):
    """GET /api/users/ - list all users for admins."""

    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/DELETE /api/users/<id>/ - manage one user for admins."""

    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    lookup_field = 'id'



