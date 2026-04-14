from django.conf import settings


def brand_name(request):
    return {'BRAND_NAME': settings.BRAND_NAME}
