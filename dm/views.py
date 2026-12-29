"""메시지 화면. 내용은 보낸 사람과 받은 사람만 볼 수 있고, 관리 화면이나 수정 기록에는 나오지 않음"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import Count, Max, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from account.models import display_name
from cms.permissions import login_needed

from .models import Block, Message

User = get_user_model()
PAGE = 50          # 한 번에 불러오는 메시지 수
PER_MINUTE = 20    # 1분에 보낼 수 있는 메시지 수 (도배 방지)
MAX_LENGTH = 1000


def _other(request, pk):
    return get_object_or_404(User.objects.select_related('profile').exclude(pk=request.user.pk), pk=pk, is_active=True)


def _threads(me):
    """대화 상대별 마지막 메시지와 안 읽은 수"""
    last = {}
    for sender, recipient, pk in (Message.objects.mine(me).order_by().values_list('sender', 'recipient').annotate(n=Max('id'))):
        other = recipient if sender == me.pk else sender
        last[other] = max(pk, last.get(other, 0))
    unread = dict(Message.objects.filter(recipient=me, read_at=None, hidden_by_recipient=False)
                  .order_by().values_list('sender').annotate(n=Count('id')))
    messages = Message.objects.in_bulk(last.values())
    users = User.objects.select_related('profile').in_bulk(last)
    rows = [{'user': users[u], 'message': messages[m], 'unread': unread.get(u, 0)} for u, m in last.items()]
    return sorted(rows, key=lambda r: r['message'].pk, reverse=True)


def _bubbles(request, messages):
    return render_to_string('dm/_bubbles.html', {'messages_': messages, 'user': request.user}, request)


def _mark_read(me, other):
    Message.objects.filter(sender=other, recipient=me, read_at=None).update(read_at=timezone.now())


@login_needed
def inbox(request):
    return render(request, 'dm/inbox.html', {'threads': _threads(request.user)})


@login_needed
def people(request):
    """대화 상대 찾기 (별명·아이디). 이메일은 검색하거나 보여 주지 않음"""
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'people': []})
    users = (User.objects.filter(is_active=True).exclude(pk=request.user.pk)
             .filter(Q(profile__nickname__icontains=query) | Q(username__icontains=query))
             .select_related('profile').order_by('username')[:20])
    return JsonResponse({'people': [
        {'id': u.pk, 'name': display_name(u), 'username': u.username,
         'status': getattr(getattr(u, 'profile', None), 'status', '')} for u in users]})


@login_needed
def unread(request):
    return JsonResponse({'unread': Message.objects.filter(
        recipient=request.user, read_at=None, hidden_by_recipient=False).count()})


@login_needed
def thread(request, pk):
    other = _other(request, pk)
    messages = Message.objects.between(request.user, other)
    before = request.GET.get('before', '')
    if before.isdigit():  # 이전 메시지 더 보기
        older = list(messages.filter(pk__lt=before).order_by('-id')[:PAGE])[::-1]
        return JsonResponse({'html': _bubbles(request, older), 'more': len(older) == PAGE,
                             'first': older[0].pk if older else 0})
    recent = list(messages.order_by('-id')[:PAGE])[::-1]
    _mark_read(request.user, other)
    return render(request, 'dm/thread.html', {
        'other': other, 'messages_': recent, 'more': len(recent) == PAGE, 'threads': _threads(request.user),
        'blocked': Block.objects.filter(owner=request.user, target=other).exists(), 'max_length': MAX_LENGTH})


@login_needed
def poll(request, pk):
    """새 메시지와 읽음 상태 확인 (대화창이 몇 초마다 호출)"""
    other = _other(request, pk)
    after = request.GET.get('after', '0')
    fresh = list(Message.objects.between(request.user, other).filter(pk__gt=after if after.isdigit() else 0)[:PAGE])
    if any(m.recipient_id == request.user.pk for m in fresh):
        _mark_read(request.user, other)
    read = (Message.objects.filter(sender=request.user, recipient=other).exclude(read_at=None).aggregate(n=Max('id'))['n'])
    return JsonResponse({'html': _bubbles(request, fresh), 'last': fresh[-1].pk if fresh else 0, 'read': read or 0})


@login_needed
@require_POST
def send(request, pk):
    other = _other(request, pk)
    body = request.POST.get('body', '').strip()
    if not body:
        return JsonResponse({'error': '메시지를 입력해 주세요.'}, status=400)
    if len(body) > MAX_LENGTH:
        return JsonResponse({'error': f'메시지는 {MAX_LENGTH}자까지 보낼 수 있습니다.'}, status=400)
    if Block.objects.filter(owner=request.user, target=other).exists():
        return JsonResponse({'error': '차단한 회원입니다. 차단을 풀면 보낼 수 있습니다.'}, status=403)
    if Block.objects.filter(owner=other, target=request.user).exists():
        return JsonResponse({'error': '이 회원에게는 메시지를 보낼 수 없습니다.'}, status=403)
    minute_ago = timezone.now() - timedelta(minutes=1)
    if Message.objects.filter(sender=request.user, created_at__gte=minute_ago).count() >= PER_MINUTE:
        return JsonResponse({'error': '메시지를 너무 빨리 보내고 있습니다. 잠시 후 다시 보내 주세요.'}, status=429)
    message = Message.objects.create(sender=request.user, recipient=other, body=body)
    return JsonResponse({'html': _bubbles(request, [message]), 'last': message.pk})


@login_needed
@require_POST
def block(request, pk):
    other = _other(request, pk)
    row, created = Block.objects.get_or_create(owner=request.user, target=other)
    if not created:
        row.delete()
    return redirect('dm:thread', pk=pk)


@login_needed
@require_POST
def clear(request, pk):
    """내 화면에서만 대화를 지움. 두 사람 모두 지운 메시지는 DB에서도 삭제"""
    me = request.user
    Message.objects.filter(sender=me, recipient_id=pk).update(hidden_by_sender=True)
    Message.objects.filter(sender_id=pk, recipient=me).update(hidden_by_recipient=True)
    Message.objects.filter(hidden_by_sender=True, hidden_by_recipient=True).delete()
    return redirect('dm:inbox')
