import jwt
from datetime import datetime, timedelta, timezone

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed


def issue_token(user) -> str:
    payload = {
        'user_id': user.id,
        'email': user.email,
        'platform_id': user.platform_id,
        'exp': datetime.now(timezone.utc) + timedelta(hours=24),
        'iat': datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])


class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ', 1)[1]
        try:
            payload = decode_token(token)
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token expirado.')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Token inválido.')

        from apps.users.models import PlatformUser
        try:
            user = PlatformUser.objects.select_related('platform').get(
                id=payload['user_id'],
                platform_id=payload['platform_id'],
            )
        except PlatformUser.DoesNotExist:
            raise AuthenticationFailed('Usuario no encontrado.')

        return (user, token)


class JWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = 'apps.core.authentication.JWTAuthentication'
    name = 'BearerAuth'

    def get_security_definition(self, auto_schema):
        return {'type': 'http', 'scheme': 'bearer'}
