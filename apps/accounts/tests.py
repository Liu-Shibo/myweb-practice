from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

VALID_PASSWORD = "Strong-Pass-123!"


class RegistrationTests(TestCase):
    def test_register_creates_writer_and_redirects_to_login(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "password1": VALID_PASSWORD,
                "password2": VALID_PASSWORD,
            },
        )
        self.assertRedirects(response, reverse("accounts:login"))
        user = User.objects.get(username="newuser")
        # Registered users always start as Writer.
        self.assertEqual(user.role, User.Role.WRITER)

    def test_register_with_mismatched_passwords_fails(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "password1": VALID_PASSWORD,
                "password2": "Different-Pass-123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="alice", password=VALID_PASSWORD)

    def test_registered_user_can_log_in(self):
        self.assertTrue(self.client.login(username="alice", password=VALID_PASSWORD))

    def test_login_redirects_to_cms(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "alice", "password": VALID_PASSWORD},
        )
        self.assertRedirects(response, reverse("cms:article_list"))

    def test_cms_requires_login(self):
        response = self.client.get(reverse("cms:article_list"))
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={reverse('cms:article_list')}"
        )

    def test_logout_requires_post(self):
        # Django 5 LogoutView only accepts POST (CSRF-protected).
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)

    def test_after_logout_cms_is_inaccessible(self):
        self.client.login(username="alice", password=VALID_PASSWORD)
        self.client.post(reverse("accounts:logout"))
        response = self.client.get(reverse("cms:article_list"))
        self.assertEqual(response.status_code, 302)
