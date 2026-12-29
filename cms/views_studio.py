"""관리 화면(/manage/). 모델별 설정은 registry.py 에 있습니다."""
import uuid

from django.contrib import messages
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.admin.utils import NestedObjects
from django.core.files.storage import default_storage
from django.core.paginator import Paginator
from django.db import router, transaction
from django.db.models import Count, Max, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from PIL import Image

from account.models import display_name
from notice.views import NOTICE_MODELS

from .forms import build_form
from .permissions import is_ajax, staff_needed
from .registry import GROUPS, SECTIONS

PER_PAGE = 30
MAX_UPLOAD = 10 * 1024 * 1024
IMAGE_TYPES = {'PNG': 'png', 'JPEG': 'jpg', 'GIF': 'gif', 'WEBP': 'webp'}


def _section(key):
    try:
        return SECTIONS[key]
    except KeyError:
        raise Http404


def _next_url(request, fallback):
    """?next= 로 돌아갈 주소. 외부 사이트 주소는 무시"""
    url = request.POST.get('next') or request.GET.get('next') or ''
    if url_has_allowed_host_and_scheme(url, {request.get_host()}, request.is_secure()):
        return url
    return fallback


def _name(obj):
    """안내 문구용 이름. 빈 값이 있으면 __str__ 이 실패하는 기존 모델이 있어 직접 고름"""
    for attr in ('title', 'name', 'label', 'content'):
        value = getattr(obj, attr, None)
        if value:
            return str(value)[:40]
    return f'#{obj.pk}'


def _render(request, template, context):
    return render(request, f'cms/studio/{template}', {'groups': GROUPS, **context})


@staff_needed
def dashboard(request):
    overview = [
        (name, [(s, s.model._default_manager.count()) for s in sections]) for name, sections in GROUPS
    ]
    return _render(request, 'dashboard.html', {'overview': overview})


def _comments_by_post(request):
    """댓글 관리 첫 화면: 글마다 댓글 수를 보여 주고, 고르면 그 글의 댓글만 표시"""
    from blog.models import Post
    query = request.GET.get('q', '').strip()
    posts = Post.objects.annotate(n=Count('comments'), last=Max('comments__created_at')).filter(n__gt=0)
    if query:
        posts = posts.filter(title__icontains=query)
    return _render(request, 'comment_posts.html', {
        'section': SECTIONS['comment'], 'query': query,
        'objects': Paginator(posts.order_by('-last'), PER_PAGE).get_page(request.GET.get('p'))})


@staff_needed
def section_list(request, key):
    section = _section(key)
    if key == 'comment' and not request.GET.get('post'):
        return _comments_by_post(request)
    qs = section.queryset()

    query = request.GET.get('q', '').strip()
    if query and section.search:
        cond = Q()
        for name in section.search:
            cond |= Q(**{f'{name}__icontains': query})
        qs = qs.filter(cond)

    # 특정 글의 댓글, 특정 페이지의 글처럼 묶어서 보기
    parent_id, parent_obj = '', None
    if section.parent:
        param, name = section.parent
        parent_id = request.GET.get(param, '')
        if parent_id.isdigit():
            qs = qs.filter(**{name: parent_id})
            relation = section.model._meta.get_field(name.removesuffix('_id')).related_model
            parent_obj = relation._default_manager.filter(pk=parent_id).first()
    # 순서를 바꾸는 중에 일부만 보이면 헷갈리므로 전체가 한 화면에 있을 때만 드래그 허용
    can_sort = section.sortable and not query and (not section.group_field or section.model is not SECTIONS['entry'].model or parent_obj)
    objects = Paginator(qs, 200 if can_sort else PER_PAGE).get_page(request.GET.get('p'))
    form_class = build_form(section, section.inline)
    rows = []
    for obj in objects:
        # auto_id=False: 행마다 같은 id가 반복되지 않게 함
        form = form_class(instance=obj, auto_id=False)
        for bound in form:
            attrs = bound.field.widget.attrs
            attrs['aria-label'] = f'{_name(obj)} {bound.label}'
            if bound.widget_type == 'textarea':
                attrs['rows'] = 1
        cells = []
        for title, attr in section.columns:
            value = getattr(obj, attr)
            value = value() if callable(value) else value
            cells.append((title, display_name(value) if isinstance(value, AbstractBaseUser) else value))
        rows.append({'obj': obj, 'name': _name(obj), 'form': form, 'cells': cells,
                     'edit_url': section.get_edit_url(obj),
                     'view_url': obj.get_absolute_url() if hasattr(obj, 'get_absolute_url') else ''})
    return _render(request, 'list.html', {
        'section': section, 'rows': rows, 'objects': objects, 'query': query,
        'parent_param': section.parent[0] if section.parent else '', 'parent_id': parent_id, 'parent_obj': parent_obj,
        'can_sort': can_sort, 'bulk_fields': _bulk_fields(section),
        'notice_kinds': NOTICE_MODELS if key.startswith('notice-') else None, 'heads': [form_class.base_fields[f].label for f in section.inline],
    })


