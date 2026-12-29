from cms.forms import WriterForm

from .models import Log


class LogForm(WriterForm):
    class Meta:
        model = Log
        fields = ['title', 'content', 'cover', 'kind', 'project', 'date', 'is_published']
