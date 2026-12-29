from django.contrib.auth.decorators import user_passes_test
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .models import ArchivedNotice, ImportantNotice, NormalNotice

staff_required = user_passes_test(lambda u: u.is_staff)

# 주소에 쓰는 이름 → (화면 이름, 모델)
NOTICE_MODELS = {
    'important': ('중요 공지', ImportantNotice),
    'normal': ('일반 공지', NormalNotice),
    'archived': ('아카이브 공지', ArchivedNotice),
}


def _model(notice_type):
    if notice_type not in NOTICE_MODELS:
        raise Http404
    return NOTICE_MODELS[notice_type][1]


def _visible(model, user):
    return model.objects.all() if user.is_staff else model.objects.filter(is_published=True)


# 공지 목록
def notice_list(request):
    return render(request, 'notice/index.html', {
        'ImportantNotices': _visible(ImportantNotice, request.user),
        'NormalNotices': _visible(NormalNotice, request.user),
        'ArchivedNotices': _visible(ArchivedNotice, request.user),
    })


# 개별 공지 상세 (모든 종류)
def notice_detail(request, notice_id, notice_type='archived'):
    notices = _visible(_model(notice_type), request.user)
    notice = get_object_or_404(notices, id=notice_id)
    return render(request, 'notice/detail.html', {
        'notice': notice, 'notice_type': notice_type, 'type_label': NOTICE_MODELS[notice_type][0],
        'others': notices.exclude(pk=notice.pk)[:5]})


# 공지 작성·수정
@staff_required
def notice_form_view(request, notice_type=None, notice_id=None):
    from .forms import notice_form
    notice = get_object_or_404(_model(notice_type), id=notice_id) if notice_id else None
    new_type = request.POST.get('notice_type')
    model = type(notice) if notice else _model(new_type) if new_type else NormalNotice
    form = notice_form(model)(request.POST or None, instance=notice,
                              initial={'notice_type': notice_type or request.GET.get('type', 'normal')})
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        target = _model(form.cleaned_data['notice_type'])
        if type(saved) is not target:  # 종류가 바뀌면 해당 테이블로 옮김
            saved = saved.move_to(target)
        return redirect(saved)
    return render(request, 'cms/writer.html', {
        'form': form, 'heading': '공지사항', 'editing': bool(notice),
        'back': notice.get_absolute_url() if notice else '/notices/'})


# 공지 삭제
@staff_required
def notice_delete(request, notice_type, notice_id):
    notice = get_object_or_404(_model(notice_type), id=notice_id)
    if request.method == 'POST':
        notice.delete()
        return redirect('notice:list')
    return render(request, 'notice/delete_confirm.html', {'notice': notice, 'notice_type': notice_type})
