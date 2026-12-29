"""관리 화면의 도구: 상단 메뉴 구성, 홈페이지 지도, 수정 기록"""
import json
from datetime import timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import history
from .menu import BUILTIN, site_tree
from .models import ChangeLog, MenuItem
from .permissions import staff_needed
from .security import is_unlocked
from .views_studio import _render

KEEP_DAYS = 365  # 수정 기록 보관 기간


# --- 상단 메뉴 ---
@staff_needed
def menu(request):
    items = list(MenuItem.objects.select_related('page'))
    top = [i for i in items if i.parent_id is None]
    for item in top:
        item.kids = [c for c in items if c.parent_id == item.pk]
    return _render(request, 'menu.html', {
        'tool': 'menu', 'items': top, 'folders': [i for i in top if i.kind == 'folder']})


@staff_needed
@require_POST
def menu_save(request):
    """드래그한 결과 저장: [{'id': 1, 'children': [2, 3]}, ...]"""
    try:
        tree = json.loads(request.POST.get('tree', ''))
        rows = [(int(node['id']), None, i) for i, node in enumerate(tree)]
        rows += [(int(c), int(node['id']), i) for node in tree for i, c in enumerate(node.get('children', []))]
    except (ValueError, TypeError, KeyError, AttributeError):
        return JsonResponse({'error': '메뉴를 저장하지 못했습니다. 새로고침해 주세요.'}, status=400)
    items = MenuItem.objects.in_bulk([r[0] for r in rows])
    with transaction.atomic():
        for pk, parent, order in rows:
            item = items.get(pk)
            if not item:
                continue
            # 폴더 안에는 폴더가 아닌 칸만 들어갈 수 있음
            if parent and (item.kind == 'folder' or parent not in items or items[parent].kind != 'folder'):
                parent = None
            if (item.parent_id, item.order) != (parent, order):
                item.parent_id, item.order = parent, order
                item.save()
    return JsonResponse({'ok': True})


@staff_needed
@require_POST
def menu_add(request):
    kind = request.POST.get('kind')
    item = MenuItem(kind=kind if kind in ('folder', 'url') else 'url', label=request.POST.get('label', '').strip(),
                    url=request.POST.get('url', '').strip() if kind == 'url' else '')
    try:
        item.full_clean()
        if not item.label:
            raise ValidationError('메뉴 이름을 입력해 주세요.')
        if item.kind == 'url' and not item.url:
            raise ValidationError('연결할 곳을 입력하거나 골라 주세요.')
    except ValidationError as error:
        return JsonResponse({'error': ' '.join(error.messages)}, status=400)
    item.save()
    return JsonResponse({'ok': True})


@staff_needed
@require_POST
def menu_item(request, pk):
    """메뉴 한 칸의 이름·표시 여부 수정, 삭제"""
    item = get_object_or_404(MenuItem, pk=pk)
    action = request.POST.get('action')
    if action == 'delete':
        if item.kind == 'builtin':  # 기본 화면은 다시 만들 수 없으므로 숨기기만 가능
            return JsonResponse({'error': '기본 화면은 삭제 대신 숨길 수 있습니다.'}, status=400)
        if item.kind == 'page':
            item.page.show_in_nav = False
            item.page.save()  # 메뉴 칸은 Page.save 가 지움
        else:
            item.delete()
    elif action == 'label':
        item.label = request.POST.get('value', '').strip()[:50]
        if not item.label and item.kind in ('folder', 'url'):
            return JsonResponse({'error': '메뉴 이름을 입력해 주세요.'}, status=400)
        item.save()
    elif action == 'visible':
        item.is_visible = request.POST.get('value') == 'on'
        item.save()
    else:
        return JsonResponse({'error': '할 수 없는 작업입니다.'}, status=400)
    return JsonResponse({'ok': True, 'label': item.text if item.pk else ''})


@staff_needed
def sitemap(request):
    return JsonResponse({'tree': site_tree()})


# --- 수정 기록 ---
def _logs(request):
    """회원 관련 기록은 회원 관리 잠금을 푼 사람에게만 보임"""
    logs = ChangeLog.objects.select_related('user__profile')
    return logs if is_unlocked(request) else logs.exclude(model__in=history.MEMBER_MODELS)


@staff_needed
def history_list(request):
    ChangeLog.objects.filter(created_at__lt=timezone.now() - timedelta(days=KEEP_DAYS)).delete()
    logs = _logs(request)
    model, action, query = (request.GET.get(k, '').strip() for k in ('model', 'action', 'q'))
    if model in history.TRACKED:
        logs = logs.filter(model=model)
    if action in dict(ChangeLog.ACTIONS):
        logs = logs.filter(action=action)
    if query:
        logs = logs.filter(name__icontains=query)
    if request.GET.get('id', '').isdigit():  # 한 항목의 기록만 보기
        logs = logs.filter(object_id=request.GET['id'])
    page = Paginator(logs, 50).get_page(request.GET.get('p'))
    for log in page:
        log.changes = [label for key, label, _, _ in history.changed_fields(log) if key != 'is_html'] if log.action in ('update', 'restore') else []
    hidden = set() if is_unlocked(request) else history.MEMBER_MODELS
    return _render(request, 'history.html', {
        'tool': 'history', 'objects': page, 'query': query, 'model': model, 'action': action,
        'models': [(k, v) for k, v in history.TRACKED.items() if k not in hidden], 'actions': ChangeLog.ACTIONS,
        'object_id': request.GET.get('id', '')})


@staff_needed
def history_detail(request, pk):
    log = get_object_or_404(_logs(request), pk=pk)
    if request.method == 'POST':
        try:
            obj = history.restore(log, None if log.after is None else set(request.POST.getlist('fields')))
        except history.RestoreError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, '되돌렸습니다. 이 작업도 기록에 남아 다시 바꿀 수 있습니다.')
            if hasattr(obj, 'get_absolute_url') and log.model not in history.MEMBER_MODELS:
                return redirect(obj.get_absolute_url())
        return redirect('studio:history_detail', pk=pk)
    others = _logs(request).filter(batch=log.batch).exclude(pk=log.pk)
    return _render(request, 'history_detail.html', {
        'tool': 'history', 'log': log, 'rows': history.display_rows(log), 'others': others[:50],
        'other_total': others.count()})


@staff_needed
@require_POST
def history_restore_batch(request, batch):
    logs = list(_logs(request).filter(batch=batch))
    if not logs:
        raise Http404
    try:
        history.restore_batch(logs)
    except history.RestoreError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, '함께 바뀐 항목을 모두 되돌렸습니다.')
    return redirect('studio:history')
