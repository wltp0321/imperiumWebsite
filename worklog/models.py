from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from cms.richtext import RichContent


class Log(RichContent, models.Model):
    KINDS = [('log', '작업 로그'), ('behind', '비하인드')]
    title = models.CharField('제목', max_length=200)
    kind = models.CharField('종류', max_length=10, choices=KINDS, default='log')
    project = models.ForeignKey('projects.Project', null=True, blank=True, on_delete=models.SET_NULL,
                                related_name='logs', verbose_name='관련 프로젝트')
    content = models.TextField('본문')
    is_html = models.BooleanField(default=True, editable=False)
    cover = models.CharField('대표 이미지', max_length=500, blank=True)
    date = models.DateTimeField('날짜', default=timezone.now)
    is_published = models.BooleanField('공개', default=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='작성자')

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = verbose_name_plural = '작업 로그'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('worklog:detail', args=[self.pk])
