"""새 관리 기능 확인"""
import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from PIL import Image

from about_crew.models import aboutCrew
from blog.models import Comment, Post
from cms.models import Block, Entry, Page, SiteText
from cms.registry import SECTIONS
from cms.rendering import plain_excerpt
from notice.models import ImportantNotice, NormalNotice
from projects.models import Project

AJAX = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA)
class CmsTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        Site.objects.create(domain='testserver', name='test')  # 로그인 화면에 필요
        self.staff = User.objects.create_user('admin1', '', 'pw-Admin-1', is_staff=True)
        self.member = User.objects.create_user('member', '', 'pw-Member-1')
        self.client.force_login(self.staff)

    def save(self, key, obj, field, value, client=None):
        return (client or self.client).post(f'/manage/{key}/{obj.pk}/field/', {'field': field, 'value': value}, **AJAX)

    # --- 권한 ---
    def test_permissions(self):
        text = SiteText.objects.get(key='home_title')
        anon, member = Client(), Client()
        member.force_login(self.member)
        self.assertRedirects(anon.get('/manage/'), '/accounts/login/?next=/manage/')
        self.assertEqual(member.get('/manage/').status_code, 403)
        self.assertEqual(self.save('text', text, 'value', '해킹', anon).status_code, 401)
        self.assertEqual(self.save('text', text, 'value', '해킹', member).status_code, 403)
        for path in ('/manage/post/', '/manage/page/new/', '/manage/upload/', f'/manage/text/{text.pk}/'):
            self.assertEqual(anon.get(path).status_code, 302, path)
            self.assertEqual(member.get(path).status_code, 403, path)
        self.assertNotContains(anon.get('/'), 'data-edit')
        self.assertNotContains(member.get('/'), 'data-edit')

    def test_csrf_required(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.staff)
        self.assertEqual(self.save('text', SiteText.objects.first(), 'value', 'x', strict).status_code, 403)

    def test_login_returns_to_studio(self):
        page = Client().get('/accounts/login/?next=/manage/')
        self.assertContains(page, 'name="next" value="/manage/"')

    # --- 즉시 반영 ---
    def test_text_change_is_immediate(self):
        visitor = Client()
        visitor.get('/')
        self.assertEqual(self.save('text', SiteText.objects.get(key='home_title'), 'value', '새 제목').status_code, 200)
        self.assertContains(visitor.get('/'), '새 제목')
        self.save('block', Block.objects.get(title='크루 인원'), 'text', '9명')
        self.assertContains(visitor.get('/about_crews/'), '9명')

    def test_value_is_escaped(self):
        self.save('text', SiteText.objects.get(key='home_title'), 'value', '<script>x</script>')
        self.assertNotContains(self.client.get('/'), '<script>x</script>')

    def test_field_validation(self):
        post = Post.objects.create(title='글', content='본문', author=self.staff)
        self.assertEqual(self.save('post', post, 'title', '').status_code, 400)
        self.assertEqual(self.save('post', post, 'author', self.member.pk).status_code, 400)
        post.refresh_from_db()
        self.assertEqual((post.title, post.author), ('글', self.staff))

    # --- 모든 관리 화면 ---
    def test_every_section(self):
        page = Page.objects.create(title='페이지')
        Entry.objects.create(page=page, title='항목')
        Post.objects.create(title='글', content='본문', author=self.staff)
        self.assertEqual(self.client.get('/manage/').status_code, 200)
        for key, section in SECTIONS.items():
            with self.subTest(key):
                self.assertEqual(self.client.get(f'/manage/{key}/?q=가').status_code, 200)
                self.assertEqual(self.client.get(f'/manage/{key}/').status_code, 200)
                if section.can_create:
                    self.assertEqual(self.client.get(section.get_create_url()).status_code, 200)
                obj = section.queryset().first()
                if obj:
                    self.assertEqual(self.client.get(section.get_edit_url(obj)).status_code, 200)

    # --- 새 페이지 ---
    def test_new_page_and_entry(self):
        visitor = Client()
        self.client.post('/manage/page/new/', {'title': '포트폴리오', 'template': 'gallery', 'order': 0,
                                              'show_in_nav': 'on', 'is_published': 'on'})
        page = Page.objects.get()
        self.assertEqual(page.slug, '포트폴리오')
        self.assertContains(visitor.get('/'), page.get_absolute_url())
        self.assertContains(visitor.get('/sitemap.xml'), page.get_absolute_url())
        self.client.post('/manage/entry/new/', {'page': page.pk, 'title': '작품1', 'content': '<p><strong>굵게</strong></p>',
                                               'date': '2026-01-02T03:04', 'order': 0, 'is_published': 'on'})
        entry = Entry.objects.get()
        self.assertContains(visitor.get(page.get_absolute_url()), '작품1')
        self.assertContains(visitor.get(entry.get_absolute_url()), '<strong>굵게</strong>')
        # 비공개로 바꾸면 방문자는 볼 수 없고 관리자는 볼 수 있음
        self.save('entry', entry, 'is_published', '')
        self.assertNotContains(visitor.get(page.get_absolute_url()), '작품1')
        self.assertRedirects(visitor.get(entry.get_absolute_url()), '/')
        self.assertContains(self.client.get(entry.get_absolute_url()), '비공개')
        self.save('page', page, 'is_published', '')
        self.assertRedirects(visitor.get(page.get_absolute_url()), '/')
        self.assertNotContains(visitor.get('/'), page.get_absolute_url())

    def test_page_templates_and_slug(self):
        for template in ('article', 'board', 'gallery', '없는유형'):
            page = Page.objects.create(title='같은 이름', template=template, content='본문')
            self.assertContains(self.client.get(page.get_absolute_url()), '본문')
        self.assertEqual(Page.objects.values('slug').distinct().count(), 4)

    def test_delete_shows_related(self):
        post = Post.objects.create(title='글', content='본문', author=self.staff)
        Comment.objects.create(post=post, author=self.member, content='댓글')
        self.assertContains(self.client.get(f'/manage/post/{post.pk}/delete/'), '댓글 1개')
        self.assertTrue(Post.objects.exists())
        self.client.post(f'/manage/post/{post.pk}/delete/')
        self.assertFalse(Post.objects.exists())

    def test_next_blocks_external(self):
        page = Page.objects.create(title='a')
        data = {'title': 'a', 'template': 'article', 'order': 0, 'slug': 'a', 'next': 'https://evil.example/'}
        self.assertRedirects(self.client.post(f'/manage/page/{page.pk}/', data), '/pages/a/')

    # --- 편집기 ---
    def test_editor_is_attached(self):
        post = Post.objects.create(title='글', content='본문', author=self.staff)
        for url in ('/blog/post/new/', f'/blog/post/{post.pk}/edit/', '/manage/page/new/', '/manage/entry/new/',
                    '/logs/new/', '/notices/create/'):
            page = self.client.get(url)
            self.assertContains(page, 'data-writer', count=1, msg_prefix=url)
            self.assertContains(page, 'site/writer.js', msg_prefix=url)

    def test_upload(self):
        buf = io.BytesIO()
        Image.new('RGB', (4, 4)).save(buf, 'PNG')
        url = self.client.post('/manage/upload/', {'image': SimpleUploadedFile('a.html', buf.getvalue())}, **AJAX).json()['url']
        self.assertRegex(url, r'^/media/uploads/\d{4}/\d\d/[0-9a-f]{32}\.png$')
        fake = SimpleUploadedFile('a.png', b'<script>alert(1)</script>', 'image/png')
        self.assertEqual(self.client.post('/manage/upload/', {'image': fake}, **AJAX).status_code, 400)

    def test_excerpt(self):
        self.assertEqual(plain_excerpt('# 제목\n\n**굵은** [링크](http://a) ![그림](/a.png)\n- 항목'), '제목 굵은 링크 항목')

    # --- 함께 고친 오류 ---
    def test_fixes(self):
        project = Project.objects.create(name='지울 것')
        self.assertContains(self.client.get(f'/projects/{project.pk}/delete/'), '지울 것')
        self.assertContains(self.client.get('/accounts/activate/x/y/'), '활성화하지 못했습니다')
        done = self.client.post('/accounts/password_change/', {
            'old_password': 'pw-Admin-1', 'new_password1': 'Qw-82nd-zz', 'new_password2': 'Qw-82nd-zz'})
        self.assertRedirects(done, '/accounts/password_change_done/')
        notice = NormalNotice.objects.create(title='공지', created_at='2025-01-01T00:00:00Z')
        self.client.post(f'/notices/normal/{notice.pk}/edit/', {'title': '공지', 'notice_type': 'important'})
        self.assertEqual(ImportantNotice.objects.get().created_at.year, 2025)

    # --- 화면에서 바로 추가·수정·이동·삭제 ---
    def titles(self, url='/', name='features'):
        return [b.title for b in Client().get(url).context[name]]

    def test_quick_block(self):
        add = '/manage/block/quick/?group=home_feature'
        self.assertIn('name="title"', self.client.get(add, **AJAX).json()['html'])
        self.assertIn('errors', self.client.post(add, {'emoji': '🔥', 'title': ''}, **AJAX).json()['html'])
        self.assertTrue(self.client.post(add, {'emoji': '🔥', 'title': '새 특징', 'text': '내용'}, **AJAX).json()['ok'])
        self.assertEqual(self.titles()[-1], '새 특징')
        self.assertNotIn('새 특징', self.titles('/about_crews/', 'crew_info'))
        block = Block.objects.get(title='새 특징')
        self.client.post(f'/manage/block/{block.pk}/quick/', {'emoji': '⚡', 'title': '고친 특징', 'text': 'x',
                                                                'url': 'https://example.com/a'}, **AJAX)
        self.assertContains(Client().get('/'), 'href="https://example.com/a"')
        self.assertEqual(self.client.post(f'/manage/block/{block.pk}/delete/', **AJAX).json(), {'ok': True})
        self.assertNotIn('고친 특징', self.titles())
        self.assertEqual(self.client.get('/manage/block/quick/?group=x', **AJAX).status_code, 400)

    def test_quick_feature(self):
        for title in ('가', '나'):  # 내용이 비어도 추가되고 기존 관리자 화면이 깨지지 않아야 함
            self.assertTrue(self.client.post('/manage/feature/quick/', {'emoji': '😀', 'title': title}, **AJAX).json()['ok'])
        second = aboutCrew.objects.get(title='나')
        str(second)
        self.client.post('/manage/feature/reorder/', {'ids': [second.pk, aboutCrew.objects.get(title='가').pk]}, **AJAX)
        self.assertEqual(self.titles('/about_crews/', 'about_crew'), ['나', '가'])

    def test_quick_permissions(self):
        block, member = Block.objects.first(), Client()
        member.force_login(self.member)
        for path in ('/manage/block/quick/?group=home_feature', f'/manage/block/{block.pk}/quick/',
                     '/manage/block/reorder/', f'/manage/block/{block.pk}/delete/'):
            self.assertEqual(Client().post(path, {'title': 'x'}, **AJAX).status_code, 401, path)
            self.assertEqual(member.post(path, {'title': 'x'}, **AJAX).status_code, 403, path)
        for url in ('/', '/about_crews/'):
            self.assertNotContains(member.get(url), 'data-quick')
            self.assertContains(self.client.get(url), 'data-quick')

    def test_empty_list_can_be_filled(self):
        Block.objects.all().delete()
        self.assertContains(self.client.get('/'), '특징 추가')
        self.assertNotContains(Client().get('/'), 'data-list="home_feature"')
