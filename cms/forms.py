from django import forms

from .rendering import render_markdown
from .richtext import clean_html, is_blank, safe_url

DATETIME_FORMAT = '%Y-%m-%dT%H:%M'


def _formfield(db_field, **kwargs):
    """날짜는 브라우저 기본 달력 입력을 사용"""
    form_field = db_field.formfield(**kwargs)
    if isinstance(form_field, forms.DateTimeField):
        form_field.widget = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format=DATETIME_FORMAT)
        form_field.input_formats = [DATETIME_FORMAT, *form_field.input_formats]
    return form_field


class RichModelForm(forms.ModelForm):
    """본문(content)이 편집기 글인 모델의 공통 처리. 다른 모델에는 영향을 주지 않음"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_rich = 'content' in self.fields and hasattr(self._meta.model, 'is_html')
        if self.is_rich:
            self.fields['content'].widget = forms.Textarea(attrs={'data-writer': '', 'rows': 18})
            # 예전 마크다운 글을 열면 같은 모양의 편집기 글로 바꿔서 보여 줌
            if self.instance.pk and not self.instance.is_html:
                self.initial['content'] = render_markdown(self.instance.content)

    def clean_content(self):
        value = self.cleaned_data.get('content')
        if not self.is_rich:
            return value
        value = clean_html(value)
        if is_blank(value):
            if self.fields['content'].required:
                raise forms.ValidationError('본문을 입력해 주세요.')
            return ''
        return value

    def clean_cover(self):
        return safe_url(self.cleaned_data.get('cover'), image=True)

    def save(self, commit=True):
        if self.is_rich:
            self.instance.is_html = True
        return super().save(commit)


class WriterForm(RichModelForm):
    """글쓰기 전용 화면(cms/writer.html)의 폼"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'cover' in self.fields:
            self.fields['cover'].widget = forms.HiddenInput(attrs={'data-cover': ''})
        if 'date' in self.fields:
            self.fields['date'].widget = forms.DateTimeInput(attrs={'type': 'datetime-local'}, format=DATETIME_FORMAT)
            self.fields['date'].input_formats = [DATETIME_FORMAT, *self.fields['date'].input_formats]


def build_form(section, fields):
    """registry 설정으로 ModelForm 클래스를 생성"""
    # 위젯은 폼마다 새로 만들어 설정이 섞이지 않게 함
    widgets = {name: make() for name, make in section.widgets.items() if name in fields}
    return forms.modelform_factory(
        section.model, form=RichModelForm, fields=fields, widgets=widgets, labels=section.labels,
        formfield_callback=_formfield)
