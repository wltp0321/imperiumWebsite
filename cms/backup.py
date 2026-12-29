"""테이블을 지우기 전에 내용을 backup/ 폴더에 JSON으로 저장"""
import json
from datetime import datetime

from django.conf import settings


def _json_safe(value):
    return value if isinstance(value, (str, int, float, bool, type(None))) else str(value)


def dump_tables(connection, tables, label):
    """있는 테이블만 백업하고 {테이블: 행 수}를 돌려줌. 모두 비어 있으면 파일을 만들지 않음"""
    counts, data = {}, {}
    with connection.cursor() as cursor:
        existing = set(connection.introspection.table_names(cursor))
        for table in tables:
            if table not in existing:
                continue
            cursor.execute(f'SELECT * FROM {connection.ops.quote_name(table)}')
            columns = [c[0] for c in cursor.description]
            data[table] = [dict(zip(columns, map(_json_safe, row))) for row in cursor.fetchall()]
            counts[table] = len(data[table])
    if any(counts.values()):
        folder = settings.BASE_DIR / 'backup'
        folder.mkdir(exist_ok=True)
        path = folder / f'{datetime.now():%Y%m%d-%H%M%S}-{label}.json'
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f'\n    백업: {path}')
    return counts
