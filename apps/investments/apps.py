from django.apps import AppConfig


class InvestmentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.investments'

    def ready(self):
        """Import signals when Django starts"""
        import apps.investments.signals  # noqa
