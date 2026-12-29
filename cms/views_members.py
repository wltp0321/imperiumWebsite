"""회원·권한 관리와 잠금 설정. 모든 화면이 members_only 로 보호됨"""
from django import forms
from django.contrib import messages
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group, Permission, User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from account.models import Profile

from . import history
from .permissions import login_needed
from .security import (get_security, is_unlocked, lock, match_otp, members_only, new_secret, otp_qr, unlock, verify,
                       verify_login_password, wait_minutes)
from .views_studio import _next_url, _render


def _superuser(view):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            return render(request, 'cms/studio/denied.html', {'reason': '회원과 권한은 최고 관리자만 관리할 수 있습니다.'}, status=403)
        return view(request, *args, **kwargs)
    return never_cache(login_needed(wrapper))


def _wait_message(security):
    minutes = wait_minutes(security)
    return f'여러 번 틀려 잠시 잠겼습니다. {minutes}분 뒤에 다시 시도해 주세요.' if minutes else ''


# --- 잠금 ---
@_superuser
def unlock_view(request):
    security = get_security(request.user)
    if not security.is_ready:
        return redirect('studio:security')
    error = _wait_message(security)
    if request.method == 'POST' and not error:
        if verify(security, request.POST.get('code', '')):
            unlock(request)
            return redirect(_next_url(request, '/manage/members/'))
        error = _wait_message(security) or '비밀번호나 OTP 번호가 맞지 않습니다.'
    return _render(request, 'unlock.html', {
        'tool': 'members', 'security': security, 'error': error, 'next': _next_url(request, '')})


@_superuser
@require_POST
def lock_view(request):
    lock(request)
    messages.success(request, '회원 관리를 잠갔습니다.')
    return redirect('studio:dashboard')


@_superuser
def security(request):
    """관리자 비밀번호·OTP 만들기와 변경"""
    item = get_security(request.user)
    # 처음에는 로그인 비밀번호로 본인 확인, 그다음부터는 기존 잠금을 풀어야 바꿀 수 있음
    if item.is_ready and not is_unlocked(request):
        return redirect('/manage/unlock/?next=/manage/security/')
    error = ''
    action = request.POST.get('action')
    if request.method == 'POST':
        first = not item.is_ready
        if first and not verify_login_password(item, request.POST.get('login_password', '')):
            error = _wait_message(item) or '로그인 비밀번호가 맞지 않습니다.'
        elif action == 'password':
            new = request.POST.get('new_password', '')
            try:
                validate_password(new, request.user)
                if new != request.POST.get('new_password2', ''):
                    raise ValidationError('두 비밀번호가 서로 다릅니다.')
                if request.user.check_password(new):
                    raise ValidationError('로그인 비밀번호와 다르게 정해 주세요.')
            except ValidationError as e:
                error = ' '.join(e.messages)
            else:
                item.password = make_password(new)
                item.save()
                messages.success(request, '관리자 비밀번호를 저장했습니다.')
        elif action == 'otp':
            secret = request.session.get('otp_new', '')
            step = match_otp(secret, request.POST.get('code', '')) if secret else None
            if step:
                item.otp_secret, item.otp_last_step = secret, step
                item.save()
                request.session.pop('otp_new', None)
                messages.success(request, 'OTP를 연결했습니다.')
            else:
                error = 'OTP 번호가 맞지 않습니다. 앱에 지금 보이는 6자리를 입력해 주세요.'
        elif action in ('remove_password', 'remove_otp'):
            if not (item.password and item.otp_secret):
                error = '둘 중 하나는 남아 있어야 합니다. 다른 방법을 먼저 만들어 주세요.'
            elif action == 'remove_password':
                item.password = ''
            else:
                item.otp_secret = ''
            if not error:
                item.save()
                messages.success(request, '삭제했습니다.')
        if not error:
            unlock(request)
            return redirect('studio:security')
    secret = request.session.get('otp_new')
    if not item.otp_secret and not secret:
        secret = request.session['otp_new'] = new_secret()
    return _render(request, 'security.html', {
        'tool': 'security', 'security': item, 'error': error, 'error_action': action,
        'secret': secret, 'qr': otp_qr(request.user, secret) if not item.otp_secret else ''})


