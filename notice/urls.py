from django.urls import path

from . import views

app_name = 'notice'

urlpatterns = [
    path('', views.notice_list, name='list'),  # 공지 목록
    path('archived/<int:notice_id>/', views.notice_detail, name='archived'),  # 기존 주소 유지
    path('create/', views.notice_form_view, name='create'),
    path('<str:notice_type>/<int:notice_id>/', views.notice_detail, name='detail'),
    path('<str:notice_type>/<int:notice_id>/edit/', views.notice_form_view, name='edit'),
    path('<str:notice_type>/<int:notice_id>/delete/', views.notice_delete, name='delete'),
]
