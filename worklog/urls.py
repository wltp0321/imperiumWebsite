from django.urls import path

from . import views

app_name = 'worklog'

urlpatterns = [
    path('', views.log_list, name='list'),
    path('new/', views.log_form, name='create'),
    path('<int:pk>/', views.log_detail, name='detail'),
    path('<int:pk>/edit/', views.log_form, name='edit'),
    path('<int:pk>/delete/', views.log_delete, name='delete'),
]
