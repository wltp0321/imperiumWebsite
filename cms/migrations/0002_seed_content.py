"""템플릿에 직접 적혀 있던 기존 문구를 DB로 옮김 (내용은 그대로)"""
from django.db import migrations

TEXTS = [
    ('home_title', '메인: 큰 제목', 'IMPERIUM Crew'),
    ('home_subtitle', '메인: 소개 문장', '임페리움 크루 공식 커뮤니티 서버에 오신 것을 환영합니다!'),
    ('home_button', '메인: 버튼', '크루 알아보기!'),
    ('about_title', '크루 소개: 큰 제목', '크루 소개'),
    ('about_subtitle', '크루 소개: 소개 문장', '임페리움 크루는 어딘가 수상한\n게임크루 입니다.'),
    ('footer_copyright', '푸터: 저작권', '© 2025 임페리움 크루'),
    ('footer_note', '푸터: 설명', 'IMPERIUM Crew 커뮤니티 서버'),
]

BLOCKS = [
    ('home_feature', '😎', '친한(?) 친구들', '친구들끼리 같이 게임을 하다가 어쩌다 만들어진 임페리움 크루.', ''),
    ('home_feature', '🤪', '이상한 친구들', '친구들 상태가 뭔가 수상함...', ''),
    ('home_feature', '⚙️', '사람마다 잘하는 게 다 다름', '편집, 먹기 등등 잘하는 게 한 명씩 있다!\n뭔가 수상하기는 한데...', ''),
    ('home_feature', '🚀', '다양한 프로젝트', "지세's 프로젝트와 같은\n팀장의 프로젝트가 다양합니다!", ''),
    ('crew_info', '🌐', '크루 활동 시작일', '2024-12-27 20:22', ''),
    ('crew_info', '🎮', '하는 게임?', '잡다한 모든게임!', ''),
    ('crew_info', '👤', '크루 인원', '7명', ''),
    ('crew_info', '💬', '디스코드', '지세 커뮤니티', 'https://discord.com/invite/VEVpENDU96'),
]


def seed(apps, schema_editor):
    SiteText = apps.get_model('cms', 'SiteText')
    Block = apps.get_model('cms', 'Block')
    for order, (key, label, value) in enumerate(TEXTS, 1):
        SiteText.objects.get_or_create(key=key, defaults={'label': label, 'value': value, 'order': order})
    if not Block.objects.exists():
        for order, (group, emoji, title, text, url) in enumerate(BLOCKS, 1):
            Block.objects.create(group=group, emoji=emoji, title=title, text=text, url=url, order=order)


class Migration(migrations.Migration):
    dependencies = [('cms', '0001_initial')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
