from django.conf import settings
from django.db import models
from django.db.models import Q


class MessageQuerySet(models.QuerySet):
    def between(self, me, other):
        """두 사람의 대화 중 내가 지우지 않은 메시지"""
        return self.filter(Q(sender=me, recipient=other, hidden_by_sender=False) |
                           Q(sender=other, recipient=me, hidden_by_recipient=False))

    def mine(self, me):
        return self.filter(Q(sender=me, hidden_by_sender=False) | Q(recipient=me, hidden_by_recipient=False))


class Message(models.Model):
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_messages')
    body = models.TextField('내용', max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    # 대화방을 지워도 상대방 화면에는 남음
    hidden_by_sender = models.BooleanField(default=False)
    hidden_by_recipient = models.BooleanField(default=False)

    objects = MessageQuerySet.as_manager()

    class Meta:
        ordering = ['id']
        indexes = [models.Index(fields=['recipient', 'read_at']), models.Index(fields=['sender', 'recipient'])]


class Block(models.Model):
    """메시지 차단"""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='dm_blocks')
    target = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='dm_blocked_by')

    class Meta:
        constraints = [models.UniqueConstraint(fields=['owner', 'target'], name='dm_block_once')]
