from django.db import models
from django.urls import reverse

STATUS_CHOICES = [
    ('진행중', '진행중'),
    ('완료', '완료'),
    ('중지', '중지'),
]

class Project(models.Model):
    name = models.CharField("프로젝트명", max_length=200)
    description = models.TextField("설명", blank=True, null=True)
    status = models.CharField("상태", max_length=10, choices=STATUS_CHOICES, default='진행중')
    github_repo = models.CharField("GitHub Repo (owner/repo)", max_length=200, blank=True, null=True)
    detail_url = models.URLField("외부 링크", blank=True, null=True)
    is_published = models.BooleanField('공개', default=True)
    order = models.IntegerField('순서', default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = verbose_name_plural = '프로젝트'

    def save(self, *args, **kwargs):
        if not self.pk and not self.order:  # 새 프로젝트는 맨 앞에
            first = Project.objects.aggregate(n=models.Min('order'))['n']
            self.order = 0 if first is None else first - 1
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('projects:detail', args=[self.pk])

    def __str__(self):
        return self.name
