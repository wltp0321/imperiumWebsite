"""상단 메뉴와, 링크를 고를 때 쓰는 홈페이지 지도"""
from django.urls import reverse

# 사이트에 기본으로 있는 화면: 키 → (이름, URL 이름)
BUILTIN = {
    'about': ('크루 소개', 'about_crews'),
    'crew': ('팀원', 'about_crewones:crew_list'),
    'log': ('작업 로그', 'worklog:list'),
    'blog': ('블로그', 'blog:post_list'),
    'project': ('크루 프로젝트', 'projects:list'),
    'notice': ('공지사항', 'notice:list'),
}


def build_menu():
    """화면에 그릴 메뉴. 비공개 페이지와 빈 폴더는 빼고 돌려줌"""
    from .models import MenuItem
    items = list(MenuItem.objects.filter(is_visible=True).select_related('page'))
    children = {}
    for item in items:
        children.setdefault(item.parent_id, []).append(item)

    def node(item):
        return {'label': item.text, 'href': item.href, 'external': item.href.startswith('http'),
                'folder': item.kind == 'folder',
                'children': [node(c) for c in children.get(item.pk, []) if c.is_ready]}
    nodes = [node(i) for i in children.get(None, []) if i.is_ready]
    return [n for n in nodes if not n['folder'] or n['children']]


def site_tree():
    """박스·메뉴에서 연결할 곳을 고르는 홈페이지 지도"""
    from blog.models import Post
    from notice.views import NOTICE_MODELS
    from projects.models import Project
    from worklog.models import Log
    from .models import Page

    def leaf(title, url, children=()):
        return {'title': title or '제목 없음', 'url': url, 'children': list(children)}

    def items(queryset):
        return [leaf(getattr(o, 'title', None) or getattr(o, 'name', ''), o.get_absolute_url()) for o in queryset[:200]]

    tree = [leaf('메인', reverse('main'))]
    kids = {
        'log': lambda: items(Log.objects.filter(is_published=True)),
        'blog': lambda: items(Post.objects.filter(is_published=True)),
        'project': lambda: items(Project.objects.filter(is_published=True)),
        'notice': lambda: [leaf(label, f"{reverse('notice:list')}#{key}", items(model.objects.filter(is_published=True)))
                           for key, (label, model) in NOTICE_MODELS.items()],
    }
    for key, (title, view) in BUILTIN.items():
        tree.append(leaf(title, reverse(view), kids[key]() if key in kids else ()))
    for page in Page.objects.filter(is_published=True):
        tree.append(leaf(page.title, page.get_absolute_url(), items(page.entries.filter(is_published=True))))
    tree += [leaf('회원가입', reverse('account:signup')), leaf('로그인', reverse('account:login'))]
    return tree
