from django.core.exceptions import ValidationError

from apps.devices.models import Device
from apps.users.models import PlatformUser


def list_for_user(user: PlatformUser) -> list:
    return list(Device.objects.filter(user=user).order_by('-last_seen'))


def register(user: PlatformUser, name: str, ip_address: str) -> Device:
    max_devices = user.platform.get_config('max_devices', 5)
    current_count = Device.objects.filter(user=user).count()

    if current_count >= max_devices:
        raise ValidationError(
            f"Límite de dispositivos alcanzado para esta plataforma ({max_devices})."
        )

    if Device.objects.filter(user=user, name=name).exists():
        raise ValidationError(f"Ya existe un dispositivo con el nombre '{name}'.")

    return Device.objects.create(user=user, name=name, ip_address=ip_address)


def update(user: PlatformUser, device_id: int, **fields) -> Device:
    device = _get_user_device(user, device_id)

    if 'name' in fields and fields['name'] != device.name:
        if Device.objects.filter(user=user, name=fields['name']).exists():
            raise ValidationError(f"Ya existe un dispositivo con el nombre '{fields['name']}'.")
        device.name = fields['name']

    if 'ip_address' in fields:
        device.ip_address = fields['ip_address']

    if 'is_active' in fields:
        device.is_active = fields['is_active']

    device.save()
    return device


def delete(user: PlatformUser, device_id: int) -> None:
    device = _get_user_device(user, device_id)
    device.delete()


def _get_user_device(user: PlatformUser, device_id: int) -> Device:
    try:
        return Device.objects.get(id=device_id, user=user)
    except Device.DoesNotExist:
        raise ValidationError('Dispositivo no encontrado.')
