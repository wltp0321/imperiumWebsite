from django.db import models
from django.urls import reverse
from django.utils import timezone

from cms.richtext import RichContent


class Notice(RichContent, models.Model):
    """공지 세 종류가 같이 쓰는 내용. 종류마다 테이블이 따로 있음"""
    KIND = ''
    is_html = True  # 공지 본문은 항상 편집기 글

    title = models.CharField('제목', max_length=200, null=True, blank=True)
    content = models.TextField('본문', blank=True, default='')
    is_published = models.BooleanField('공개', default=True)
    created_at = models.DateTimeField('작성일', default=timezone.now, null=True, blank=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

    def __str__(self):
        return self.title or '제목 없음'

    def get_absolute_url(self):
        return reverse('notice:detail', args=[self.KIND, self.pk])

    def move_to(self, model):
        """다른 종류의 공지로 옮김 (작성일과 공개 상태 유지)"""
        moved = model.objects.create(
            title=self.title, content=self.content, is_published=self.is_published, created_at=self.created_at)
        self.delete()
        return moved


class ImportantNotice(Notice):
    KIND = 'important'

    class Meta(Notice.Meta):
        verbose_name = verbose_name_plural = '중요 공지'


class NormalNotice(Notice):
    KIND = 'normal'

    class Meta(Notice.Meta):
        verbose_name = verbose_name_plural = '일반 공지'


class ArchivedNotice(Notice):
    KIND = 'archived'

    class Meta(Notice.Meta):
        verbose_name = verbose_name_plural = '아카이브 공지'
