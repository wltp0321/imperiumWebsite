from django.db import models

class CrewMember(models.Model):
    name = models.CharField("이름", max_length=50)
    position = models.CharField("역할", max_length=50, blank=True)
    description = models.TextField("소개", blank=True)
    image = models.ImageField("프로필 이미지", upload_to="crew_images/", blank=True, null=True)
    is_published = models.BooleanField("공개", default=True)
    order = models.IntegerField("정렬 순서", default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = verbose_name_plural = '팀원'

    def save(self, *args, **kwargs):
        if not self.pk and not self.order:  # 새 팀원은 맨 뒤에
            last = CrewMember.objects.aggregate(n=models.Max('order'))['n']
            self.order = 0 if last is None else last + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
