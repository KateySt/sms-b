import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

User = get_user_model()
JWT_SETTINGS = getattr(settings, "SIMPLE_JWT", {})


class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        token = request.COOKIES.get("access_token")
        if not token:
            return None

        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            if payload.get("token_type") != "access":
                raise AuthenticationFailed("Invalid token type")
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed("Token has expired")
        except jwt.InvalidTokenError:
            raise AuthenticationFailed("Invalid token")

        try:
            user = User.objects.get(
                id=payload.get("id"),
                is_active=JWT_SETTINGS.get("CHECK_USER_IS_ACTIVE", True)
            )
        except User.DoesNotExist:
            raise AuthenticationFailed("User does not exist")

        return (user, token)
