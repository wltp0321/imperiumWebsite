"""마크다운 → HTML 변환. 블로그·새 페이지·편집기 미리보기가 모두 같은 함수를 사용합니다."""
import re

import markdown
from django.utils.html import strip_tags

EXTENSIONS = ['fenced_code', 'codehilite', 'tables', 'pymdownx.tilde', 'pymdownx.tasklist']
EXTENSION_CONFIGS = {'pymdownx.tasklist': {'custom_checkbox': False}}


def replace_checkboxes(html):
    # 체크된 박스 (disabled + checked) → ✅
    html = re.sub(
        r'<input[^>]*type=["\']checkbox["\'][^>]*disabled[^>]*checked[^>]*\/?>',
        '✅', html, flags=re.IGNORECASE)
    # 체크 안 된 박스 (disabled, checked 없는) → ⬛
    return re.sub(
        r'<input[^>]*type=["\']checkbox["\'][^>]*disabled(?![^>]*checked)[^>]*\/?>',
        '⬛', html, flags=re.IGNORECASE)


def render_markdown(text):
    html = markdown.markdown(text or '', extensions=EXTENSIONS, extension_configs=EXTENSION_CONFIGS)
    return replace_checkboxes(html)


def plain_excerpt(text, length=120):
    """목록 미리보기용: 마크다운 기호를 뺀 순수 텍스트"""
    text = re.sub(r'```.*?(```|$)', ' ', text or '', flags=re.S)        # 코드 블록
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', text)                    # 이미지
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)                 # 링크 → 글자만
    text = re.sub(r'^\s*(#{1,6}|>|[-*+]|\d+\.)\s+(\[[ xX]\]\s*)?', '', text, flags=re.M)
    text = re.sub(r'^[\s|:\-]+$', ' ', text, flags=re.M)                # 표 구분선, 가로줄
    text = re.sub(r'\*\*|__|~~|`', '', text).replace('|', ' ')
    text = re.sub(r'\s+', ' ', strip_tags(text)).strip()
    return text if len(text) <= length else text[:length - 1].rstrip() + '…'
