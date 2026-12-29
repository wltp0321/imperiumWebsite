"""'마인크래프트 계정 1'에 적혀 있던 이름을 별명의 첫 값으로 사용 (겹치거나 긴 이름은 제외)"""
from django.db import migrations


def fill(apps, schema_editor):
    User, Profile = apps.get_model('auth', 'User'), apps.get_model('account', 'Profile')
    used = {name.lower() for name in User.objects.values_list('username', flat=True)}
    for user in User.objects.exclude(first_name='').order_by('pk'):
        name = ' '.join(user.first_name.split())
        same_as_id = name.lower() == user.username.lower()
        if len(name) <= 20 and (same_as_id or name.lower() not in used):
            Profile.objects.create(user=user, nickname=name)
            used.add(name.lower())


class Migration(migrations.Migration):
    dependencies = [('account', '0001_initial')]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
