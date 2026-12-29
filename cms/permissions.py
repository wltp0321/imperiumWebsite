from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse
from django.shortcuts import render


def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def login_needed(view):
    """비로그인: 화면은 로그인 페이지로, fetch 요청은 401 JSON"""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            if is_ajax(request):
                return JsonResponse({'error': '로그인이 만료되었습니다. 다시 로그인해 주세요.'}, status=401)
            return redirect_to_login(request.get_full_path())
        return view(request, *args, **kwargs)
    return wrapper


def staff_needed(view):
    """관리자(is_staff)만 허용. 기존 사이트의 관리자 기준과 동일"""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            if is_ajax(request):
                return JsonResponse({'error': '관리자만 수정할 수 있습니다.'}, status=403)
            return render(request, 'cms/studio/denied.html', status=403)
        return view(request, *args, **kwargs)
    return login_needed(wrapper)
