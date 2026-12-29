from django.apps import AppConfig


class CmsConfig(AppConfig):
    """사이트 문구·메인 박스·메뉴·새 페이지·수정 기록과 관리 화면(/manage/)을 담당하는 앱"""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'cms'
    verbose_name = '콘텐츠 관리'

    def ready(self):
        from . import history
        history.connect()
