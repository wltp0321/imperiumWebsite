from django.apps import AppConfig


class DmConfig(AppConfig):
    """회원끼리 주고받는 메시지"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dm'
    verbose_name = '메시지'
