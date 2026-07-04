from django.conf import settings
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from svix.webhooks import Webhook, WebhookVerificationError

from .models import User

REQUIRED_SVIX_HEADERS = ('svix-id', 'svix-timestamp', 'svix-signature')


def _primary_value(items, primary_id, value_field):
    for item in items or []:
        if item.get('id') == primary_id:
            return item.get(value_field)
    return None


def _sync_user_from_clerk(data):
    clerk_id = data['id']
    email = _primary_value(data.get('email_addresses'), data.get('primary_email_address_id'), 'email_address')
    phone_number = _primary_value(data.get('phone_numbers'), data.get('primary_phone_number_id'), 'phone_number')

    user, created = User.objects.update_or_create(
        clerk_id=clerk_id,
        defaults={
            'email': email,
            'phone_number': phone_number,
            'first_name': data.get('first_name'),
            'last_name': data.get('last_name'),
            'profile_photo_url': data.get('image_url'),
            'is_active': True,
        },
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=['password'])


@csrf_exempt
@require_POST
def clerk_webhook(request):
    headers = {name: request.headers[name] for name in REQUIRED_SVIX_HEADERS if name in request.headers}
    if len(headers) != len(REQUIRED_SVIX_HEADERS):
        return HttpResponseBadRequest('Missing svix headers')

    if not settings.CLERK_WEBHOOK_SIGNING_SECRET:
        return HttpResponse(status=500)

    wh = Webhook(settings.CLERK_WEBHOOK_SIGNING_SECRET)
    try:
        event = wh.verify(request.body, headers)
    except WebhookVerificationError:
        return HttpResponseBadRequest('Invalid signature')

    event_type = event.get('type')
    data = event.get('data', {})

    if event_type in ('user.created', 'user.updated'):
        _sync_user_from_clerk(data)
    elif event_type == 'user.deleted':
        User.objects.filter(clerk_id=data.get('id')).update(is_active=False)

    return HttpResponse(status=200)
