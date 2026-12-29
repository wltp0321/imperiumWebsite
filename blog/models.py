from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse
from markdownx.models import MarkdownxField

from cms.richtext import RichContent


class Category(models.Model):
    name = models.CharField('이름', max_length=40, unique=True)
    order = models.IntegerField('순서', default=0)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = verbose_name_plural = '블로그 카테고리'

    def __str__(self):
        return self.name


class Post(RichContent, models.Model):
    title = models.CharField('제목', max_length=200)
    # 예전 글은 마크다운(is_html=False), 새 편집기로 쓴 글은 HTML
    content = MarkdownxField('본문')
    is_html = models.BooleanField(default=False, editable=False)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name='posts', verbose_name='카테고리')
    tags = models.CharField('태그', max_length=200, blank=True, help_text='쉼표로 구분합니다.')
    cover = models.CharField('대표 이미지', max_length=500, blank=True)
    is_published = models.BooleanField('공개', default=True)
    view_count = models.PositiveIntegerField('조회수', default=0, editable=False)
    created_at = models.DateTimeField('작성일', auto_now_add=True)
    updated_at = models.DateTimeField('수정일', auto_now=True)
    author = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, verbose_name='작성자')
    likes = models.ManyToManyField(User, related_name='liked_posts', blank=True)

    def total_likes(self):
        return self.likes.count()

    def tag_list(self):
        return [t for t in self.tags.split(',') if t]

    def get_absolute_url(self):
        return reverse('blog:post_detail', args=[self.pk])

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments", verbose_name='글')
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='작성자')
    content = models.TextField('내용')
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, related_name='replies', verbose_name='원댓글')
    created_at = models.DateTimeField('작성일', auto_now_add=True)
    updated_at = models.DateTimeField('수정일', auto_now=True)

    def is_reply(self):
        return self.parent is not None

    def __str__(self):
        return f"{self.author} - {self.content[:20]}"
