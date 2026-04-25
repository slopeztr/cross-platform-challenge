from django.core.exceptions import ValidationError

from apps.platforms.models import Platform


def create(name: str, config: dict) -> Platform:
    if Platform.objects.filter(name=name).exists():
        raise ValidationError(f"Ya existe una plataforma con el nombre '{name}'.")

    return Platform.objects.create(name=name, config=config)


def list_all() -> list:
    return list(Platform.objects.all().order_by('name'))


def get(platform_id: int) -> Platform:
    try:
        return Platform.objects.get(id=platform_id)
    except Platform.DoesNotExist:
        raise ValidationError('Plataforma no encontrada.')


def update(platform_id: int, name: str = None, config: dict = None) -> Platform:
    platform = get(platform_id)

    if name and name != platform.name:
        if Platform.objects.filter(name=name).exists():
            raise ValidationError(f"Ya existe una plataforma con el nombre '{name}'.")
        platform.name = name

    if config is not None:
        platform.config = {**platform.config, **config}

    platform.save()
    return platform


def deactivate(platform_id: int) -> Platform:
    platform = get(platform_id)
    platform.is_active = False
    platform.save()
    return platform
