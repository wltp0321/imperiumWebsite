from django.contrib import admin

from .models import Block, Entry, Page, SiteText

# 기존 /admin/ 에서도 같은 데이터를 관리할 수 있게 등록
admin.site.register([SiteText, Block, Page, Entry])
