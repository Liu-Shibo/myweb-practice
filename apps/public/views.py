from django.shortcuts import get_object_or_404, render

from apps.articles.models import Article


def article_list(request):
    """Public feed: only published articles, newest first."""
    articles = Article.objects.filter(status=Article.Status.PUBLISHED).select_related("author")
    return render(request, "articles/list.html", {"articles": articles})


def article_detail(request, pk):
    """Public detail page; drafts are invisible (404) to visitors."""
    article = get_object_or_404(
        Article.objects.select_related("author"),
        pk=pk,
        status=Article.Status.PUBLISHED,
    )
    return render(request, "articles/detail.html", {"article": article})
