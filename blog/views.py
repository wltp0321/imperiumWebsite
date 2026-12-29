from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CommentForm, PostForm
from .models import Category, Comment, Post

PER_PAGE = 12


def visible_posts(user):
    """비공개 글은 관리자와 글쓴이에게만 보임"""
    posts = Post.objects.select_related('category', 'author__profile')
    if user.is_staff:
        return posts
    shown = Q(is_published=True)
    if user.is_authenticated:
        shown |= Q(author=user)
    return posts.filter(shown)


def _sidebar(user):
    """왼쪽 카테고리 목록과 글 수"""
    posts = visible_posts(user)
    counts = dict(posts.order_by().values_list('category').annotate(n=Count('pk')))
    return {'categories': [(c, counts.get(c.pk, 0)) for c in Category.objects.all()], 'total': sum(counts.values())}


def post_list(request):
    posts = visible_posts(request.user).annotate(
        n_likes=Count('likes', distinct=True), n_comments=Count('comments', distinct=True)).order_by('-created_at')
    category = Category.objects.filter(pk=request.GET['category']).first() if request.GET.get('category', '').isdigit() else None
    if category:
        posts = posts.filter(category=category)
    tag = request.GET.get('tag', '').strip()
    query = request.GET.get('q', '').strip()
    if tag:
        posts = [p for p in posts if tag in p.tag_list()]
    if query:  # 태그 기호가 아니라 실제 글자에서만 찾음
        word = query.lower()
        posts = [p for p in posts if word in f'{p.title} {p.tags} {p.plain}'.lower()]
    # 보기 방식(목록/앨범)은 브라우저에 기억
    view = request.GET.get('view') or request.COOKIES.get('blog_view')
    view = view if view in ('list', 'album') else 'list'
    response = render(request, 'blog/post_list.html', {
        'posts': Paginator(posts, PER_PAGE).get_page(request.GET.get('p')),
        'category': category, 'tag': tag, 'query': query, 'view': view, **_sidebar(request.user)})
    if 'view' in request.GET:
        response.set_cookie('blog_view', view, max_age=60 * 60 * 24 * 365, samesite='Lax')
    return response


@login_required
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user != post.author and not request.user.is_staff:
        return HttpResponseForbidden()
    if request.method == 'POST':
        post.delete()
        return redirect('blog:post_list')
    return render(request, 'blog/post_delete_confirm.html', {'post': post})


def post_detail(request, pk):
    post = get_object_or_404(visible_posts(request.user), pk=pk)
    comments = post.comments.select_related('author__profile').prefetch_related('replies__author__profile')

    # 같은 사람이 새로고침해도 한 번만 세고, 관리자는 세지 않음
    seen = request.session.get('seen_posts', [])
    if post.pk not in seen and not request.user.is_staff:
        Post.objects.filter(pk=post.pk).update(view_count=F('view_count') + 1)
        post.view_count += 1
        request.session['seen_posts'] = (seen + [post.pk])[-200:]

    # 같은 카테고리의 다른 글 (이전·다음 글 포함)
    ids = list(visible_posts(request.user).filter(category=post.category).order_by('-created_at').values_list('pk', flat=True))
    i = ids.index(post.pk)
    start = max(0, min(i - 2, len(ids) - 5))
    near = Post.objects.in_bulk(ids[start:start + 5] + ids[max(0, i - 1):i + 2])
    return render(request, 'blog/post_detail.html', {
        'post': post, 'comments': comments, 'form': CommentForm(),
        'siblings': [near[n] for n in ids[start:start + 5]], 'sibling_total': len(ids),
        'newer': near.get(ids[i - 1]) if i else None, 'older': near.get(ids[i + 1]) if i + 1 < len(ids) else None,
        **_sidebar(request.user)})


@login_required
def like_post(request, pk):
    if request.method == "POST" and request.headers.get('x-requested-with') == 'XMLHttpRequest':
        post = get_object_or_404(visible_posts(request.user), pk=pk)
        user = request.user
        if user in post.likes.all():
            post.likes.remove(user)
            liked = False
        else:
            post.likes.add(user)
            liked = True

        data = {
            'liked': liked,
            'total_likes': post.likes.count(),
        }
        return JsonResponse(data)
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
@user_passes_test(lambda u: u.is_staff)
def post_create(request):
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            form.save_m2m()
            return redirect('blog:post_detail', pk=post.pk)
    else:
        form = PostForm()
    return render(request, 'cms/writer.html', {'form': form, 'heading': '블로그', 'back': '/blog/'})

@login_required
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if request.user != post.author and not request.user.is_staff:
        return HttpResponseForbidden()
    if request.method == 'POST':
        form = PostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', pk=post.pk)
    else:
        form = PostForm(instance=post)
    return render(request, 'cms/writer.html', {
        'form': form, 'heading': '블로그', 'editing': True, 'back': post.get_absolute_url()})

@login_required
def add_comment(request, pk):
    post = get_object_or_404(visible_posts(request.user), pk=pk)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('blog:post_detail', pk=pk)
    return redirect('blog:post_detail', pk=pk)

@login_required
def add_reply(request, post_pk, comment_pk):
    post = get_object_or_404(visible_posts(request.user), pk=post_pk)
    parent_comment = get_object_or_404(Comment, pk=comment_pk, post=post)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.post = post
            reply.parent = parent_comment
            reply.author = request.user
            reply.save()
            return redirect('blog:post_detail', pk=post_pk)
    else:
        form = CommentForm()
    return render(request, 'blog/add_reply.html', {'form': form, 'post': post, 'parent': parent_comment})

@login_required
def comment_edit(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if request.user != comment.author and not request.user.is_staff:
        return HttpResponseForbidden()
    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            return redirect('blog:post_detail', pk=comment.post.pk)
    else:
        form = CommentForm(instance=comment)
    return render(request, 'blog/comment_edit.html', {'form': form, 'comment': comment})

@login_required
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if request.user != comment.author and not request.user.is_staff:
        return HttpResponseForbidden()
    if request.method == 'POST':
        post_pk = comment.post.pk
        comment.delete()
        return redirect('blog:post_detail', pk=post_pk)
    return render(request, 'blog/comment_delete_confirm.html', {'comment': comment})
