"""글 편집기(writer.js)가 만든 HTML을 다루는 도구.

저장 전에 clean_html 로 허용한 태그·속성만 남기므로, 다른 사이트에서 복사해 온
글에 스크립트가 섞여 있어도 사이트에 들어오지 않습니다.
"""
import html
import re
from html.parser import HTMLParser

from .rendering import plain_excerpt, render_markdown

VOID = {'br', 'hr', 'img'}
ALLOWED = {
    'p', 'div', 'br', 'b', 'strong', 'i', 'em', 'u', 's', 'del', 'sub', 'sup', 'span', 'a', 'h1', 'h2', 'h3', 'h4',
    'ul', 'ol', 'li', 'blockquote', 'pre', 'code', 'hr', 'img', 'figure', 'figcaption',
    'table', 'thead', 'tbody', 'tr', 'th', 'td',
}
# 태그뿐 아니라 안의 내용까지 버릴 것
DROP = {'script', 'style', 'template', 'svg', 'math', 'noscript', 'title', 'head', 'object', 'textarea', 'select', 'button'}
CLASSES = {'img', 'img-s', 'img-l', 'left', 'center', 'right', 'q2', 'video', 'codehilite', 'short'}
YOUTUBE = re.compile(r'^https://www\.youtube(?:-nocookie)?\.com/embed/([\w-]{11})(?:[?].*)?$')
COLOR = r'(#[0-9a-f]{3,8}|rgba?\([\d\s.,%/]+\)|[a-z]{3,20})'
STYLES = {
    'color': re.compile(COLOR + '$'), 'background-color': re.compile(COLOR + '$'),
    'font-size': re.compile(r'([1-5]\d|60)px$'),
    'text-align': re.compile(r'(left|center|right|justify)$'),
    'font-weight': re.compile(r'(bold|normal|[1-9]00)$'), 'font-style': re.compile(r'(italic|normal)$'),
    'text-decoration': re.compile(r'(underline|line-through|none)$'),
    'text-decoration-line': re.compile(r'(underline|line-through|none)$'),
}


def safe_url(url, image=False):
    url = re.sub(r'[\x00-\x20\x7f]+', '', url or '')
    pattern = r'(https?://|/(?![/\\]))' if image else r'(https?://|mailto:|/(?![/\\])|#)'
    return url if re.match(pattern, url, re.I) else ''


def _clean_style(style):
    kept = []
    for rule in (style or '').split(';'):
        name, _, value = rule.partition(':')
        name, value = name.strip().lower(), value.strip().lower()
        if name in STYLES and STYLES[name].match(value):
            kept.append(f'{name}: {value}')
    return '; '.join(kept)


class _Cleaner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack, self.dropping = [], [], []

    def handle_starttag(self, tag, attrs):
        if self.dropping:
            if tag in DROP:
                self.dropping.append(tag)
            return
        if tag in DROP:
            self.dropping.append(tag)
            return
        attrs = {k: v or '' for k, v in attrs}
        if tag == 'iframe':  # 유튜브 동영상만 허용하고, 태그는 직접 다시 만듦
            m = YOUTUBE.match(attrs.get('src', ''))
            if m:
                self.out.append(f'<iframe src="https://www.youtube-nocookie.com/embed/{m[1]}" title="동영상" loading="lazy" '
                                'allow="encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>')
            return
        if tag == 'font':
            tag, attrs = 'span', {'style': f'color: {attrs.get("color", "")}'}
        if tag not in ALLOWED:
            return
        keep = {}
        if tag == 'a':
            url = safe_url(attrs.get('href'))
            if url:
                keep['href'] = url
                if url.lower().startswith('http'):
                    keep.update(target='_blank', rel='noopener noreferrer')
        if tag == 'img':
            url = safe_url(attrs.get('src'), image=True)
            if not url:
                return
            keep.update(src=url, alt=attrs.get('alt', '')[:300], loading='lazy')
        if tag in ('td', 'th'):
            for name in ('colspan', 'rowspan'):
                if re.fullmatch(r'[1-9]\d?', attrs.get(name, '')):
                    keep[name] = attrs[name]
        style = _clean_style(attrs.get('style'))
        if style:
            keep['style'] = style
        # 코드 색칠용 span 클래스는 k, s1 처럼 짧은 이름만 허용
        names = [c for c in attrs.get('class', '').split()
                 if c in CLASSES or (tag == 'span' and re.fullmatch(r'[a-z][a-z0-9]?', c))]
        if names:
            keep['class'] = ' '.join(names)
        self.out.append('<' + tag + ''.join(f' {k}="{html.escape(v)}"' for k, v in keep.items()) + '>')
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        tag = 'span' if tag == 'font' else tag
        if tag in self.stack:  # 안 닫힌 태그는 순서대로 닫아 화면이 깨지지 않게 함
            while True:
                top = self.stack.pop()
                self.out.append(f'</{top}>')
                if top == tag:
                    break

    def handle_data(self, data):
        if not self.dropping:
            self.out.append(html.escape(data, quote=False))

    def result(self):
        self.close()
        while self.stack:
            self.out.append(f'</{self.stack.pop()}>')
        return ''.join(self.out)


def clean_html(text):
    cleaner = _Cleaner()
    cleaner.feed((text or '').replace('\x00', ''))
    return cleaner.result().strip()


def html_to_text(text):
    text = re.sub(r'<(br|/p|/div|/li|/h\d|/td|/th|/blockquote|/figcaption|/pre)\b[^>]*>', ' ', text or '')
    text = html.unescape(re.sub(r'<[^>]*>', '', text))
    return re.sub(r'\s+', ' ', text.replace('\u200b', '')).strip()


def is_blank(text):
    """글자도 이미지·동영상도 없는 글인지"""
    return not html_to_text(text) and not re.search(r'<(img|iframe|hr)\b', text or '')


def text_to_html(text):
    """일반 글자 → 문단 HTML"""
    lines = (text or '').replace('\r\n', '\n').split('\n')
    return ''.join(f'<p>{html.escape(line, quote=False) or "<br>"}</p>' for line in lines) if (text or '').strip() else ''


class RichContent:
    """content(본문)와 is_html(편집기로 쓴 글인지)을 가진 모델에 붙이는 기능.
    예전에 마크다운으로 쓴 글(is_html=False)은 지금까지처럼 변환해서 보여 줌"""

    @property
    def html(self):
        return self.content or '' if self.is_html else render_markdown(self.content)

    @property
    def plain(self):
        return html_to_text(self.content) if self.is_html else plain_excerpt(self.content, 10 ** 6)

    def excerpt(self, length=120):
        text = self.plain
        return text if len(text) <= length else text[:length - 1].rstrip() + '…'

    @property
    def short(self):
        return self.excerpt(120)

    @property
    def cover_url(self):
        """대표 이미지: 직접 고른 것 → 본문 첫 이미지"""
        if getattr(self, 'cover', ''):
            return self.cover
        m = re.search(r'<img[^>]+src="([^"]+)"', self.html)
        return html.unescape(m[1]) if m else ''
