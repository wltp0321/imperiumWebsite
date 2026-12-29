"""추가 기능 확인: 편집기 글 검사, 메인 박스, 메뉴, 순서, 일괄 작업, 회원 잠금, 수정 기록, 메시지"""
import json
import time
from unittest import mock

from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.core.management import call_command
from django.test import Client, TestCase

from about_crewones.models import CrewMember
from account.models import Profile
from blog.models import Category, Comment, Post
from cms import security
from cms.models import ChangeLog, HomeTile, MenuItem, Page
from cms.richtext import clean_html
from dm.models import Message
from notice.models import ArchivedNotice, NormalNotice
from projects.models import Project
from worklog.models import Log

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}


class Base(TestCase):
    def setUp(self):
        Site.objects.create(domain='testserver', name='test')
        self.staff = User.objects.create_user('admin1', '', 'pw-Admin-1', is_staff=True)
        self.root = User.objects.create_superuser('root', '', 'pw-Root-1')
        self.member = User.objects.create_user('member', '', 'pw-Member-1')
        self.client.force_login(self.staff)

    def ajax(self, url, data=None, client=None):
        return (client or self.client).post(url, data or {}, **AJAX)


class RichTextTests(TestCase):
    def test_dangerous_html_is_removed(self):
        dirty = [
            '<script>alert(1)</script>', '<img src=x onerror=alert(1)>', '<a href="javascript:alert(1)">x</a>',
            '<a href="java\tscript:alert(1)">x</a>', '<svg onload=alert(1)>', '<p style="background:url(javascript:1)">x</p>',
            '<iframe src="https://evil.example/"></iframe>', '<iframe srcdoc="<script>1</script>"></iframe>',
            '<p onclick="x()">a</p>', '<style>*{}</style>', '<form action="/x"><input></form>',
            '<p style="position:fixed;color:red">x</p>', '<img src="data:text/html,x">', '<math><mtext><script>1</script>',
        ]
        for text in dirty:
            with self.subTest(text):
                clean = clean_html(text).lower()
                for bad in ('script', 'onerror', 'onload', 'onclick', 'evil.example', 'srcdoc', '<style', '<form', '<input',
                            'url(', 'position', 'data:'):
                    self.assertNotIn(bad, clean)

    def test_editor_html_is_kept(self):
        text = ('<h2>제목</h2><p style="text-align: center"><b>굵게</b><span style="color: #ff0000; font-size: 24px">색</span></p>'
                '<blockquote class="q2"><p>인용</p></blockquote><hr class="short">'
                '<figure class="img img-s left"><img src="/media/a.png" alt="a"><figcaption>설명</figcaption></figure>'
                '<figure class="video"><iframe src="https://www.youtube.com/embed/dQw4w9WgXcQ"></iframe></figure>'
                '<table><tbody><tr><th>1</th></tr></tbody></table><pre><code>a &lt; b</code></pre>')
        once = clean_html(text)
        for piece in ('text-align', 'font-size: 24px', 'class="q2"', 'class="short"', 'img-s left', '설명', 'youtube', '<th>', 'a &lt; b'):
            self.assertIn(piece, once)
        self.assertEqual(clean_html(once), once)  # 다시 저장해도 바뀌지 않음


