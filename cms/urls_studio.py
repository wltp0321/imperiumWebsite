from django.urls import path

from . import views_members as members
from . import views_studio as views
from . import views_tools as tools

app_name = 'studio'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload, name='upload'),
    # 상단 메뉴, 홈페이지 지도, 수정 기록
    path('menu/', tools.menu, name='menu'),
    path('menu/save/', tools.menu_save, name='menu_save'),
    path('menu/add/', tools.menu_add, name='menu_add'),
    path('menu/<int:pk>/', tools.menu_item, name='menu_item'),
    path('sitemap/', tools.sitemap, name='sitemap'),
    path('history/', tools.history_list, name='history'),
    path('history/<int:pk>/', tools.history_detail, name='history_detail'),
    path('history/batch/<uuid:batch>/restore/', tools.history_restore_batch, name='history_restore_batch'),
    # 회원·권한 (별도 잠금)
    path('security/', members.security, name='security'),
    path('unlock/', members.unlock_view, name='unlock'),
    path('lock/', members.lock_view, name='lock'),
    path('members/', members.member_list, name='members'),
    path('members/bulk/', members.member_bulk, name='members_bulk'),
    path('members/<int:pk>/', members.member_edit, name='member_edit'),
    path('groups/', members.group_list, name='groups'),
    path('groups/new/', members.group_edit, name='group_create'),
    path('groups/<int:pk>/', members.group_edit, name='group_edit'),
    # registry.py 에 등록한 데이터 공통 화면
    path('<slug:key>/bulk/', views.bulk, name='bulk'),
    path('<slug:key>/reorder/', views.reorder, name='reorder'),
    path('<slug:key>/', views.section_list, name='list'),
    path('<slug:key>/new/', views.section_form, name='create'),
    path('<slug:key>/<int:pk>/', views.section_form, name='edit'),
    path('<slug:key>/quick/', views.quick_form, name='quick_add'),
    path('<slug:key>/<int:pk>/quick/', views.quick_form, name='quick_edit'),
    path('<slug:key>/<int:pk>/field/', views.field_update, name='field'),
    path('<slug:key>/<int:pk>/delete/', views.section_delete, name='delete'),
]
