from django import forms

from cms.forms import WriterForm


def notice_form(notice_model):
    """공지 종류별 글쓰기 폼. 종류를 바꾸면 저장할 때 옮겨짐"""
    from .views import NOTICE_MODELS

    class NoticeForm(WriterForm):
        title = forms.CharField(label='제목', max_length=200)
        content = forms.CharField(label='본문', required=False)
        notice_type = forms.ChoiceField(label='공지 종류', choices=[(k, label) for k, (label, _) in NOTICE_MODELS.items()])
        field_order = ['title', 'content', 'notice_type', 'is_published']

        class Meta:
            model = notice_model
            fields = ['title', 'content', 'is_published']

    return NoticeForm
