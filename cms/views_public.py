from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from .models import Page
from .page_templates import get_template


def _visible(queryset, user):
    # 비공개 콘텐츠는 관리자에게만 보임
    return queryset if user.is_staff else queryset.filter(is_published=True)


def page_detail(request, slug):
    page = get_object_or_404(_visible(Page.objects.all(), request.user), slug=slug)
    conf = get_template(page.template)
    entries = None
    if conf['has_entries']:
        entries = Paginator(_visible(page.entries.all(), request.user), 24).get_page(request.GET.get('p'))
    return render(request, conf['file'], {'page': page, 'entries': entries})


def entry_detail(request, slug, pk):
    page = get_object_or_404(_visible(Page.objects.all(), request.user), slug=slug)
    entry = get_object_or_404(_visible(page.entries.all(), request.user), pk=pk)
    return render(request, 'cms/pages/entry.html', {'page': page, 'entry': entry})
