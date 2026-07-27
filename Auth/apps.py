from django.apps import AppConfig


class AuthConfig(AppConfig):
    name = 'Auth'

    def ready(self):
        import drf_spectacular.contrib.rest_framework_simplejwt  # noqa: F401 — registers the auth extension
