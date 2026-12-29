"""관리 화면(/manage/)에 나오는 데이터 목록.

새 모델을 관리 화면에 넣으려면 SECTIONS 에 Section 하나만 추가하면
목록·검색·표에서 바로 수정·추가·삭제가 자동으로 만들어집니다.
"""
from dataclasses import dataclass, field

from django import forms
from django.urls import reverse

from about_crew.models import aboutCrew
from about_crewones.models import CrewMember
from blog.models import Category, Comment, Post
from notice.models import ArchivedNotice, ImportantNotice, NormalNotice
from projects.models import Project
from worklog.models import Log

from .models import Block, Entry, HomeTile, Page, SiteText


@dataclass
class Section:
    key: str                 # URL에 쓰이는 이름
    label: str               # 화면에 보이는 이름
    model: type
    inline: list             # 표에서 바로 고칠 수 있는 필드
    form_fields: list = None  # 추가/편집 폼 필드 (없으면 inline과 동일)
    columns: list = field(default_factory=list)   # 읽기 전용 열 [(제목, 속성)]
    search: list = field(default_factory=list)
    widgets: dict = field(default_factory=dict)
    labels: dict = field(default_factory=dict)
    ordering: list = None
    can_create: bool = True
    can_delete: bool = True
    create_url: str = None   # 전용 작성 화면이 있으면 URL 이름
    edit_url: object = None  # 전용 편집 화면이 있으면 obj → URL 함수
    help: str = ''
    # 사이트 화면에서 바로 추가·수정하는 창 (order 필드가 있는 모델만)
    quick: list = None        # 창에 나올 필드
    group_field: str = None   # 같은 모델을 여러 목록으로 나누는 필드
    sortable: bool = False    # 드래그로 순서를 바꿀 수 있는지 (order 필드 필요)
    bulk: list = field(default_factory=list)   # 체크박스로 골라 한꺼번에 바꿀 수 있는 필드
    parent: tuple = None      # 특정 항목 것만 모아 보기: (주소 변수, 필드)

    @property
    def fields(self):
        return self.form_fields or self.inline

    @property
    def model_label(self):
        return self.model._meta.label_lower

    def queryset(self):
        qs = self.model._default_manager.all()
        return qs.order_by(*self.ordering) if self.ordering else qs

    def get_create_url(self):
        return reverse(self.create_url) if self.create_url else reverse('studio:create', args=[self.key])

    def get_edit_url(self, obj):
        return self.edit_url(obj) if self.edit_url else reverse('studio:edit', args=[self.key, obj.pk])


def line():
    return forms.TextInput()


def color():
    # data-color 가 붙은 입력칸은 quick.js 가 컬러 팔레트로 바꿔 줌
    return forms.TextInput(attrs={'data-color': '', 'maxlength': 7})


def link():
    # data-link: 직접 입력하거나 홈페이지 지도에서 고를 수 있는 칸
    return forms.TextInput(attrs={'data-link': '', 'placeholder': 'https://'})


def slider():
    return forms.NumberInput(attrs={'type': 'range', 'min': 0, 'max': 100, 'data-range': ''})


def _notice(key, label, model):
    return Section(
        key=f'notice-{key}', label=label, model=model,
        inline=['title', 'is_published'], columns=[('작성일', 'created_at')], bulk=['is_published'],
        search=['title', 'content'], create_url='notice:create',
        edit_url=lambda o: reverse('notice:edit', args=[key, o.pk]),
        help='체크해서 다른 종류의 공지로 옮길 수도 있습니다.')


TILE_FIELDS = ['title', 'text', 'link', 'button', 'color', 'color2', 'hover_color', 'glow',
               'content', 'width', 'image', 'is_published']

