"""기존 기능 유지 확인"""
from django.contrib.auth.models import User
from django.contrib.sites.models import Site
from django.core import mail
from django.test import TestCase, override_settings

from about_crew.models import aboutCrew
from about_crewones.models import CrewMember
from blog.models import Comment, Post
from notice.models import ArchivedNotice, ImportantNotice, NormalNotice
from projects.models import Project


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class LegacyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # SITE_ID 설정이 없어 로그인 화면은 접속 도메인과 같은 Site 행이 필요함
        Site.objects.create(domain='testserver', name='test')
        cls.staff = User.objects.create_user('admin1', 'a@x.kr', 'pw-Admin-1', is_staff=True)
        cls.member = User.objects.create_user('member', 'm@x.kr', 'pw-Member-1')
        cls.post = Post.objects.create(title='첫 글', content='# 제목\n\n- [x] 완료\n- [ ] 할일\n\n~~취소~~', author=cls.staff)
        cls.comment = Comment.objects.create(post=cls.post, author=cls.member, content='댓글내용')
        cls.important = ImportantNotice.objects.create(title='중요공지', content='<p>가나</p>')
        cls.normal = NormalNotice.objects.create(title='일반공지', content='<p>다</p>')
        cls.archived = ArchivedNotice.objects.create(title='옛공지', content='<p>라</p>')
        cls.project = Project.objects.create(name='프로젝트A', description='설명')
        cls.crew = CrewMember.objects.create(name='지세', position='팀장')
        aboutCrew.objects.create(order=1, title='특징하나', content='내용')

    def test_public_pages(self):
        pages = {
            '/': 'IMPERIUM Crew', '/about_crews/': '특징하나', '/about_crewone/': '지세',
            '/blog/': '첫 글', f'/blog/post/{self.post.pk}/': '댓글내용',
            '/projects/': '프로젝트A', f'/projects/{self.project.pk}/': '설명',
            '/notices/': '중요공지', f'/notices/archived/{self.archived.pk}/': '옛공지',
            '/accounts/login/': '로그인', '/accounts/signup/': '회원가입', '/accounts/signup_done/': '이메일',
            '/ads.txt': 'pub-2878829375668478', '/robots.txt': 'Sitemap', '/sitemap.xml': 'https://wltp.kr/notices/',
        }
        for url, text in pages.items():
            with self.subTest(url):
                self.assertContains(self.client.get(url), text)
        for text in ('크루 활동 시작일', '2024-12-27 20:22', '잡다한 모든게임!', '7명', 'discord.com/invite/VEVpENDU96'):
            self.assertContains(self.client.get('/about_crews/'), text)
        for text in ('친한(?) 친구들', '이상한 친구들', '사람마다 잘하는 게 다 다름', '다양한 프로젝트'):
            self.assertContains(self.client.get('/'), text)

    def test_unknown_url_goes_home(self):
        self.assertRedirects(self.client.get('/none/'), '/')

    def test_markdown(self):
        html = self.client.get(f'/blog/post/{self.post.pk}/').content.decode()
        for piece in ('<h1>제목</h1>', '✅', '⬛', '<del>취소</del>'):
            self.assertIn(piece, html)

    def test_staff_urls_blocked(self):
        urls = ['/projects/create/', '/notices/create/', '/about_crewone/add/',
                '/blog/post/new/', f'/projects/{self.project.pk}/edit/', f'/notices/normal/{self.normal.pk}/delete/']
        for login in (None, self.member):
            if login:
                self.client.force_login(login)
            for url in urls:
                with self.subTest(url, login=login):
                    self.assertEqual(self.client.get(url).status_code, 302)
        self.assertEqual(self.client.get(f'/blog/post/{self.post.pk}/edit/').status_code, 403)

    def test_staff_pages_open(self):
        self.client.force_login(self.staff)
        for url in ['/projects/create/', f'/projects/{self.project.pk}/edit/',
                    '/notices/create/', f'/notices/important/{self.important.pk}/edit/', f'/notices/normal/{self.normal.pk}/delete/',
                    '/about_crewone/add/', f'/about_crewone/{self.crew.pk}/edit/', f'/about_crewone/{self.crew.pk}/delete/',
                    '/logs/new/', '/blog/post/new/',
                    f'/blog/post/{self.post.pk}/edit/', f'/blog/post/{self.post.pk}/delete/',
                    f'/blog/post/{self.post.pk}/comment/{self.comment.pk}/reply/',
                    f'/blog/comment/{self.comment.pk}/edit/', f'/blog/comment/{self.comment.pk}/delete/',
                    '/accounts/details', '/accounts/edit/', '/accounts/password_change/',
                    '/accounts/password_change_done/', '/accounts/delete_account']:
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_blog_flow(self):
        self.client.force_login(self.staff)
        self.client.post('/blog/post/new/', {'title': '새글', 'content': '본문'})
        post = Post.objects.get(title='새글')
        self.assertEqual(post.author, self.staff)
        self.client.post(f'/blog/post/{post.pk}/edit/', {'title': '새글', 'content': '고친 본문'})
        self.assertContains(self.client.get(f'/blog/post/{post.pk}/'), '고친 본문')
        self.client.post(f'/blog/post/{post.pk}/delete/')
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())

    def test_comment_flow(self):
        self.client.force_login(self.member)
        self.client.post(f'/blog/post/{self.post.pk}/comment/', {'content': '새댓글'})
        self.client.post(f'/blog/post/{self.post.pk}/comment/{self.comment.pk}/reply/', {'content': '답글임'})
        self.assertEqual(Comment.objects.get(content='답글임').parent, self.comment)
        page = self.client.get(f'/blog/post/{self.post.pk}/')
        self.assertContains(page, '새댓글')
        self.assertContains(page, '답글임', count=1)
        self.client.post(f'/blog/comment/{self.comment.pk}/edit/', {'content': '고친댓글'})
        self.assertContains(self.client.get(f'/blog/post/{self.post.pk}/'), '고친댓글')
        self.client.post(f'/blog/comment/{self.comment.pk}/delete/')
        self.assertFalse(Comment.objects.filter(content='답글임').exists())

    def test_like(self):
        self.client.force_login(self.member)
        url = f'/blog/post/{self.post.pk}/like/'
        head = {'HTTP_X_REQUESTED_WITH': 'XMLHttpRequest'}
        self.assertEqual(self.client.post(url, **head).json(), {'liked': True, 'total_likes': 1})
        self.assertEqual(self.client.post(url, **head).json(), {'liked': False, 'total_likes': 0})

    def test_crud(self):
        self.client.force_login(self.staff)
        self.client.post('/projects/create/', {'name': 'P2', 'status': '완료', 'is_published': 'on'})
        self.client.post('/about_crewone/add/', {'name': '팀원2', 'is_published': 'on'})
        self.client.post('/notices/create/', {'notice_type': 'important', 'title': '공2', 'content': '<p>x</p>', 'is_published': 'on'})
        for url, text in {'/projects/': 'P2', '/about_crewone/': '팀원2', '/notices/': '공2'}.items():
            self.assertContains(self.client.get(url), text)
        self.client.post(f'/projects/{self.project.pk}/delete/')
        self.assertNotContains(self.client.get('/projects/'), '프로젝트A')

    def test_notice_move(self):
        self.client.force_login(self.staff)
        self.client.post(f'/notices/normal/{self.normal.pk}/edit/',
                         {'title': '옮김', 'content': '', 'notice_type': 'archived'})
        self.assertFalse(NormalNotice.objects.exists())
        self.assertTrue(ArchivedNotice.objects.filter(title='옮김').exists())

    def test_signup_and_activate(self):
        data = {'username': 'newbie', 'email': 'n@x.kr', 'password1': 'Zx-93kd-aa', 'password2': 'Zx-93kd-aa'}
        self.assertContains(self.client.post('/accounts/signup/', data), '완료되었습니다')
        self.assertFalse(User.objects.get(username='newbie').is_active)
        link = mail.outbox[0].body.split('href="https://wltp.kr')[1].split('"')[0]
        self.assertRedirects(self.client.get(link), '/')
        self.assertTrue(User.objects.get(username='newbie').is_active)

    def test_account(self):
        self.assertRedirects(self.client.post('/accounts/login/', {'username': 'member', 'password': 'pw-Member-1'}), '/')
        self.client.post('/accounts/edit/', {'username': 'member', 'email': 'z@x.kr', 'nickname': '별명이', 'status': '게임 중'})
        self.assertContains(self.client.get('/accounts/details'), '별명이')
        self.client.post('/accounts/delete_account', {'password': 'wrong'})
        self.assertTrue(User.objects.filter(pk=self.member.pk).exists())
        self.client.post('/accounts/delete_account', {'password': 'pw-Member-1'})
        self.assertFalse(User.objects.filter(pk=self.member.pk).exists())

    def test_django_admin(self):
        self.client.force_login(User.objects.create_superuser('root', '', 'pw-Root-1'))
        for url in ('/admin/', '/admin/blog/post/add/', '/admin/notice/normalnotice/', '/admin/about_crewones/crewmember/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)
