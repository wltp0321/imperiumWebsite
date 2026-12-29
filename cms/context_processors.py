from django.utils.functional import SimpleLazyObject

from .menu import build_menu
from .models import SiteText

ASSET_VERSION = '4.1.0'  # CSS/JS를 고치면 올려서 브라우저 캐시를 갱신


def _unread(request):
    from dm.models import Message
    return Message.objects.filter(recipient=request.user, read_at=None, hidden_by_recipient=False).count()


def site(request):
    """모든 템플릿에서 쓰는 값. 실제로 사용할 때만, 요청마다 새로 DB를 읽습니다(캐시 없음 → 즉시 반영)."""
    user = getattr(request, 'user', None)
    return {
        'ASSET_VERSION': ASSET_VERSION,
        'site_texts': SimpleLazyObject(lambda: {t.key: t for t in SiteText.objects.all()}),
        'site_menu': SimpleLazyObject(build_menu),
        'unread_messages': _unread(request) if user is not None and user.is_authenticated else 0,
    }
