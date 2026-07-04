import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import User

_jwks_client = None


def _get_jwks_client():
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(settings.CLERK_JWKS_URL, lifespan=3600)
    return _jwks_client


class ClerkJWTAuthentication(BaseAuthentication):
    """Verifies a Clerk session JWT locally against Clerk's JWKS and maps
    the token's `sub` claim to an existing local User (synced via webhook).
    """

    def authenticate(self, request):
        header = request.META.get('HTTP_AUTHORIZATION', '')
        if not header.startswith('Bearer '):
            return None
        token = header[len('Bearer '):].strip()
        if not token:
            return None

        try:
            signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        except jwt.PyJWKClientError:
            raise AuthenticationFailed('Unable to verify token')

        try:
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=['RS256'],
                issuer=settings.CLERK_ISSUER,
                leeway=settings.CLERK_JWT_LEEWAY_SECONDS,
                options={'require': ['exp', 'iat', 'sub']},
            )
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token has expired')
        except jwt.PyJWTError:
            raise AuthenticationFailed('Invalid token')

        if settings.CLERK_AUTHORIZED_PARTIES and payload.get('azp') not in settings.CLERK_AUTHORIZED_PARTIES:
            raise AuthenticationFailed('Invalid token')

        try:
            user = User.objects.get(clerk_id=payload['sub'])
        except User.DoesNotExist:
            raise AuthenticationFailed('No local account found for this Clerk user')

        if not user.is_active:
            raise AuthenticationFailed('Account is inactive')

        return (user, payload)

    def authenticate_header(self, request):
        return 'Bearer'
