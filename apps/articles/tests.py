from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Article

User = get_user_model()


class ArticleModelTests(TestCase):
    def test_default_status_is_draft(self):
        author = User.objects.create_user(username="alice")
        article = Article.objects.create(title="文章一", content="内容", author=author)
        self.assertEqual(article.status, Article.Status.DRAFT)

    def test_str_returns_title(self):
        author = User.objects.create_user(username="alice")
        article = Article.objects.create(title="文章一", content="内容", author=author)
        self.assertEqual(str(article), "文章一")

    def test_deleting_author_cascades_to_articles(self):
        author = User.objects.create_user(username="alice")
        Article.objects.create(title="文章一", content="内容", author=author)
        author.delete()
        self.assertEqual(Article.objects.count(), 0)


class PublicFeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username="alice")
        Article.objects.create(title="草稿文章", content="d", author=cls.author)
        Article.objects.create(
            title="已发布文章",
            content="p",
            author=cls.author,
            status=Article.Status.PUBLISHED,
        )

    def test_feed_shows_only_published(self):
        response = self.client.get(reverse("public:article_list"))
        self.assertContains(response, "已发布文章")
        self.assertNotContains(response, "草稿文章")

    def test_draft_detail_returns_404(self):
        draft = Article.objects.get(title="草稿文章")
        response = self.client.get(reverse("public:article_detail", args=[draft.pk]))
        self.assertEqual(response.status_code, 404)

    def test_published_detail_returns_200(self):
        published = Article.objects.get(title="已发布文章")
        response = self.client.get(reverse("public:article_detail", args=[published.pk]))
        self.assertEqual(response.status_code, 200)


class CmsPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user(username="alice", password="pw-alice-123")
        cls.bob = User.objects.create_user(username="bob", password="pw-bob-123")
        cls.admin = User.objects.create_user(
            username="boss", password="pw-boss-123", role=User.Role.ADMIN
        )
        cls.article = Article.objects.create(title="Alice 的文章", content="x", author=cls.alice)

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse("cms:article_list"))
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={reverse('cms:article_list')}"
        )

    def test_non_author_gets_404_on_edit_and_delete(self):
        self.client.login(username="bob", password="pw-bob-123")
        for name in ("cms:article_update", "cms:article_delete"):
            response = self.client.get(reverse(name, args=[self.article.pk]))
            self.assertEqual(response.status_code, 404)

    def test_author_can_edit_own_article(self):
        self.client.login(username="alice", password="pw-alice-123")
        response = self.client.get(reverse("cms:article_update", args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)

    def test_admin_can_edit_others_article(self):
        self.client.login(username="boss", password="pw-boss-123")
        response = self.client.get(reverse("cms:article_update", args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)

    def test_superuser_with_writer_role_still_has_admin_access(self):
        # createsuperuser leaves role=writer; a superuser must still be
        # treated as an admin by the CMS permission checks.
        root = User.objects.create_superuser(username="root", password="pw-root-123")
        self.client.login(username="root", password="pw-root-123")
        response = self.client.get(reverse("cms:article_update", args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(root.role, User.Role.WRITER)

    def test_create_sets_author_to_current_user(self):
        self.client.login(username="alice", password="pw-alice-123")
        self.client.post(
            reverse("cms:article_create"),
            {"title": "新文章", "content": "正文", "status": "draft"},
        )
        article = Article.objects.get(title="新文章")
        self.assertEqual(article.author, self.alice)

    def test_update_changes_status(self):
        self.client.login(username="alice", password="pw-alice-123")
        self.client.post(
            reverse("cms:article_update", args=[self.article.pk]),
            {"title": "Alice 的文章", "content": "x", "status": "published"},
        )
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, Article.Status.PUBLISHED)

    def test_delete_removes_article(self):
        self.client.login(username="alice", password="pw-alice-123")
        self.client.post(reverse("cms:article_delete", args=[self.article.pk]))
        self.assertEqual(Article.objects.count(), 0)

    def test_writer_list_shows_only_own_articles(self):
        Article.objects.create(title="Bob 的文章", content="x", author=self.bob)
        self.client.login(username="alice", password="pw-alice-123")
        response = self.client.get(reverse("cms:article_list"))
        self.assertContains(response, "Alice 的文章")
        self.assertNotContains(response, "Bob 的文章")

    def test_admin_list_shows_all_articles(self):
        Article.objects.create(title="Bob 的文章", content="x", author=self.bob)
        self.client.login(username="boss", password="pw-boss-123")
        response = self.client.get(reverse("cms:article_list"))
        self.assertContains(response, "Alice 的文章")
        self.assertContains(response, "Bob 的文章")
