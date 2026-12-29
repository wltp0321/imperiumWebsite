from django.urls import path

from . import views

app_name = 'dm'

urlpatterns = [
    path('', views.inbox, name='inbox'),
    path('people/', views.people, name='people'),
    path('unread/', views.unread, name='unread'),
    path('<int:pk>/', views.thread, name='thread'),
    path('<int:pk>/poll/', views.poll, name='poll'),
    path('<int:pk>/send/', views.send, name='send'),
    path('<int:pk>/block/', views.block, name='block'),
    path('<int:pk>/clear/', views.clear, name='clear'),
]
