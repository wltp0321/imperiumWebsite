from django.contrib import admin

from .models import ArchivedNotice, ImportantNotice, NormalNotice

TARGETS = {'중요 공지로 옮기기': ImportantNotice, '일반 공지로 옮기기': NormalNotice, '아카이브로 옮기기': ArchivedNotice}


def _move_action(label, target):
    @admin.action(description=label)
    def move(modeladmin, request, queryset):
        for notice in queryset:
            notice.move_to(target)
    move.__name__ = f'move_to_{target.KIND}'
    return move


@admin.register(ImportantNotice, NormalNotice, ArchivedNotice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'is_published', 'created_at')
    search_fields = ('id', 'title', 'content')

    def get_actions(self, request):
        actions = super().get_actions(request)
        for label, target in TARGETS.items():
            if target is not self.model:
                move = _move_action(label, target)
                actions[move.__name__] = (move, move.__name__, label)
        return actions
