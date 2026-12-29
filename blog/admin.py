from django.contrib import admin

from .models import Category, Comment, Post

admin.site.register([Category, Post, Comment])
