import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import LoginOTP
from .serializers import UserSerializer


OTP_EXPIRY_MINUTES = 10


def mask_email(email):
    if not email or '@' not in email:
        return ''
    name, domain = email.split('@', 1)
    if len(name) <= 2:
        masked_name = f'{name[:1]}***'
    else:
        masked_name = f'{name[:2]}***{name[-1:]}'
    return f'{masked_name}@{domain}'


def create_login_otp(user):
    code = f'{secrets.randbelow(1000000):06d}'
    otp = LoginOTP.objects.create(
        user=user,
        challenge_token=secrets.token_urlsafe(32),
        code_hash=make_password(code),
        expires_at=timezone.now() + timedelta(minutes=OTP_EXPIRY_MINUTES),
    )
    subject = 'Your Motorbuy login verification code'
    message = (
        f'Your Motorbuy verification code is {code}. '
        f'It expires in {OTP_EXPIRY_MINUTES} minutes. '
        'If you did not request this, please ignore this email.'
    )
    try:
        send_mail(
            subject,
            message,
            getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@motorbuy.local'),
            [user.email],
            fail_silently=False,
        )
    except Exception as exc:
        print(f'[EMAIL OTP DEMO] To: {user.email} | Code: {code} | Email error: {exc}')
    return otp


def otp_challenge_response(user):
    if not user.email:
        return Response(
            {'detail': 'This account does not have an email address for verification.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    otp = create_login_otp(user)
    return Response(
        {
            'mfa_required': True,
            'mfa_token': otp.challenge_token,
            'delivery': 'email',
            'email': mask_email(user.email),
            'expires_in_minutes': OTP_EXPIRY_MINUTES,
            'detail': 'Verification code sent to your email.',
        },
        status=status.HTTP_200_OK,
    )


def token_payload(user, request, customer=None):
    refresh = RefreshToken.for_user(user)
    payload = {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': UserSerializer(user, context={'request': request}).data,
    }
    if customer is not None:
        payload['customer'] = customer
    return payload


def verify_login_otp(request, customer_serializer=None):
    challenge_token = request.data.get('mfa_token')
    code = request.data.get('code')
    if not challenge_token or not code:
        return Response(
            {'detail': 'Verification token and code are required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    otp = (
        LoginOTP.objects.select_related('user')
        .filter(challenge_token=challenge_token)
        .first()
    )
    if otp is None or otp.is_used:
        return Response(
            {'detail': 'Invalid or already used verification code.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if otp.is_expired:
        return Response(
            {'detail': 'Verification code has expired. Please login again.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not check_password(str(code).strip(), otp.code_hash):
        return Response(
            {'detail': 'Invalid verification code.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    otp.used_at = timezone.now()
    otp.save(update_fields=['used_at'])
    user = otp.user
    customer = None
    if customer_serializer is not None:
        account = getattr(user, 'customer_account', None)
        customer = customer_serializer(account.crm_customer, context={'request': request}).data if account else None
    return Response(token_payload(user, request, customer=customer), status=status.HTTP_200_OK)
