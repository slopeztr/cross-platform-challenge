from django.core.exceptions import ValidationError

from apps.platforms.models import Platform
from apps.users.models import PlatformUser
from apps.core.authentication import issue_token


def _get_active_platform(platform_id: int) -> Platform:
    try:
        return Platform.objects.get(id=platform_id, is_active=True)
    except Platform.DoesNotExist:
        raise ValidationError('Plataforma no encontrada o inactiva.')


def register(email: str, password: str, platform_id: int, role: str = 'user') -> dict:
    platform = _get_active_platform(platform_id)

    if PlatformUser.objects.filter(email=email, platform=platform).exists():
        raise ValidationError('El email ya está registrado en esta plataforma.')

    user = PlatformUser(email=email, platform=platform, role=role)
    user.set_password(password)
    user.save()

    # Hook para notificaciones — el signal post_save de PlatformUser
    # será escuchado por la app notifications cuando esté implementada.

    return {'user_id': user.id, 'email': user.email, 'token': issue_token(user)}


def login(email: str, password: str, platform_id: int) -> dict:
    platform = _get_active_platform(platform_id)

    try:
        user = PlatformUser.objects.get(email=email, platform=platform)
    except PlatformUser.DoesNotExist:
        raise ValidationError('Credenciales inválidas.')

    if not user.check_password(password):
        raise ValidationError('Credenciales inválidas.')

    if not platform.get_config('allow_inactive_login', True) and not user.is_active:
        raise ValidationError('Usuario inactivo en esta plataforma.')

    return {'user_id': user.id, 'email': user.email, 'token': issue_token(user)}
