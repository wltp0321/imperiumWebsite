from django import forms

from cms.forms import WriterForm

from .models import Category, Comment, Post


class PostForm(WriterForm):
    new_category = forms.CharField(label='새 카테고리', max_length=40, required=False,
                                   help_text='적으면 카테고리를 만들어 이 글에 지정합니다.')
    is_published = forms.TypedChoiceField(
        label='공개 설정', choices=[('1', '전체 공개'), ('0', '비공개')], coerce=lambda v: v == '1',
        widget=forms.RadioSelect, required=False, empty_value=True)

    field_order = ['title', 'content', 'cover', 'category', 'new_category', 'tags', 'is_published']

    class Meta:
        model = Post
        fields = ['title', 'content', 'cover', 'category', 'tags', 'is_published']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = '카테고리 없음'
        self.initial['is_published'] = '1' if self.instance.is_published else '0'

    def clean_tags(self):
        tags = [t.strip().lstrip('#') for t in self.cleaned_data['tags'].split(',')]
        return ','.join(dict.fromkeys(t for t in tags if t))

    def save(self, commit=True):
        name = self.cleaned_data.get('new_category', '').strip()
        if name:
            self.instance.category = Category.objects.filter(name=name).first() or Category.objects.create(
                name=name, order=Category.objects.count())
        return super().save(commit)


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {'content': forms.Textarea(attrs={'rows': 4})}
