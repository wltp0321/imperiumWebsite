from django.shortcuts import render

from about_crewones.models import CrewMember
from blog.models import Post
from cms.models import Block, HomeTile
from notice.models import ImportantNotice, NormalNotice
from projects.models import Project
from worklog.models import Log

# 박스 안에 보여 줄 내용: 이름 → 최신 데이터를 가져오는 함수
TILE_CONTENTS = {
    'crew': lambda: CrewMember.objects.filter(is_published=True)[:5],
    'log': lambda: Log.objects.filter(is_published=True)[:3],
    'blog': lambda: Post.objects.filter(is_published=True).order_by('-created_at')[:3],
    'notice': lambda: NormalNotice.objects.filter(is_published=True)[:3],
    'project': lambda: Project.objects.filter(is_published=True)[:3],
}


def main_main(request):
    # 요청마다 DB에서 읽어 항상 최신 내용을 보여줌
    tiles = HomeTile.objects.all() if request.user.is_staff else HomeTile.objects.filter(is_published=True)
    tiles = list(tiles)
    for tile in tiles:
        tile.items = list(TILE_CONTENTS[tile.content]()) if tile.content in TILE_CONTENTS else []
    return render(request, "main/index.html", {
        'tiles': tiles,
        'features': Block.objects.filter(group='home_feature'),
        'important_notice': ImportantNotice.objects.filter(is_published=True).first(),
    })
