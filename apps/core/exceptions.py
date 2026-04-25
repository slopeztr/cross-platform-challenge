from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        return response

    from django.core.exceptions import ValidationError
    if isinstance(exc, ValidationError):
        return Response(
            {'error': exc.message if hasattr(exc, 'message') else str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return None
