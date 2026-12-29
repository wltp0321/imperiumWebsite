from django import template
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from account.models import display_name

register = template.Library()


def _edit_attrs(context, key, obj, field):
    """관리자에게만 '바로 수정'용 속성을 붙임"""
    user = getattr(context.get('request'), 'user', None)
    if not (user and user.is_staff):
        return ''
    return format_html(' data-edit="{}" data-field="{}"',
                       reverse('studio:field', args=[key, obj.pk]), field)


@register.simple_tag(takes_context=True)
def editable(context, key, obj, field):
    """예: <h3{% editable "feature" about "title" %}>{{ about.title }}</h3>"""
    return _edit_attrs(context, key, obj, field)


@register.simple_tag(takes_context=True)
def site_text(context, key, default=''):
    """예: {% site_text "home_title" "IMPERIUM Crew" %}"""
    item = context['site_texts'].get(key)
    if item is None:
        return default
    return format_html('<span class="pre"{}>{}</span>', _edit_attrs(context, 'text', item, 'value'), item.value)


@register.filter
def rich(obj):
    """본문 출력. 편집기 글은 저장할 때 clean_html 로 검사된 HTML, 예전 글은 마크다운 변환 결과"""
    return mark_safe(obj.html)


@register.filter
def excerpt(obj, length=120):
    return obj.excerpt(int(length))


@register.filter
def nick(user):
    """별명(없으면 아이디)"""
    return display_name(user)
