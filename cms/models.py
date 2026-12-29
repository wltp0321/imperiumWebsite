import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .menu import BUILTIN
from .page_templates import DEFAULT_TEMPLATE, get_template, template_choices
from .richtext import RichContent


def validate_link(value):
    """홈페이지 안 주소(/로 시작) 또는 http(s) 주소만 허용"""
    if not re.match(r'^(https?://[^\s]+|/(?![/\\])[^\s]*)$', value or ''):
        raise ValidationError('https:// 로 시작하는 주소를 넣거나 홈페이지에서 골라 주세요.')


validate_color = RegexValidator(r'^#[0-9a-fA-F]{6}$', '색상을 팔레트에서 골라 주세요.')


class SiteText(models.Model):
    """메인 제목, 푸터 등 템플릿에 박혀 있던 문구"""
    key = models.SlugField('키', max_length=60, unique=True)
    label = models.CharField('위치', max_length=100)
    value = models.TextField('문구', blank=True)
    order = models.PositiveIntegerField('순서', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = verbose_name_plural = '사이트 문구'

    def __str__(self):
        return self.label


class Block(models.Model):
    """메인 '크루 특징', 소개 페이지 '크루 정보'에 반복 출력되는 블록"""
    GROUP_CHOICES = [
        ('home_feature', '메인: 크루 특징'),
        ('crew_info', '크루 소개: 크루 정보'),
    ]
    group = models.CharField('위치', max_length=30, choices=GROUP_CHOICES, default='home_feature')
    emoji = models.CharField('이모지', max_length=16, blank=True)
    title = models.CharField('제목', max_length=100)
    text = models.TextField('내용', blank=True)
    url = models.URLField('링크', blank=True)
    order = models.PositiveIntegerField('순서', default=0)

    class Meta:
        ordering = ['group', 'order', 'id']
        verbose_name = verbose_name_plural = '메인·소개 블록'

    def __str__(self):
        return self.title


class Page(RichContent, models.Model):
    """관리 화면에서 추가하는 새 페이지"""
    title = models.CharField('페이지 이름', max_length=100)
    slug = models.SlugField(
        '주소', max_length=100, unique=True, blank=True, allow_unicode=True,
        help_text='비워 두면 페이지 이름으로 자동 생성됩니다. 예: portfolio → /pages/portfolio/')
    template = models.CharField('유형', max_length=30, choices=template_choices, default=DEFAULT_TEMPLATE)
    summary = models.CharField('한 줄 소개', max_length=200, blank=True)
    content = models.TextField('본문', blank=True)
    is_html = models.BooleanField('편집기로 작성', default=False, editable=False)
    show_in_nav = models.BooleanField('상단 메뉴에 표시', default=True)
    is_published = models.BooleanField('공개', default=True)
    created_at = models.DateTimeField('작성일', auto_now_add=True)
    updated_at = models.DateTimeField('수정일', auto_now=True)

    class Meta:
        ordering = ['id']
        verbose_name = verbose_name_plural = '페이지'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)
        # '상단 메뉴에 표시'와 메뉴 구성을 맞춤
        item = MenuItem.objects.filter(page=self).first()
        if self.show_in_nav and not item:
            MenuItem.objects.create(kind='page', page=self)
        elif not self.show_in_nav and item:
            item.delete()

    def _unique_slug(self):
        base = slugify(self.title, allow_unicode=True)[:90] or 'page'
        slug, n = base, 2
        while Page.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug, n = f'{base}-{n}', n + 1
        return slug

    def get_absolute_url(self):
        return reverse('cms:page', args=[self.slug])

    @property
    def has_entries(self):
        return get_template(self.template)['has_entries']


class Entry(RichContent, models.Model):
    """글 목록형·갤러리형 페이지에 올리는 글(항목)"""
    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name='entries', verbose_name='페이지')
    title = models.CharField('제목', max_length=200)
    summary = models.CharField('요약', max_length=200, blank=True)
    image = models.ImageField('대표 이미지', upload_to='page_images/', blank=True, null=True)
    content = models.TextField('본문', blank=True)
    is_html = models.BooleanField('편집기로 작성', default=False, editable=False)
    link = models.URLField('외부 링크', blank=True)
    date = models.DateTimeField('날짜', default=timezone.now)
    order = models.PositiveIntegerField('순서', default=0, help_text='작은 숫자가 먼저, 같으면 최신 글이 먼저 나옵니다.')
    is_published = models.BooleanField('공개', default=True)

    class Meta:
        ordering = ['order', '-date']
        verbose_name = verbose_name_plural = '페이지 글'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('cms:entry', args=[self.page.slug, self.pk])


