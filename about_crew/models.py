# models.py
from django.db import models

class aboutCrew(models.Model):
    order = models.PositiveIntegerField("순서", default=0)
    emoji = models.TextField("이모지", default='😀')
    title = models.TextField("제목", null=True, blank=True)
    content = models.TextField("내용", null=True, blank=True)

    class Meta:
        ordering = ['order']  # 순서대로 정렬
        verbose_name = verbose_name_plural = '크루 소개 특징'

    def __str__(self):
        return f"{self.title}. {(self.content or '')[:20]}"
