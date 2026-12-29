from django.urls import path

from . import views_public as views

app_name = 'cms'

urlpatterns = [
    path('<str:slug>/', views.page_detail, name='page'),
    path('<str:slug>/<int:pk>/', views.entry_detail, name='entry'),
]
