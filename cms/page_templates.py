"""새 페이지에서 고를 수 있는 템플릿 목록.

새 유형을 추가하려면
1) templates/cms/pages/ 에 HTML 파일을 만들고
2) 아래 PAGE_TEMPLATES 에 한 항목을 추가하면 끝입니다. (마이그레이션 불필요)
"""

PAGE_TEMPLATES = {
    'article': {
        'label': '문서형: 본문 하나로 된 소개·안내 페이지',
        'file': 'cms/pages/article.html',
        'has_entries': False,
    },
    'board': {
        'label': '글 목록형: 글을 계속 올리는 새 블로그·일지',
        'file': 'cms/pages/board.html',
        'has_entries': True,
    },
    'gallery': {
        'label': '갤러리형: 이미지 카드로 보여주는 포트폴리오',
        'file': 'cms/pages/gallery.html',
        'has_entries': True,
    },
}

DEFAULT_TEMPLATE = 'article'


def template_choices():
    return [(key, conf['label']) for key, conf in PAGE_TEMPLATES.items()]


def get_template(key):
    # 삭제된 템플릿 키가 DB에 남아 있어도 페이지가 깨지지 않도록 기본값으로 대체
    return PAGE_TEMPLATES.get(key, PAGE_TEMPLATES[DEFAULT_TEMPLATE])
