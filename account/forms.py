from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .models import Profile

class UserForm(UserCreationForm):
    email = forms.EmailField(label="이메일")

    class Meta:
        model = User
        fields = ("username", "password1", "password2", "email")
        labels = {
            'username': _('사용자 이름'),
            'password1': _('비밀번호'),
            'password2': _('비밀번호 확인'),
            'email': _('이메일'),
        }
        help_texts = {
            'username': _('필수! 문자, 숫자, @/./+/-/_ 만 사용할 수 있습니다.'),
        }
        error_messages = {
            'username': {
                'required': _('사용자 이름은 필수입니다.'),
                'unique': _('이미 존재하는 사용자 이름입니다.'),
            },
            'email': {
                'invalid': _('유효한 이메일 주소를 입력하세요.'),
                'required': _('이메일은 필수입니다.'),
            },
            'password2': {
                'password_mismatch': _('비밀번호가 일치하지 않습니다.'),
            },
        }
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        # 두 비밀번호가 모두 입력되었는데 서로 다를 경우 에러 발생
        if password1 and password2 and password1 != password2:
            self.add_error('password2', '비밀번호가 일치하지 않습니다.')
            
        return cleaned_data


class ProfileFieldsMixin(forms.Form):
    """별명·상태 메시지 입력칸. 가입과 회원 정보 수정에서 같이 사용"""
    nickname = forms.CharField(label='별명', max_length=20, required=False,
                               help_text='사이트에서 아이디 대신 보이는 이름입니다. 비워 두면 아이디가 보입니다.')
    status = forms.CharField(label='상태 메시지', max_length=80, required=False)

    def clean_nickname(self):
        name = ' '.join(self.cleaned_data['nickname'].split())
        if name:  # 다른 회원으로 오해하지 않도록 별명·아이디가 겹치지 않게 함
            taken = User.objects.filter(Q(profile__nickname__iexact=name) | Q(username__iexact=name))
            if taken.exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('이미 다른 회원이 쓰는 이름입니다.')
        return name

    def save_profile(self, user):
        Profile.objects.update_or_create(user=user, defaults={
            'nickname': self.cleaned_data['nickname'], 'status': self.cleaned_data['status']})


class SignupForm(ProfileFieldsMixin, UserForm):
    pass


class CustomUserChangeForm(ProfileFieldsMixin, UserChangeForm):
    password = None
    field_order = ['username', 'nickname', 'status', 'email']

    class Meta:
        model = User
        fields = ("username", "email")
        labels = {'username': _('아이디'), 'email': _('이메일')}
        help_texts = {'username': _('로그인할 때 쓰는 아이디입니다. 문자, 숫자, @/./+/-/_ 만 사용할 수 있습니다.')}
        error_messages = {
            'username': {
                'required': _('아이디는 필수입니다.'),
                'unique': _('이미 존재하는 아이디입니다.'),
            },
            'email': {
                'invalid': _('유효한 이메일 주소를 입력하세요.'),
                'required': _('이메일은 필수입니다.'),
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        profile = getattr(self.instance, 'profile', None) if self.instance.pk else None
        if profile:
            self.initial.update(nickname=profile.nickname, status=profile.status)