@staff_needed
def section_form(request, key, pk=None):
    """추가(pk 없음)·편집 공용 폼"""
    section = _section(key)
    if pk is None and not section.can_create:
        raise Http404
    obj = get_object_or_404(section.model, pk=pk) if pk else None
    form_class = build_form(section, section.fields)

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            saved = form.save()
            messages.success(request, '저장했습니다. 사이트에 바로 반영됩니다.')
            fallback = saved.get_absolute_url() if hasattr(saved, 'get_absolute_url') else None
            return redirect(_next_url(request, fallback) or redirect('studio:list', key=key).url)
    else:
        initial = {}
        if section.parent and request.GET.get(section.parent[0], '').isdigit():
            initial[section.parent[0]] = request.GET[section.parent[0]]
        form = form_class(instance=obj, initial=initial)
    return _render(request, 'form.html', {
        'section': section, 'form': form, 'obj': obj, 'next': _next_url(request, '')})


@staff_needed
@require_POST
def field_update(request, key, pk):
    """칸 하나만 저장 (표에서 수정, 사이트 위에서 바로 수정)"""
    section = _section(key)
    name = request.POST.get('field', '')
    if name not in section.inline:
        return JsonResponse({'error': '수정할 수 없는 항목입니다.'}, status=400)
    obj = get_object_or_404(section.model, pk=pk)
    form = build_form(section, [name])({name: request.POST.get('value', '')}, instance=obj)
    if not form.is_valid():
        return JsonResponse({'error': ' '.join(form.errors[name])}, status=400)
    form.save()
    return JsonResponse({'ok': True})


def _bulk_fields(section):
    """한꺼번에 바꿀 수 있는 필드와 선택지: [{'name','label','choices'}]"""
    fields = []
    for name in section.bulk:
        form_field = build_form(section, [name]).base_fields[name]
        if section.model._meta.get_field(name).get_internal_type() == 'BooleanField':
            on, off = ('표시', '숨김') if name == 'show_in_nav' else ('공개', '비공개')
            choices = [('on', on), ('', off)]
            label = '메뉴' if name == 'show_in_nav' else '공개 상태'
        else:
            choices, label = [(str(v), t) for v, t in form_field.choices], form_field.label
        fields.append({'name': name, 'label': label, 'choices': choices})
    return fields


@staff_needed
@require_POST
def bulk(request, key):
    """체크한 항목을 한꺼번에 삭제·수정·이동"""
    section = _section(key)
    ids = [i for i in request.POST.getlist('ids') if i.isdigit()][:500]
    items = list(section.model._default_manager.filter(pk__in=ids))
    action, name, value = (request.POST.get(k, '') for k in ('action', 'field', 'value'))
    if not items:
        return JsonResponse({'error': '항목을 먼저 선택해 주세요.'}, status=400)
    with transaction.atomic():
        if action == 'delete' and section.can_delete:
            for item in items:
                # 원댓글과 답글을 같이 고른 경우 이미 지워졌을 수 있음
                if section.model._default_manager.filter(pk=item.pk).exists():
                    item.delete()
            done = f'{len(items)}개를 삭제했습니다.'
        elif action == 'set' and name in section.bulk:
            form_class = build_form(section, [name])
            for item in items:
                form = form_class({name: value}, instance=item)
                if not form.is_valid():
                    transaction.set_rollback(True)
                    return JsonResponse({'error': ' '.join(form.errors[name])}, status=400)
                form.save()
            done = f'{len(items)}개를 바꿨습니다.'
        elif action == 'move' and key.startswith('notice-') and value in NOTICE_MODELS:
            target = NOTICE_MODELS[value][1]
            for item in items:
                if type(item) is not target:
                    item.move_to(target)
            done = f'{len(items)}개를 {NOTICE_MODELS[value][0]}(으)로 옮겼습니다.'
        else:
            return JsonResponse({'error': '할 수 없는 작업입니다.'}, status=400)
    messages.success(request, done)
    return JsonResponse({'ok': True})


