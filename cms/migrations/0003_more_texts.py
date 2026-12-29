"""타일·페이지 머리말 문구도 DB로 옮김 (내용은 그대로)"""
from django.db import migrations

TEXTS = [
    ('tile_crew_title', '메인 타일: 팀원 제목', '팀원 소개'),
    ('tile_crew_text', '메인 타일: 팀원 설명', '우리 크루의 멤버들을 확인하고 각자의 역할과 개성을 알아보세요.'),
    ('tile_setting_title', '메인 타일: 세팅 제목', '팀원의 세팅'),
    ('tile_setting_text', '메인 타일: 세팅 설명', '우리 크루의 멤버들의 컴퓨터, 게임 세팅을 알아보세요.'),
    ('tile_blog_title', '메인 타일: 블로그 제목', '블로그'),
    ('tile_blog_text', '메인 타일: 블로그 설명', '크루의 활동과 업데이트 등을 블로그에서 확인할 수 있습니다.'),
    ('tile_notice_title', '메인 타일: 공지 제목', '공지사항'),
    ('tile_notice_text', '메인 타일: 공지 설명', '크루 서버 관련 공지사항과 이벤트 정보를 가장 먼저 확인하세요.'),
    ('home_features_title', '메인: 특징 제목', '크루 특징'),
    ('about_features_title', '크루 소개: 특징 제목', '크루 특징'),
    ('about_info_title', '크루 소개: 정보 제목', '크루 정보'),
    ('crew_title', '팀원: 큰 제목', '팀원 소개'),
    ('crew_subtitle', '팀원: 소개 문장', '임페리움 크루의 팀원들을 소개합니다.'),
    ('setting_title', '팀원의 세팅: 큰 제목', '팀원의 세팅'),
    ('setting_subtitle', '팀원의 세팅: 소개 문장', 'IMPERIUM Crew 멤버들의 컴퓨터 성능과 게임 세팅을 소개합니다.'),
    ('blog_title', '블로그: 큰 제목', '블로그'),
    ('blog_subtitle', '블로그: 소개 문장', 'IMPERIUM Crew의 서버 소식, 공략, 꿀팁을 공유합니다.'),
    ('project_title', '프로젝트: 큰 제목', '프로젝트 소개'),
    ('project_subtitle', '프로젝트: 소개 문장', 'IMPERIUM Crew 프로젝트를 확인하세요.'),
    ('notice_title', '공지사항: 큰 제목', '공지사항'),
    ('notice_subtitle', '공지사항: 소개 문장', '서버의 최신 소식과 중요한 안내사항을 확인하세요.'),
]


def seed(apps, schema_editor):
    SiteText = apps.get_model('cms', 'SiteText')
    for order, (key, label, value) in enumerate(TEXTS, 10):
        SiteText.objects.get_or_create(key=key, defaults={'label': label, 'value': value, 'order': order})


class Migration(migrations.Migration):
    dependencies = [('cms', '0002_seed_content')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