GROUPS = [
    ('글', [
        Section('post', '블로그', Post, inline=['title', 'category', 'is_published'],
                columns=[('작성자', 'author'), ('조회', 'view_count'), ('작성일', 'created_at')],
                search=['title', 'content', 'tags'], ordering=['-created_at'], bulk=['is_published', 'category'],
                parent=('category', 'category_id'), create_url='blog:post_create',
                edit_url=lambda o: reverse('blog:post_edit', args=[o.pk])),
        Section('category', '블로그 카테고리', Category, inline=['name'], sortable=True, search=['name']),
        Section('comment', '댓글', Comment, inline=['content'],
                columns=[('글', 'post'), ('작성자', 'author'), ('작성일', 'created_at')],
                search=['content', 'author__username', 'author__profile__nickname', 'post__title'],
                ordering=['-created_at'], can_create=False, parent=('post', 'post_id')),
        Section('log', '작업 로그', Log, inline=['title', 'kind', 'project', 'is_published'],
                columns=[('날짜', 'date')], search=['title', 'content'], bulk=['is_published', 'kind', 'project'],
                create_url='worklog:create', edit_url=lambda o: reverse('worklog:edit', args=[o.pk])),
        _notice('important', '중요 공지', ImportantNotice),
        _notice('normal', '일반 공지', NormalNotice),
        _notice('archived', '아카이브 공지', ArchivedNotice),
    ]),
    ('페이지', [
        Section('page', '페이지', Page, inline=['title', 'show_in_nav', 'is_published'],
                form_fields=['title', 'template', 'summary', 'content', 'slug', 'show_in_nav', 'is_published'],
                columns=[('유형', 'get_template_display')], bulk=['is_published', 'show_in_nav', 'template'],
                widgets={'template': forms.RadioSelect}, search=['title', 'content'],
                help='상단 메뉴의 순서와 폴더는 "상단 메뉴"에서 바꿉니다.'),
        Section('entry', '페이지 글', Entry, inline=['title', 'summary', 'is_published'],
                form_fields=['page', 'title', 'summary', 'image', 'content', 'link', 'date', 'is_published'],
                columns=[('페이지', 'page'), ('날짜', 'date')], bulk=['is_published', 'page'],
                search=['title', 'content', 'page__title'], parent=('page', 'page_id'), group_field='page', sortable=True,
                help='글 목록형·갤러리형 페이지에 올리는 글입니다.'),
    ]),
    ('크루', [
        Section('project', '프로젝트', Project, inline=['name', 'status', 'is_published', 'description'],
                form_fields=['name', 'description', 'status', 'github_repo', 'detail_url', 'is_published'],
                search=['name', 'description'], sortable=True, bulk=['is_published', 'status']),
        Section('crew', '팀원', CrewMember, inline=['name', 'position', 'is_published', 'description'],
                form_fields=['name', 'position', 'description', 'image', 'is_published'],
                search=['name', 'position'], sortable=True, bulk=['is_published']),
    ]),
    ('사이트', [
        Section('tile', '메인 박스', HomeTile, inline=['title', 'text', 'is_published', 'width'],
                form_fields=TILE_FIELDS, quick=TILE_FIELDS, columns=[('이동할 곳', 'link')],
                widgets={'color': color, 'color2': color, 'hover_color': color, 'link': link, 'glow': slider},
                search=['title', 'text'], sortable=True, bulk=['is_published', 'width', 'content']),
        Section('text', '사이트 문구', SiteText, inline=['value'], columns=[('위치', 'label')],
                search=['label', 'value'], can_create=False, can_delete=False),
        Section('block', '메인·소개 블록', Block,
                inline=['emoji', 'title', 'text'],
                form_fields=['group', 'emoji', 'title', 'text', 'url'],
                columns=[('위치', 'get_group_display')], search=['title', 'text'], sortable=True, bulk=['group'],
                quick=['emoji', 'title', 'text', 'url'], group_field='group'),
        Section('feature', '크루 소개 특징', aboutCrew,
                inline=['emoji', 'title', 'content'],
                widgets={'emoji': line, 'title': line}, search=['title', 'content'], sortable=True,
                quick=['emoji', 'title', 'content']),
    ]),
]

SECTIONS = {s.key: s for _, sections in GROUPS for s in sections}
