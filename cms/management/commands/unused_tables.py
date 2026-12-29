from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import connection

from cms.backup import dump_tables


class Command(BaseCommand):
    help = '코드 어디에서도 쓰지 않는 DB 테이블을 보여 줌. --delete 를 붙이면 backup/ 에 저장한 뒤 삭제'

    def add_arguments(self, parser):
        parser.add_argument('--delete', action='store_true')

    def handle(self, *args, delete, **options):
        used = {m._meta.db_table for m in apps.get_models(include_auto_created=True)} | {'django_migrations'}
        unused = sorted(set(connection.introspection.table_names()) - used)
        if not unused:
            self.stdout.write('사용하지 않는 테이블이 없습니다.')
            return
        for table in unused:
            with connection.cursor() as cursor:
                cursor.execute(f'SELECT COUNT(*) FROM {connection.ops.quote_name(table)}')
                self.stdout.write(f'{table}: {cursor.fetchone()[0]}행')
        if not delete:
            self.stdout.write('지우려면 --delete 를 붙여 다시 실행하세요. 지우기 전에 backup/ 에 저장됩니다.')
            return
        dump_tables(connection, unused, 'unused-tables')
        with connection.constraint_checks_disabled(), connection.cursor() as cursor:
            for table in unused:
                cursor.execute(f'DROP TABLE {connection.ops.quote_name(table)}')
        self.stdout.write(f'{len(unused)}개 테이블을 삭제했습니다.')
