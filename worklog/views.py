from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from cms.permissions import staff_needed

from .forms import LogForm
from .models import Log


def _visible(user):
    logs = Log.objects.select_related('project', 'author')
    return logs if user.is_staff else logs.filter(is_published=True)


def log_list(request):
    logs = _visible(request.user)
    kind = request.GET.get('kind', '')
    if kind in dict(Log.KINDS):
        logs = logs.filter(kind=kind)
    project = request.GET.get('project', '')
    if project.isdigit():
        logs = logs.filter(project_id=project)
    return render(request, 'worklog/list.html', {
        'logs': Paginator(logs, 20).get_page(request.GET.get('p')), 'kinds': Log.KINDS, 'kind': kind, 'project_id': project})


def log_detail(request, pk):
    log = get_object_or_404(_visible(request.user), pk=pk)
    ids = list(_visible(request.user).values_list('pk', flat=True))
    i = ids.index(log.pk)
    near = Log.objects.in_bulk(ids[max(0, i - 1):i + 2])
    return render(request, 'worklog/detail.html', {
        'log': log, 'newer': near.get(ids[i - 1]) if i else None, 'older': near.get(ids[i + 1]) if i + 1 < len(ids) else None})


@staff_needed
def log_form(request, pk=None):
    log = get_object_or_404(Log, pk=pk) if pk else None
    form = LogForm(request.POST or None, instance=log)
    if request.method == 'POST' and form.is_valid():
        saved = form.save(commit=False)
        saved.author = saved.author or request.user
        saved.save()
        return redirect(saved)
    return render(request, 'cms/writer.html', {
        'form': form, 'heading': '작업 로그', 'editing': bool(pk),
        'back': log.get_absolute_url() if log else '/logs/'})


@staff_needed
def log_delete(request, pk):
    log = get_object_or_404(Log, pk=pk)
    if request.method == 'POST':
        log.delete()
        return redirect('worklog:list')
    return render(request, 'worklog/delete.html', {'log': log})
