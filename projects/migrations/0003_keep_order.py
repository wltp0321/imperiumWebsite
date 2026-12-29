"""지금까지 보이던 순서(최근 수정순)를 그대로 순서 값으로 저장"""
from django.db import migrations


def keep(apps, schema_editor):
    Project = apps.get_model('projects', 'Project')
    for order, pk in enumerate(Project.objects.order_by('-updated_at').values_list('pk', flat=True)):
        Project.objects.filter(pk=pk).update(order=order)


class Migration(migrations.Migration):
    dependencies = [('projects', '0002_order_published')]
    operations = [migrations.RunPython(keep, migrations.RunPython.noop)]
