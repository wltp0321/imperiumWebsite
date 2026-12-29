from django.apps import AppConfig


class WorklogConfig(AppConfig):
    """작업 로그·비하인드 기록"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'worklog'
    verbose_name = '작업 로그'
