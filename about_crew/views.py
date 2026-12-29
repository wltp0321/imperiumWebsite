# views.py
from django.shortcuts import render
from .models import aboutCrew
from cms.models import Block

def about_crews(request):
    about_crew = aboutCrew.objects.order_by('order', 'pk')
    return render(request, 'about_crew/about_crew.html', {
        'about_crew': about_crew,
        'crew_info': Block.objects.filter(group='crew_info'),  # 크루 정보 (관리 화면에서 수정)
    })
