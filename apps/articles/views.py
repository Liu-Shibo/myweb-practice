from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import User

from .forms import ArticleForm
from .models import Article


def _is_author_or_admin(user, article):
    """Writers may touch only their own articles; admins may touch all."""
    return user == article.author or user.is_superuser or user.role == User.Role.ADMIN


@login_required
def cms_article_list(request):
    """Writers see their own articles; admins see everything."""
    articles = Article.objects.select_related("author")
    is_admin = request.user.is_superuser or request.user.role == User.Role.ADMIN
    if not is_admin:
        articles = articles.filter(author=request.user)
    return render(
        request,
        "cms/list.html",
        {"articles": articles, "is_admin": is_admin},
    )


@login_required
def article_create(request):
    if request.method == "POST":
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            messages.success(request, f'Article "{article.title}" has been created.')
            return redirect("cms:article_list")
    else:
        form = ArticleForm()
    return render(request, "cms/form.html", {"form": form, "action": "Create"})


@login_required
def article_update(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if not _is_author_or_admin(request.user, article):
        # 404 instead of 403: don't reveal that the article exists.
        raise Http404
    if request.method == "POST":
        form = ArticleForm(request.POST, instance=article)
        if form.is_valid():
            form.save()
            messages.success(request, f'Article "{article.title}" has been updated.')
            return redirect("cms:article_list")
    else:
        form = ArticleForm(instance=article)
    return render(request, "cms/form.html", {"form": form, "action": "Edit"})


@login_required
def article_delete(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if not _is_author_or_admin(request.user, article):
        raise Http404
    if request.method == "POST":
        title = article.title
        article.delete()
        messages.success(request, f'Article "{title}" has been deleted.')
        return redirect("cms:article_list")
    return render(request, "cms/delete_confirm.html", {"article": article})
