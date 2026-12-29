"""DB 수정 기록. TRACKED 모델의 추가·수정·삭제를 자동으로 남기고 되돌릴 수 있게 함.

- 한 번의 요청에서 일어난 변경은 같은 batch 로 묶임 (예: 글 삭제 + 딸린 댓글 삭제)
- 비밀번호와 DM 내용은 기록하지 않음
"""
import uuid
from contextlib import contextmanager
from contextvars import ContextVar

from django.apps import apps
from django.core import serializers
from django.db import transaction
from django.db.models.signals import post_delete, post_save, pre_delete, pre_save

# 앱.모델 → 화면에 보이는 이름
TRACKED = {
    'blog.post': '블로그', 'blog.category': '블로그 카테고리', 'blog.comment': '댓글',
    'notice.importantnotice': '중요 공지', 'notice.normalnotice': '일반 공지', 'notice.archivednotice': '아카이브 공지',
    'worklog.log': '작업 로그', 'projects.project': '프로젝트', 'about_crewones.crewmember': '팀원',
    'about_crew.aboutcrew': '크루 소개 특징', 'cms.sitetext': '사이트 문구', 'cms.block': '메인·소개 블록',
    'cms.hometile': '메인 박스', 'cms.menuitem': '상단 메뉴', 'cms.page': '페이지', 'cms.entry': '페이지 글',
    'auth.user': '회원', 'auth.group': '권한 그룹', 'account.profile': '회원 프로필',
}
MEMBER_MODELS = {'auth.user', 'auth.group', 'account.profile'}  # 회원 잠금을 풀어야 볼 수 있음
SKIP_FIELDS = {'password', 'last_login', 'updated_at', 'view_count'}

_request = ContextVar('history_request', default=None)   # {'user_id', 'batch'}
_paused = ContextVar('history_paused', default=False)


class HistoryMiddleware:
    """누가 바꿨는지 기록하려고 요청마다 사용자와 묶음 번호를 기억"""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        token = _request.set({'request': request, 'batch': uuid.uuid4()})
        try:
            return self.get_response(request)
        finally:
            _request.reset(token)


@contextmanager
def paused():
    token = _paused.set(True)
    try:
        yield
    finally:
        _paused.reset(token)


@contextmanager
def batch():
    """요청 밖(명령어, 테스트)에서 여러 변경을 하나로 묶을 때"""
    old = _request.get() or {}
    token = _request.set({**old, 'batch': uuid.uuid4()})
    try:
        yield
    finally:
        _request.reset(token)


def _label(sender):
    # 마이그레이션이 만드는 임시 모델은 기록하지 않음
    return '' if sender.__module__ == '__fake__' else sender._meta.label_lower


def snapshot(obj):
    fields = serializers.serialize('python', [obj])[0]['fields']
    data = {k: v for k, v in fields.items() if k not in SKIP_FIELDS}
    # JSON으로 저장할 수 있게 날짜·파일 등을 문자로 바꿈
    return {k: v if isinstance(v, (str, int, float, bool, list, type(None))) else
            (v.isoformat() if hasattr(v, 'isoformat') else str(v)) for k, v in data.items()}


def object_name(obj):
    from .richtext import html_to_text
    for attr in ('title', 'name', 'nickname', 'username', 'label', 'content'):
        value = getattr(obj, attr, None)
        if value:
            return (html_to_text(value) if attr == 'content' else str(value))[:80]
    return f'#{obj.pk}'


def _write(action, obj, before, after):
    from .models import ChangeLog
    context = _request.get() or {}
    user = getattr(context.get('request'), 'user', None)
    user = user if user is not None and user.is_authenticated and user.pk else None
    ChangeLog.objects.create(
        batch=context.get('batch') or uuid.uuid4(), model=_label(type(obj)), object_id=obj.pk,
        name=object_name(obj), action=context.get('action') or action,
        user_id=user.pk if user else None, user_name=user.username if user else '', before=before, after=after)


def _before_save(sender, instance, **kwargs):
    if _label(sender) not in TRACKED or _paused.get():
        return
    old = sender._default_manager.filter(pk=instance.pk).first() if instance.pk else None
    instance._history_before = snapshot(old) if old else None


def _after_save(sender, instance, created, **kwargs):
    if _label(sender) not in TRACKED or _paused.get():
        return
    before = getattr(instance, '_history_before', None)
    after = snapshot(sender._default_manager.get(pk=instance.pk))  # DB에 실제로 저장된 값
    if before is None:
        _write('create', instance, None, after)
    elif before != after:
        _write('update', instance, before, after)


def _before_delete(sender, instance, **kwargs):
    if _label(sender) in TRACKED and not _paused.get():
        _write('delete', instance, snapshot(instance), None)


def connect():
    pre_save.connect(_before_save, dispatch_uid='history_pre_save')
    post_save.connect(_after_save, dispatch_uid='history_post_save')
    pre_delete.connect(_before_delete, dispatch_uid='history_pre_delete')


class RestoreError(Exception):
    pass


def changed_fields(log):
    """[(필드, 화면 이름, 전, 후)]"""
    model = apps.get_model(log.model)
    keys = list(dict.fromkeys([*(log.before or {}), *(log.after or {})]))
    rows = []
    for key in keys:
        old, new = (log.before or {}).get(key), (log.after or {}).get(key)
        if log.before is not None and log.after is not None and old == new:
            continue
        try:
            label = model._meta.get_field(key).verbose_name
        except Exception:
            label = key  # 지금은 없어진 필드
        rows.append((key, str(label), old, new))
    return rows


