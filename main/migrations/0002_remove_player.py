"""더 이상 쓰지 않는 테이블 삭제. 내용이 있으면 backup/ 폴더에 먼저 저장"""
from django.db import migrations

from cms.backup import dump_tables


def backup(apps, schema_editor):
    dump_tables(schema_editor.connection, ['main_player'], 'player')


class Migration(migrations.Migration):
    dependencies = [('main', '0001_initial')]
    operations = [
        migrations.RunPython(backup, migrations.RunPython.noop),
        migrations.DeleteModel('Player'),
    ]
