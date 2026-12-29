from django.http import HttpResponse
from blog.models import Post
from cms.models import Page
from worklog.models import Log

def Ads(request):
    return HttpResponse("google.com, pub-2878829375668478, DIRECT, f08c47fec0942fa0", content_type='text/plain')

def robots(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /manage/",
        "Disallow: /messages/",
        "User-agent: Yeti",
        "Allow: /",
        "Sitemap: https://wltp.kr/sitemap.xml"
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")

def sitemap(request):
    base = 'https://wltp.kr'
    paths = ['/', '/blog/', '/logs/', '/projects/', '/notices/', '/accounts/login/', '/accounts/signup/']
    # 관리 화면에서 추가한 공개 페이지도 자동으로 포함
    paths += [page.get_absolute_url() for page in Page.objects.filter(is_published=True)]
    paths += [post.get_absolute_url() for post in Post.objects.filter(is_published=True)]
    paths += [log.get_absolute_url() for log in Log.objects.filter(is_published=True)]
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        *[f'  <url><loc>{base}{path}</loc></url>' for path in paths],
        '</urlset>'
    ]
    return HttpResponse("\n".join(lines), content_type="application/xml")
