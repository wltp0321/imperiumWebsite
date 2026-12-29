"""회원·권한 관리 잠금. 로그인과 별개로 관리자 비밀번호 또는 OTP를 확인해야 열림"""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from datetime import timedelta
from functools import wraps
from urllib.parse import quote

import segno
from django.contrib.auth.hashers import check_password
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .models import AdminSecurity
from .permissions import login_needed

UNLOCK_SECONDS = 15 * 60   # 마지막 사용 후 이 시간이 지나면 다시 잠김
MAX_FAILS = 5              # 연속으로 틀리면
LOCK_MINUTES = 10          # 이만큼 입력을 막음
STEP = 30                  # OTP 번호가 바뀌는 간격(초)


# --- OTP (RFC 6238, 구글 OTP 등 일반 인증 앱과 호환) ---
def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode()


def otp_at(secret, step):
    digest = hmac.new(base64.b32decode(secret), struct.pack('>Q', step), hashlib.sha1).digest()
    offset = digest[-1] & 15
    return f'{(struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7fffffff) % 10 ** 6:06d}'


def match_otp(secret, code, last_step=0):
    """맞으면 사용한 구간 번호, 틀리면 None. 휴대폰 시계 오차를 앞뒤 30초까지 허용"""
    code = ''.join(ch for ch in code if ch.isdigit())
    now = int(time.time()) // STEP
    for step in (now, now - 1, now + 1):
        if step > last_step and hmac.compare_digest(otp_at(secret, step), code):
            return step
    return None


def otp_qr(user, secret):
    name = quote(f'IMPERIUM Crew:{user.username}')
    uri = f'otpauth://totp/{name}?secret={secret}&issuer={quote("IMPERIUM Crew")}'
    return segno.make(uri, error='m').svg_inline(omitsize=True, border=3, dark='#1d1d1f', light='#ffffff')


# --- 잠금 상태 ---
def get_security(user):
    return AdminSecurity.objects.get_or_create(user=user)[0]


def is_unlocked(request):
    until = request.session.get('members_until', 0)
    return bool(request.user.is_superuser and request.session.get('members_user') == request.user.pk and until > time.time())


def unlock(request):
    request.session['members_user'] = request.user.pk
    request.session['members_until'] = time.time() + UNLOCK_SECONDS


def lock(request):
    request.session.pop('members_until', None)


def wait_minutes(security):
    if security.locked_until and security.locked_until > timezone.now():
        return int((security.locked_until - timezone.now()).total_seconds() // 60) + 1
    return 0


def _failed(security):
    security.fail_count += 1
    if security.fail_count >= MAX_FAILS:
        security.fail_count = 0
        security.locked_until = timezone.now() + timedelta(minutes=LOCK_MINUTES)
    security.save()


def verify(security, value):
    """관리자 비밀번호나 OTP 번호 중 하나라도 맞으면 True"""
    if wait_minutes(security):
        return False
    ok = bool(security.password and check_password(value, security.password))
    if not ok and security.otp_secret:
        step = match_otp(security.otp_secret, value, security.otp_last_step)
        if step:
            security.otp_last_step, ok = step, True
    if ok:
        security.fail_count, security.locked_until = 0, None
        security.save()
    else:
        _failed(security)
    return ok


def verify_login_password(security, value):
    """처음 설정할 때 본인 확인. 틀린 횟수를 같이 셈"""
    if wait_minutes(security):
        return False
    if security.user.check_password(value):
        return True
    _failed(security)
    return False


def _gate(request):
    """잠겨 있으면 이동할 응답, 열려 있으면 None"""
    if is_unlocked(request):
        unlock(request)  # 쓰는 동안에는 시간이 계속 연장됨
        return None
    if not get_security(request.user).is_ready:
        return redirect('studio:security')
    return redirect(f'/manage/unlock/?next={quote(request.get_full_path())}')


def members_only(view):
    """최고 관리자이면서 잠금을 푼 사람만 허용"""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            return render(request, 'cms/studio/denied.html', {'reason': '회원과 권한은 최고 관리자만 관리할 수 있습니다.'}, status=403)
        return _gate(request) or view(request, *args, **kwargs)
    return never_cache(login_needed(wrapper))


class MemberLockMiddleware:
    """Django 기본 관리자(/admin/)의 회원·그룹 화면에도 같은 잠금을 적용"""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        name = request.resolver_match.view_name or ''
        label = view_kwargs.get('app_label')
        protected = name.startswith(('admin:auth_', 'admin:account_')) or (
            name.startswith('admin:') and label in ('auth', 'account'))
        if protected and request.user.is_staff:
            if not request.user.is_superuser:
                return render(request, 'cms/studio/denied.html', {'reason': '회원과 권한은 최고 관리자만 관리할 수 있습니다.'}, status=403)
            return _gate(request)
        return None