class MenuItem(models.Model):
    """상단 메뉴 한 칸. 폴더 안에 다른 칸을 넣으면 아래로 펼쳐짐"""
    KINDS = [('builtin', '기본 화면'), ('page', '추가한 페이지'), ('url', '링크'), ('folder', '폴더')]
    kind = models.CharField('종류', max_length=10, choices=KINDS)
    label = models.CharField('메뉴 이름', max_length=50, blank=True)
    key = models.CharField('기본 화면', max_length=20, blank=True)
    page = models.OneToOneField(Page, null=True, blank=True, on_delete=models.CASCADE, verbose_name='페이지')
    url = models.CharField('링크', max_length=500, blank=True, validators=[validate_link])
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='children', verbose_name='폴더')
    order = models.IntegerField('순서', default=0)
    is_visible = models.BooleanField('표시', default=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = verbose_name_plural = '상단 메뉴'

    def __str__(self):
        return self.text

    def save(self, *args, **kwargs):
        if not self.pk and not self.order:  # 새 칸은 맨 뒤에
            last = MenuItem.objects.filter(parent=self.parent).aggregate(n=models.Max('order'))['n']
            self.order = 0 if last is None else last + 1
        super().save(*args, **kwargs)

    @property
    def text(self):
        if self.label:
            return self.label
        if self.kind == 'page' and self.page:
            return self.page.title
        return BUILTIN.get(self.key, ('메뉴',))[0]

    name = text

    @property
    def href(self):
        if self.kind == 'page' and self.page:
            return self.page.get_absolute_url()
        if self.kind == 'builtin' and self.key in BUILTIN:
            return reverse(BUILTIN[self.key][1])
        return self.url

    @property
    def is_ready(self):
        """방문자에게 보여도 되는 칸인지"""
        if self.kind == 'page':
            return bool(self.page and self.page.is_published)
        return self.kind == 'folder' or bool(self.href)


class HomeTile(models.Model):
    """메인 화면의 박스"""
    CONTENTS = [
        ('', '내용 없음'), ('crew', '팀원 얼굴'), ('log', '최근 작업 로그'), ('blog', '최근 블로그 글'),
        ('notice', '최근 공지'), ('project', '프로젝트'),
    ]
    WIDTHS = [('half', '절반'), ('full', '한 줄 전체')]
    title = models.CharField('제목', max_length=100)
    text = models.TextField('설명', blank=True)
    link = models.CharField('누르면 이동할 곳', max_length=500, blank=True, validators=[validate_link])
    button = models.CharField('버튼 글자', max_length=40, blank=True)
    content = models.CharField('박스 안에 보여 줄 내용', max_length=10, choices=CONTENTS, blank=True, default='')
    width = models.CharField('너비', max_length=5, choices=WIDTHS, default='half')
    image = models.ImageField('배경 이미지', upload_to='tiles/', blank=True, null=True)
    color = models.CharField('배경색', max_length=7, default='#f5f5f7', validators=[validate_color])
    color2 = models.CharField('그라데이션 색', max_length=7, blank=True, validators=[validate_color],
                              help_text='고르면 배경색에서 이 색으로 이어집니다.')
    hover_color = models.CharField('호버 색', max_length=7, default='#ffffff', validators=[validate_color])
    glow = models.PositiveSmallIntegerField('번짐 정도', default=60, validators=[MaxValueValidator(100)])
    is_published = models.BooleanField('공개', default=True)
    order = models.IntegerField('순서', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = verbose_name_plural = '메인 박스'

    def __str__(self):
        return self.title

    @staticmethod
    def _luminance(color):
        parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

    @property
    def tone(self):
        """배경에 맞춰 글자색을 자동으로 고름: light(밝은 글자) / dark(어두운 글자)"""
        if self.image:
            return 'light'
        colors = [self.color] + ([self.color2] if self.color2 else [])
        lum = sum(map(self._luminance, colors)) / len(colors)
        return 'light' if 1.05 / (lum + .05) >= 3.2 else 'dark'

    @property
    def blue_button(self):
        """파란 버튼이 배경에 묻히지 않을 때만 사용"""
        if self.image or self.color2:
            return False
        lum, blue = self._luminance(self.color), self._luminance('#0071e3')
        return (max(lum, blue) + .05) / (min(lum, blue) + .05) >= 2.8

    @property
    def style(self):
        # 색상은 저장할 때 #rrggbb 형식만 통과하므로 그대로 써도 안전
        return (f'--tile:{self.color};--tile2:{self.color2 or self.color};--hover:{self.hover_color};'
                f'--glow:{self.glow}')

    @property
    def external(self):
        return self.link.startswith('http')


class ChangeLog(models.Model):
    """DB 수정 기록 (cms/history.py 가 자동으로 작성)"""
    ACTIONS = [('create', '추가'), ('update', '수정'), ('delete', '삭제'), ('restore', '복원')]
    batch = models.UUIDField('묶음', default=uuid.uuid4, db_index=True)
    model = models.CharField('종류', max_length=60, db_index=True)
    object_id = models.BigIntegerField('번호', db_index=True)
    name = models.CharField('이름', max_length=100)
    action = models.CharField('작업', max_length=10, choices=ACTIONS)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='수정한 사람')
    user_name = models.CharField('수정한 사람 이름', max_length=150, blank=True)
    before = models.JSONField('이전', null=True)
    after = models.JSONField('이후', null=True)
    created_at = models.DateTimeField('시각', auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-id']
        verbose_name = verbose_name_plural = '수정 기록'

    @property
    def model_label(self):
        from .history import TRACKED
        return TRACKED.get(self.model, self.model)


class AdminSecurity(models.Model):
    """회원·권한 관리에 들어갈 때 쓰는 별도 비밀번호와 OTP"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='admin_security')
    password = models.CharField(max_length=128, blank=True)      # 해시로만 저장
    otp_secret = models.CharField(max_length=64, blank=True)
    otp_last_step = models.BigIntegerField(default=0)            # 같은 번호를 두 번 쓰지 못하게 함
    fail_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    @property
    def is_ready(self):
        return bool(self.password or self.otp_secret)
