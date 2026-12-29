"""메인 타일과 상단 메뉴를 DB로 옮기고, 쓰지 않는 테이블과 문구를 정리"""
from django.db import migrations

from cms.backup import dump_tables

BUILTIN = ['about', 'crew', 'log', 'blog', 'project', 'notice']

# (문구 키, 기본 제목, 기본 설명, 나머지 설정). 관리자가 고친 문구가 있으면 그것을 사용
TILES = [
    ('tile_crew', '팀원 소개', '우리 크루의 멤버들을 확인하고 각자의 역할과 개성을 알아보세요.', dict(
        link='/about_crewone/', button='팀원 보기', content='crew', color='#05468c', color2='#0898d8',
        hover_color='#ffffff', glow=28)),
    ('', '작업 로그', '작업하면서 남긴 기록과 비하인드를 모았습니다.', dict(
        link='/logs/', button='작업 로그 보기', content='log', color='#000000', hover_color='#0071e3', glow=50)),
    ('tile_blog', '블로그', '크루의 활동과 업데이트 등을 블로그에서 확인할 수 있습니다.', dict(
        link='/blog/', button='블로그 보기', content='blog', color='#f5f5f7', hover_color='#ffffff', glow=75)),
    ('tile_notice', '공지사항', '크루 서버 관련 공지사항과 이벤트 정보를 가장 먼저 확인하세요.', dict(
        link='/notices/', button='공지사항 보기', content='notice', color='#f5f5f7', hover_color='#ffffff', glow=75)),
]

NEW_TEXTS = [
    ('log_title', '작업 로그: 큰 제목', '작업 로그'),
    ('log_subtitle', '작업 로그: 소개 문장', '작업 과정과 비하인드를 기록으로 남깁니다.'),
]

# 모델이 없어진 테이블 (앱 이름, 모델 이름)
REMOVED = [('main', 'player'), ('about_crewones_settings', 'aboutcrewonesssettings'),
           ('config', 'mymodel'), ('config', 'markdowndocument')]


def forward(apps, schema_editor):
    SiteText, HomeTile = apps.get_model('cms', 'SiteText'), apps.get_model('cms', 'HomeTile')
    MenuItem, Page = apps.get_model('cms', 'MenuItem'), apps.get_model('cms', 'Page')

    texts = dict(SiteText.objects.values_list('key', 'value'))
    for order, (key, title, text, options) in enumerate(TILES):
        HomeTile.objects.create(order=order, title=texts.get(f'{key}_title') or title,
                                text=texts.get(f'{key}_text') or text, **options)
    SiteText.objects.filter(key__startswith='tile_').delete()
    SiteText.objects.filter(key__startswith='setting_').delete()
    for order, (key, label, value) in enumerate(NEW_TEXTS, 40):
        SiteText.objects.get_or_create(key=key, defaults={'label': label, 'value': value, 'order': order})

    order = 0
    for order, key in enumerate(BUILTIN):
        MenuItem.objects.create(kind='builtin', key=key, order=order)
    for page in Page.objects.filter(show_in_nav=True).order_by('order', 'id'):
        order += 1
        MenuItem.objects.create(kind='page', page=page, order=order)

    # 마이그레이션 없이 만들어졌을 수 있는 테이블
    connection = schema_editor.connection
    tables = ['config_mymodel', 'config_markdowndocument']
    dump_tables(connection, tables, 'config')
    with connection.cursor() as cursor:
        for table in tables:
            cursor.execute(f'DROP TABLE IF EXISTS {connection.ops.quote_name(table)}')

    # 없어진 모델의 권한 정보도 정리
    ContentType = apps.get_model('contenttypes', 'ContentType')
    for app_label, model in REMOVED:
        ContentType.objects.filter(app_label=app_label, model=model).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('cms', '0004_tiles_menu_history'),
        ('main', '0002_remove_player'),
        ('about_crewones_settings', '0002_remove_team_settings'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('auth', '0012_alter_user_first_name_max_length'),
        ('admin', '0003_logentry_add_action_flag_choices'),
    ]
    operations = [migrations.RunPython(forward, migrations.RunPython.noop)]
