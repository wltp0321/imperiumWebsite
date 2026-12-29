from django.conf import settings
from django.db import models


class Profile(models.Model):
    """사이트에서 보이는 별명과 상태 메시지"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile', verbose_name='회원')
    nickname = models.CharField('별명', max_length=20, blank=True)
    status = models.CharField('상태 메시지', max_length=80, blank=True)

    class Meta:
        verbose_name = verbose_name_plural = '회원 프로필'

    def __str__(self):
        return self.nickname or self.user.username


def display_name(user):
    """화면에 보일 이름: 별명, 없으면 아이디"""
    if user is None:
        return '탈퇴한 회원'
    profile = getattr(user, 'profile', None)
    return profile.nickname if profile and profile.nickname else user.username
