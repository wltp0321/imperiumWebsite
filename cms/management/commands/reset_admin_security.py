from django.core.management.base import BaseCommand, CommandError

from cms.models import AdminSecurity


class Command(BaseCommand):
    help = '관리자 비밀번호와 OTP를 모두 잊었을 때 서버에서 초기화. 예: manage.py reset_admin_security 아이디'

    def add_arguments(self, parser):
        parser.add_argument('username')

    def handle(self, *args, username, **options):
        deleted, _ = AdminSecurity.objects.filter(user__username=username).delete()
        if not deleted:
            raise CommandError('설정된 관리자 비밀번호나 OTP가 없습니다.')
        self.stdout.write('초기화했습니다. 관리 화면의 "관리자 비밀번호·OTP"에서 다시 만드세요.')