class BlogTests(Base):
    def test_write_like_naver_blog(self):
        self.client.post('/blog/post/new/', {'title': '글', 'content': '<p>본문<script>x</script></p>', 'new_category': '공략',
                                             'tags': '#하나, 둘', 'is_published': '0'})
        post = Post.objects.get()
        self.assertEqual((post.category.name, post.tag_list(), post.is_published), ('공략', ['하나', '둘'], False))
        self.assertNotContains(self.client.get(post.get_absolute_url()), '<script>x')
        visitor = Client()
        self.assertNotContains(visitor.get('/blog/'), post.get_absolute_url())
        self.assertRedirects(visitor.get(post.get_absolute_url()), '/')
        for url in ('/sitemap.xml', '/'):
            self.assertNotContains(visitor.get(url), post.get_absolute_url())

    def test_old_markdown_post(self):
        post = Post.objects.create(title='옛글', content='**굵게**', author=self.staff)
        self.assertContains(self.client.get(f'/blog/post/{post.pk}/edit/'), '&lt;strong&gt;굵게')
        self.client.post(f'/blog/post/{post.pk}/edit/', {'title': '옛글', 'content': '<p>새 글</p>', 'is_published': '1'})
        self.assertContains(Client().get(post.get_absolute_url()), '<p>새 글</p>')

    def test_filter_search_and_views(self):
        cat = Category.objects.create(name='분류')
        one = Post.objects.create(title='하나', content='사과', category=cat, tags='과일', author=self.staff)
        Post.objects.create(title='둘', content='바다', author=self.staff)
        visitor = Client()
        for query in (f'category={cat.pk}', 'tag=과일', 'q=사과'):
            page = visitor.get(f'/blog/?{query}')
            self.assertContains(page, '>하나<')
            self.assertNotContains(page, '>둘<')
        visitor.get(one.get_absolute_url()), visitor.get(one.get_absolute_url())
        one.refresh_from_db()
        self.assertEqual(one.view_count, 1)

    def test_every_notice_has_detail(self):
        for kind, model in (('normal', NormalNotice), ('archived', ArchivedNotice)):
            notice = model.objects.create(title='공지', content='<p>자세한 내용</p>')
            self.assertContains(Client().get('/notices/'), f'href="/notices/{kind}/{notice.pk}/"')
            self.assertContains(Client().get(f'/notices/{kind}/{notice.pk}/'), '자세한 내용')

    def test_worklog(self):
        project = Project.objects.create(name='P')
        self.client.post('/logs/new/', {'title': '뒷이야기', 'content': '<p>내용</p>', 'kind': 'behind', 'project': project.pk,
                                        'date': '2026-01-02T03:04', 'is_published': 'on'})
        log = Log.objects.get()
        self.assertContains(Client().get('/logs/?kind=behind'), '뒷이야기')
        self.assertNotContains(Client().get('/logs/?kind=log'), log.get_absolute_url())
        self.assertContains(Client().get(f'/projects/{project.pk}/'), '뒷이야기')
        self.assertRedirects(Client().get('/about_crewones_setting/'), '/logs/')


class LayoutTests(Base):
    TILE = {'title': '새 박스', 'link': 'https://example.com/', 'color': '#112233', 'hover_color': '#ff0000', 'glow': 30,
            'content': '', 'width': 'half', 'is_published': 'on'}

    def test_home_tile(self):
        self.assertTrue(self.ajax('/manage/tile/quick/', self.TILE).json()['ok'])
        page = Client().get('/')
        for piece in ('새 박스', '--tile:#112233', '--hover:#ff0000', '--glow:30', 'href="https://example.com/"'):
            self.assertContains(page, piece)
        for bad in ({'link': 'javascript:alert(1)'}, {'color': 'red;x'}, {'glow': 101}, {'link': '//evil.example'}):
            self.assertIn('errors', self.ajax('/manage/tile/quick/', {**self.TILE, **bad}).json()['html'], bad)

    def test_reorder(self):
        items = [CrewMember.objects.create(name=n) for n in '가나다']
        self.ajax('/manage/crew/reorder/', {'ids': [items[2].pk, items[0].pk, items[1].pk]})
        self.assertEqual([c.name for c in Client().get('/about_crewone/').context['crews']], ['다', '가', '나'])
        guest = Client()
        guest.force_login(self.member)
        self.assertEqual(self.ajax('/manage/crew/reorder/', {'ids': [1]}, guest).status_code, 403)

    def test_menu_folder(self):
        page = Page.objects.create(title='내 페이지', is_published=True, show_in_nav=True)
        self.ajax('/manage/menu/add/', {'kind': 'folder', 'label': '모음'})
        folder, item = MenuItem.objects.get(label='모음'), MenuItem.objects.get(page=page)
        self.assertNotContains(Client().get('/'), '모음')  # 빈 폴더는 숨김
        rest = [{'id': i.pk} for i in MenuItem.objects.exclude(pk__in=[folder.pk, item.pk])]
        self.ajax('/manage/menu/save/', {'tree': json.dumps([{'id': folder.pk, 'children': [item.pk]}, *rest])})
        menu = [n for n in Client().get('/').context['site_menu']]
        self.assertEqual((menu[0]['label'], menu[0]['children'][0]['label']), ('모음', '내 페이지'))
        self.assertEqual(self.ajax('/manage/menu/save/', {'tree': '[1]'}).status_code, 400)
        self.ajax(f'/manage/menu/{folder.pk}/', {'action': 'delete'})
        self.assertIn('내 페이지', [n['label'] for n in Client().get('/').context['site_menu']])

    def test_sitemap_picker(self):
        post = Post.objects.create(title='고를 글', content='x', author=self.staff)
        blog = next(n for n in self.client.get('/manage/sitemap/').json()['tree'] if n['title'] == '블로그')
        self.assertIn(post.get_absolute_url(), [c['url'] for c in blog['children']])

    def test_bulk(self):
        posts = [Post.objects.create(title=str(i), content='x', author=self.staff) for i in range(3)]
        ids = [p.pk for p in posts[:2]]
        cat = Category.objects.create(name='분류')
        self.ajax('/manage/post/bulk/', {'ids': ids, 'action': 'set', 'field': 'is_published', 'value': ''})
        self.ajax('/manage/post/bulk/', {'ids': ids, 'action': 'set', 'field': 'category', 'value': cat.pk})
        self.assertEqual(Post.objects.filter(is_published=False, category=cat).count(), 2)
        self.assertEqual(self.ajax('/manage/post/bulk/', {'ids': ids, 'action': 'set', 'field': 'author', 'value': 1}).status_code, 400)
        self.ajax('/manage/post/bulk/', {'ids': ids, 'action': 'delete'})
        self.assertEqual(Post.objects.get(), posts[2])
        notice = NormalNotice.objects.create(title='옮길 공지')
        self.ajax('/manage/notice-normal/bulk/', {'ids': [notice.pk], 'action': 'move', 'value': 'archived'})
        self.assertTrue(ArchivedNotice.objects.filter(title='옮길 공지').exists())

    def test_comments_per_post(self):
        a, b = (Post.objects.create(title=t, content='x', author=self.staff) for t in ('글가', '글나'))
        Comment.objects.create(post=a, author=self.member, content='가댓글')
        Comment.objects.create(post=b, author=self.member, content='나댓글')
        self.assertContains(self.client.get('/manage/comment/'), f'?post={a.pk}')
        page = self.client.get(f'/manage/comment/?post={a.pk}')
        self.assertContains(page, '가댓글')
        self.assertNotContains(page, '나댓글')