@staff_needed
@require_POST
def reorder(request, key):
    """드래그로 바꾼 순서를 저장. 받은 번호 순서대로 0부터 다시 매김"""
    section = _section(key)
    ids = [int(i) for i in request.POST.getlist('ids') if i.isdigit()]
    if not section.sortable or not ids:
        return JsonResponse({'error': '순서를 바꿀 수 없습니다.'}, status=400)
    with transaction.atomic():
        items = section.model._default_manager.in_bulk(ids)
        for order, pk in enumerate(ids):
            item = items.get(pk)
            if item and item.order != order:
                item.order = order
                item.save()
    return JsonResponse({'ok': True})


def _siblings(section, obj):
    """같은 목록에 있는 항목들 (예: 메인의 크루 특징끼리)"""
    qs = section.queryset()
    if section.group_field:
        qs = qs.filter(**{section.group_field: getattr(obj, section.group_field)})
    return qs


@staff_needed
def quick_form(request, key, pk=None):
    """사이트 화면 위에 뜨는 추가·수정 창. 폼 HTML을 JSON으로 주고받음"""
    section = _section(key)
    if not section.quick:
        raise Http404
    obj = get_object_or_404(section.model, pk=pk) if pk else section.model()
    if not pk and section.group_field:
        group = request.GET.get('group', '')
        if group not in dict(section.model._meta.get_field(section.group_field).choices):
            return JsonResponse({'error': '추가할 위치를 찾을 수 없습니다.'}, status=400)
        setattr(obj, section.group_field, group)

    form = build_form(section, section.quick)(request.POST or None, request.FILES or None, instance=obj, auto_id='quick_%s')
    form.fields['title'].required = True
    if request.method == 'POST' and form.is_valid():
        if not pk:  # 새 항목은 맨 뒤에 붙임
            last = _siblings(section, obj).aggregate(n=Max('order'))['n']
            form.instance.order = 0 if last is None else last + 1
        form.save()
        return JsonResponse({'ok': True})
    return JsonResponse({'html': render_to_string('cms/quick_form.html', {
        'form': form, 'adding': not pk, 'section': section, 'obj': obj, 'title': '새로 추가' if not pk else '수정',
    }, request)})


@staff_needed
def section_delete(request, key, pk):
    section = _section(key)
    if not section.can_delete:
        raise Http404
    obj = get_object_or_404(section.model, pk=pk)
    if request.method == 'POST':
        obj.delete()
        if is_ajax(request):
            return JsonResponse({'ok': True})
        messages.success(request, '삭제했습니다.')
        return redirect('studio:list', key=key)

    # 함께 지워지는 데이터를 미리 알려 줌 (예: 페이지 → 글, 블로그 글 → 댓글)
    collector = NestedObjects(using=router.db_for_write(section.model))
    collector.collect([obj])
    labels = {s.model: s.label for s in SECTIONS.values()}
    related = [
        (labels.get(model, model._meta.verbose_name), len(items)) for model, items in collector.model_objs.items()
        if model is not section.model and not model._meta.auto_created
    ]
    replies = len(collector.model_objs.get(section.model, [])) - 1
    if replies > 0:
        related.append(('답글', replies))
    return _render(request, 'delete.html', {
        'section': section, 'obj': obj, 'name': _name(obj), 'related': related})


@staff_needed
@require_POST
def upload(request):
    """편집기 이미지 업로드. 확장자가 아니라 실제 파일 내용으로 검사"""
    file = request.FILES.get('image')
    if not file:
        return JsonResponse({'error': '이미지 파일을 선택해 주세요.'}, status=400)
    if file.size > MAX_UPLOAD:
        return JsonResponse({'error': '이미지는 10MB까지 올릴 수 있습니다.'}, status=400)
    try:
        with Image.open(file) as image:
            image.verify()
            ext = IMAGE_TYPES[image.format]
    except Exception:
        return JsonResponse({'error': 'PNG, JPG, GIF, WEBP 이미지만 올릴 수 있습니다.'}, status=400)
    file.seek(0)
    path = default_storage.save(f'uploads/{timezone.localdate():%Y/%m}/{uuid.uuid4().hex}.{ext}', file)
    return JsonResponse({'url': default_storage.url(path)})