# --- 회원 ---
class MemberForm(forms.ModelForm):
    nickname = forms.CharField(label='별명', max_length=20, required=False)
    status = forms.CharField(label='상태 메시지', max_length=80, required=False)
    new_password = forms.CharField(label='새 비밀번호', required=False, strip=False,
                                   widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
                                   help_text='회원이 비밀번호를 잊었을 때만 적으세요. 비워 두면 바뀌지 않습니다.')

    class Meta:
        model = User
        fields = ['username', 'email', 'is_active', 'is_staff', 'is_superuser', 'groups']
        labels = {'username': '아이디', 'email': '이메일', 'is_active': '로그인 허용', 'is_staff': '관리자',
                  'is_superuser': '최고 관리자', 'groups': '권한 그룹'}
        help_texts = {'username': '', 'is_active': '', 'groups': '',
                      'is_staff': '글과 사이트 내용을 관리할 수 있습니다.',
                      'is_superuser': '회원과 권한까지 모두 관리할 수 있습니다.'}
        widgets = {'groups': forms.CheckboxSelectMultiple}

    field_order = ['username', 'nickname', 'status', 'email', 'is_active', 'is_staff', 'is_superuser', 'groups', 'new_password']

    def __init__(self, *args, me=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.me = me
        profile = getattr(self.instance, 'profile', None)
        if profile:
            self.initial.update(nickname=profile.nickname, status=profile.status)

    def clean_nickname(self):
        name = ' '.join(self.cleaned_data['nickname'].split())
        if name and User.objects.filter(Q(profile__nickname__iexact=name) | Q(username__iexact=name)).exclude(
                pk=self.instance.pk).exists():
            raise ValidationError('이미 다른 회원이 쓰는 이름입니다.')
        return name

    def clean_new_password(self):
        value = self.cleaned_data['new_password']
        if value:
            validate_password(value, self.instance)
        return value

    def clean(self):
        data = super().clean()
        if self.instance == self.me and not (data.get('is_active') and data.get('is_staff') and data.get('is_superuser')):
            raise ValidationError('내 계정의 관리 권한은 직접 끌 수 없습니다.')
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data['new_password']:
            user.set_password(self.cleaned_data['new_password'])
        user.save()
        self.save_m2m()
        Profile.objects.update_or_create(user=user, defaults={
            'nickname': self.cleaned_data['nickname'], 'status': self.cleaned_data['status']})
        return user


@members_only
def member_list(request):
    users = User.objects.select_related('profile').order_by('-date_joined')
    query, role = request.GET.get('q', '').strip(), request.GET.get('role', '')
    if query:
        users = users.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(profile__nickname__icontains=query))
    if role == 'staff':
        users = users.filter(is_staff=True)
    if role == 'inactive':
        users = users.filter(is_active=False)
    return _render(request, 'members.html', {
        'tool': 'members', 'query': query, 'role': role, 'objects': Paginator(users, 50).get_page(request.GET.get('p'))})


@members_only
def member_edit(request, pk):
    member = get_object_or_404(User, pk=pk)
    form = MemberForm(request.POST or None, instance=member, me=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '회원 정보를 저장했습니다.')
        return redirect('studio:members')
    return _render(request, 'member_form.html', {'tool': 'members', 'form': form, 'member': member})


BULK = {'activate': ('is_active', True), 'deactivate': ('is_active', False), 'staff': ('is_staff', True), 'unstaff': ('is_staff', False)}


@members_only
@require_POST
def member_bulk(request):
    ids = [i for i in request.POST.getlist('ids') if i.isdigit()]
    action = request.POST.get('value') or request.POST.get('action')
    members = list(User.objects.filter(pk__in=ids))
    if not members:
        return JsonResponse({'error': '회원을 먼저 선택해 주세요.'}, status=400)
    if request.user in members or any(m.is_superuser for m in members):
        return JsonResponse({'error': '최고 관리자는 한꺼번에 바꿀 수 없습니다. 편집 화면에서 바꿔 주세요.'}, status=400)
    if action == 'delete':
        for member in members:
            pk = member.pk
            with history.paused():  # 삭제한 회원의 개인정보를 기록에 남기지 않음
                member.delete()
            history.forget_user(pk)
        done = f'회원 {len(members)}명을 삭제했습니다.'
    elif action in BULK:
        name, value = BULK[action]
        for member in members:
            setattr(member, name, value)
            member.save()
        done = f'회원 {len(members)}명을 바꿨습니다.'
    else:
        return JsonResponse({'error': '할 수 없는 작업입니다.'}, status=400)
    messages.success(request, done)
    return JsonResponse({'ok': True})


# --- 권한 그룹 ---
class GroupForm(forms.ModelForm):
    class Meta:
        model = Group
        fields = ['name', 'permissions']
        labels = {'name': '그룹 이름', 'permissions': '권한'}


ACTIONS = [('view', '보기'), ('add', '추가'), ('change', '수정'), ('delete', '삭제')]


@members_only
def group_list(request):
    return _render(request, 'groups.html', {
        'tool': 'groups', 'items': Group.objects.annotate(n_users=Count('user', distinct=True), n_perms=Count('permissions', distinct=True))})


@members_only
def group_edit(request, pk=None):
    group = get_object_or_404(Group, pk=pk) if pk else None
    if group and request.POST.get('action') == 'delete':
        group.delete()
        messages.success(request, '권한 그룹을 삭제했습니다.')
        return redirect('studio:groups')
    form = GroupForm(request.POST or None, instance=group)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '권한 그룹을 저장했습니다.')
        return redirect('studio:groups')
    # 데이터 종류마다 보기·추가·수정·삭제를 한 줄로 정리
    chosen = {int(i) for i in request.POST.getlist('permissions') if i.isdigit()} if request.method == 'POST' else (
        set(group.permissions.values_list('pk', flat=True)) if group else set())
    perms = {(p.content_type.app_label + '.' + p.content_type.model, p.codename.split('_')[0]): p.pk
             for p in Permission.objects.select_related('content_type')}
    table = [(label, [(perms.get((key, a)), name, perms.get((key, a)) in chosen) for a, name in ACTIONS])
             for key, label in history.TRACKED.items() if key not in history.MEMBER_MODELS]
    return _render(request, 'group_form.html', {'tool': 'groups', 'form': form, 'group': group, 'table': table, 'actions': ACTIONS})