class MemberLockTests(Base):
    KEY = 'Second-key-77'

    def setUp(self):
        super().setUp()
        self.client.force_login(self.root)

    def make_password(self):
        return self.client.post('/manage/security/', {'action': 'password', 'login_password': 'pw-Root-1',
                                                      'new_password': self.KEY, 'new_password2': self.KEY})

    def test_everything_is_locked(self):
        self.make_password()
        self.client.post('/manage/lock/')
        for url in ('/manage/members/', f'/manage/members/{self.member.pk}/', '/manage/groups/', '/manage/groups/new/',
                    '/admin/auth/user/', '/admin/auth/group/', f'/admin/auth/user/{self.member.pk}/change/'):
            page = self.client.get(url)
            self.assertEqual(page.status_code, 302, url)
            self.assertIn('/manage/unlock/', page.url)
        self.client.post(f'/manage/members/{self.member.pk}/', {'username': 'hacked'})
        self.assertFalse(User.objects.filter(username='hacked').exists())
        self.client.post('/manage/unlock/', {'code': self.KEY})
        self.assertContains(self.client.get('/manage/members/'), 'member')
        self.client.force_login(self.staff)  # 최고 관리자가 아니면 열 수 없음
        self.assertEqual(self.client.get('/manage/members/').status_code, 403)

    def test_setup_needs_login_password(self):
        self.client.post('/manage/security/', {'action': 'password', 'login_password': '틀림',
                                               'new_password': self.KEY, 'new_password2': self.KEY})
        self.assertFalse(security.get_security(self.root).is_ready)

    def test_otp_once_only(self):
        self.client.get('/manage/security/')
        secret = self.client.session['otp_new']
        now = int(time.time())
        with mock.patch('cms.security.time.time', return_value=now):
            code = security.otp_at(secret, now // 30)
            self.client.post('/manage/security/', {'action': 'otp', 'login_password': 'pw-Root-1', 'code': code})
            self.assertEqual(self.client.get('/manage/members/').status_code, 200)
            self.client.post('/manage/lock/')
            self.assertContains(self.client.post('/manage/unlock/', {'code': code}), '맞지 않습니다')
        with mock.patch('cms.security.time.time', return_value=now + 30):
            self.client.post('/manage/unlock/', {'code': security.otp_at(secret, now // 30 + 1)})
            self.assertEqual(self.client.get('/manage/members/').status_code, 200)

    def test_too_many_failures(self):
        self.make_password()
        self.client.post('/manage/lock/')
        for _ in range(5):
            self.client.post('/manage/unlock/', {'code': '틀림'})
        self.assertContains(self.client.post('/manage/unlock/', {'code': self.KEY}), '잠겼습니다')

    def test_member_edit_and_bulk(self):
        self.make_password()
        self.client.post(f'/manage/members/{self.member.pk}/', {'username': 'member', 'nickname': '새별명', 'is_active': 'on'})
        self.assertEqual(Profile.objects.get(user=self.member).nickname, '새별명')
        self.ajax('/manage/members/bulk/', {'ids': [self.member.pk], 'action': 'set', 'field': 'member', 'value': 'deactivate'})
        self.assertFalse(User.objects.get(pk=self.member.pk).is_active)
        self.assertEqual(self.ajax('/manage/members/bulk/', {'ids': [self.root.pk], 'action': 'delete'}).status_code, 400)

    def test_reset_command(self):
        self.make_password()
        call_command('reset_admin_security', 'root', verbosity=0)
        self.assertFalse(security.get_security(self.root).is_ready)


class HistoryTests(Base):
    def test_update_and_restore(self):
        post = Post.objects.create(title='처음', content='원래', author=self.staff)
        self.client.post(f'/blog/post/{post.pk}/edit/', {'title': '나중', 'content': '<p>바뀜</p>', 'is_published': '1'})
        log = ChangeLog.objects.get(action='update', model='blog.post')
        self.assertEqual((log.user, log.before['title'], log.after['title']), (self.staff, '처음', '나중'))
        self.assertContains(self.client.get(f'/manage/history/{log.pk}/'), '처음')
        self.client.post(f'/manage/history/{log.pk}/', {'fields': ['content']})  # 본문만 되돌림
        post.refresh_from_db()
        self.assertEqual((post.title, post.content, post.is_html), ('나중', '원래', False))

    def test_restore_deleted_with_comments(self):
        post = Post.objects.create(title='글', content='x', author=self.staff)
        Comment.objects.create(post=post, author=self.member, content='댓글')
        self.client.post(f'/manage/post/{post.pk}/delete/')
        batch = ChangeLog.objects.filter(action='delete').values_list('batch', flat=True).distinct().get()
        self.client.post(f'/manage/history/batch/{batch}/restore/')
        self.assertEqual(Post.objects.get(pk=post.pk).comments.get().content, '댓글')

    def test_privacy(self):
        Message.objects.create(sender=self.member, recipient=self.staff, body='비밀 이야기')
        self.member.email = 'secret@x.kr'
        self.member.save()
        self.assertNotIn('비밀 이야기', str(list(ChangeLog.objects.values())))
        self.assertNotIn('pbkdf2', str(list(ChangeLog.objects.values())))
        log = ChangeLog.objects.get(model='auth.user', action='update')
        self.assertNotContains(self.client.get('/manage/history/'), 'auth.user')
        self.assertRedirects(self.client.get(f'/manage/history/{log.pk}/'), '/')
        guest = Client()
        guest.force_login(self.member)
        self.assertEqual(guest.get('/manage/history/').status_code, 403)

    def test_every_tile_change_is_logged(self):
        tile = HomeTile.objects.first()
        self.ajax(f'/manage/tile/{tile.pk}/field/', {'field': 'title', 'value': '바뀐 박스'})
        self.assertEqual(ChangeLog.objects.first().after['title'], '바뀐 박스')


class AccountAndMessageTests(Base):
    def test_nickname(self):
        Profile.objects.update_or_create(user=self.member, defaults={'nickname': '별이'})
        post = Post.objects.create(title='글', content='x', author=self.staff)
        Comment.objects.create(post=post, author=self.member, content='댓글')
        self.assertContains(Client().get(post.get_absolute_url()), '별이')
        for taken in ('별이', 'ROOT'):  # 다른 사람의 별명·아이디는 쓸 수 없음
            page = self.client.post('/accounts/edit/', {'username': 'admin1', 'email': '', 'nickname': taken})
            self.assertContains(page, '이미 다른 회원이 쓰는 이름')

    def test_message_privacy_and_block(self):
        member = Client()
        member.force_login(self.member)
        self.assertEqual(self.ajax(f'/messages/{self.staff.pk}/send/', {'body': '<b>안녕</b>'}, member).status_code, 200)
        self.assertContains(self.client.get('/'), '읽지 않은 메시지 1개')
        self.assertContains(self.client.get(f'/messages/{self.member.pk}/'), '&lt;b&gt;안녕')
        root = Client()
        root.force_login(self.root)
        for url in (f'/messages/{self.member.pk}/', f'/messages/{self.staff.pk}/', '/messages/'):
            self.assertNotContains(root.get(url), '안녕')
        self.client.post(f'/messages/{self.member.pk}/block/')
        self.assertEqual(self.ajax(f'/messages/{self.staff.pk}/send/', {'body': '또'}, member).status_code, 403)
        self.client.post(f'/messages/{self.member.pk}/clear/')
        self.assertNotContains(self.client.get(f'/messages/{self.member.pk}/'), '안녕')
        self.assertContains(member.get(f'/messages/{self.staff.pk}/'), '안녕')
        self.assertEqual(Client().get('/messages/').status_code, 302)

    def test_message_limits(self):
        url = f'/messages/{self.member.pk}/send/'
        self.assertEqual(self.ajax(url, {'body': 'x' * 1001}).status_code, 400)
        for _ in range(20):
            self.ajax(url, {'body': 'x'})
        self.assertEqual(self.ajax(url, {'body': 'x'}).status_code, 429)