def display_rows(log):
    """비교 화면용: 번호 대신 이름, 태그 대신 글자를 보여 줌. [(필드, 화면 이름, 전, 후)]"""
    model = apps.get_model(log.model)

    def text(key, value, html):
        if value is None or value == '' or value == []:
            return ''
        try:
            field = model._meta.get_field(key)
        except Exception:
            return value
        if isinstance(value, bool):
            return '켜짐' if value else '꺼짐'
        if field.is_relation:
            ids = value if isinstance(value, list) else [value]
            found = field.related_model._default_manager.in_bulk(ids)
            return ', '.join(str(found.get(i, f'삭제된 항목 {i}')) for i in ids)
        if key == 'content' and html:
            from .richtext import html_to_text
            return html_to_text(value) or '사진·동영상'
        return dict(field.flatchoices).get(value, value)

    rows = []
    for key, label, old, new in changed_fields(log):
        if key == 'is_html':  # 본문과 항상 같이 되돌리는 내부 값
            continue
        shown = [text(key, v, (side or {}).get('is_html', log.model.startswith('notice.')))
                 for v, side in ((old, log.before), (new, log.after))]
        if shown[0] == shown[1]:  # 글자는 같고 서식만 바뀐 경우
            shown = [old, new]
        rows.append((key, label, *shown))
    return rows


def restore(log, fields=None):
    """기록의 '이전' 상태로 되돌림. 수정은 고른 필드만, 삭제는 항목 전체를 되살림"""
    if log.before is None:
        raise RestoreError('추가 기록은 되돌릴 이전 값이 없습니다. 필요 없으면 항목을 삭제해 주세요.')
    if fields and 'content' in fields:
        fields = {*fields, 'is_html'}
    model = apps.get_model(log.model)
    names = {f.name for f in model._meta.get_fields()}
    current = model._default_manager.filter(pk=log.object_id).first()
    values = {k: v for k, v in log.before.items() if k in names and (fields is None or k in fields)}
    if log.after is None and current is not None:
        raise RestoreError('이미 복구된 항목입니다.')
    if log.after is not None and current is None:
        raise RestoreError('항목이 삭제되어 있습니다. 삭제 기록에서 먼저 복구해 주세요.')
    if log.after is None and log.model == 'auth.user':
        raise RestoreError('탈퇴·삭제된 회원은 비밀번호가 남아 있지 않아 복구할 수 없습니다.')
    if not values:
        raise RestoreError('되돌릴 항목을 선택해 주세요.')
    # 연결된 항목(글, 회원 등)이 사라졌으면 비우고, 비울 수 없으면 이유를 알려 줌
    for f in model._meta.fields:
        if f.is_relation and values.get(f.name) and not f.related_model._default_manager.filter(pk=values[f.name]).exists():
            if not f.null:
                raise RestoreError(f"연결된 '{f.verbose_name}' 항목이 없어 되돌릴 수 없습니다. 그 항목부터 복구해 주세요.")
            values[f.name] = None
    for f in model._meta.many_to_many:
        if f.name in values:
            found = f.related_model._default_manager.filter(pk__in=values[f.name]).values_list('pk', flat=True)
            values[f.name] = list(found)
    if log.model == 'cms.menuitem' and values.get('page'):
        # 페이지를 복구할 때 자동으로 생긴 메뉴 칸 대신 원래 칸을 사용
        model._default_manager.filter(page_id=values['page']).exclude(pk=log.object_id).delete()
    context = _request.get()
    token = _request.set({**(context or {'batch': uuid.uuid4()}), 'action': 'restore'})
    try:
        with transaction.atomic():
            item = next(serializers.deserialize('python', [
                {'model': log.model, 'pk': log.object_id, 'fields': values}]))
            if current is None:
                item.object.save()
                target = item.object
            else:  # 고른 필드만 현재 항목에 덮어씀
                for f in model._meta.fields:
                    if f.name in values:
                        setattr(current, f.attname, getattr(item.object, f.attname))
                current.save()
                target = current
            for name, ids in item.m2m_data.items():
                getattr(target, name).set(ids)
    finally:
        _request.reset(token)
    return target


def restore_batch(logs):
    """한 번에 바뀐 기록을 모두 되돌림. 연결된 항목이 먼저 복구되도록 될 때까지 순서를 바꿔 시도"""
    waiting = [log for log in logs if log.before is not None]
    if not waiting:
        raise RestoreError('추가 기록은 되돌릴 이전 값이 없습니다.')
    with transaction.atomic():
        while waiting:
            failed, reason = [], None
            for log in waiting:
                try:
                    restore(log)
                except RestoreError as error:
                    failed.append(log)
                    reason = error
            if len(failed) == len(waiting):
                raise reason
            waiting = failed


def forget_user(user_id):
    """탈퇴한 회원의 회원 정보·프로필·댓글 기록을 지움"""
    from .models import ChangeLog
    ChangeLog.objects.filter(model='auth.user', object_id=user_id).delete()
    for label, field in (('account.profile', 'user'), ('blog.comment', 'author')):
        for log in ChangeLog.objects.filter(model=label):
            if user_id in ((log.before or {}).get(field), (log.after or {}).get(field)):
                log.delete()
