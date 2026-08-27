"""Tests for the crawler app; all network access is mocked (offline-safe)."""
from unittest import mock

import requests
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .views import CrawlError, _extract_text, _is_private_hostname, fetch_page


class PrivateHostnameTests(SimpleTestCase):
    def test_private_ipv4_ranges_are_blocked(self):
        for host in ("127.0.0.1", "10.1.2.3", "172.16.5.5", "192.168.1.1", "0.0.0.0"):
            self.assertTrue(_is_private_hostname(host), host)

    def test_localhost_and_ipv6_loopback_are_blocked(self):
        self.assertTrue(_is_private_hostname("localhost"))
        self.assertTrue(_is_private_hostname("::1"))

    def test_public_addresses_are_allowed(self):
        for host in ("8.8.8.8", "1.1.1.1", "93.184.216.34"):
            self.assertFalse(_is_private_hostname(host), host)

    def test_unresolvable_hostnames_are_not_pre_blocked(self):
        # Fails DNS; requests will surface its own connection error instead.
        self.assertFalse(_is_private_hostname("this-domain-does-not-exist.invalid"))


class ExtractTextTests(SimpleTestCase):
    def test_strips_scripts_styles_and_boilerplate(self):
        html = (
            "<html><head><title>Hello</title><style>.a{}</style>"
            "<script>var x = 1;</script></head>"
            "<body><nav>menu</nav><h1>Head</h1><p>Body text.</p>"
            "<footer>foot</footer></body></html>"
        )
        title, text, js_rendered = _extract_text(html)
        self.assertEqual(title, "Hello")
        self.assertIn("Head", text)
        self.assertIn("Body text.", text)
        self.assertNotIn("var x", text)
        self.assertNotIn("menu", text)
        self.assertNotIn("foot", text)
        self.assertFalse(js_rendered)

    def test_js_only_page_is_flagged(self):
        html = "<html><head><title>S</title></head><body><div id='app'></div><script>var s='hello';</script></body></html>"
        title, text, js_rendered = _extract_text(html)
        self.assertEqual(title, "S")
        self.assertEqual(text, "")
        self.assertTrue(js_rendered)


class FakeResponse:
    """Minimal requests.Response stand-in for mocked fetches."""

    def __init__(
        self,
        content=b"",
        url="https://8.8.8.8/",
        status_code=200,
        encoding="utf-8",
        content_type="text/html; charset=utf-8",
    ):
        self.content = content
        self.url = url
        self.status_code = status_code
        self.encoding = encoding
        self.headers = {"Content-Type": content_type}


@mock.patch("apps.crawler.views.requests.get")
class FetchPageTests(SimpleTestCase):
    def test_successful_fetch(self, get):
        get.return_value = FakeResponse(
            content=b"<html><title>T</title><body><p>Hello world.</p></body></html>"
        )
        title, text, js_rendered = fetch_page("http://8.8.8.8/")
        self.assertEqual(title, "T")
        self.assertIn("Hello world.", text)
        self.assertFalse(js_rendered)

    def test_gbk_page_decodes_correctly(self, get):
        html = "<html><body><p>中文内容测试</p></body></html>".encode("gbk")
        get.return_value = FakeResponse(content=html, encoding="gbk")
        _, text, _ = fetch_page("http://8.8.8.8/")
        self.assertIn("中文内容测试", text)

    def test_encoding_detection_without_header(self, get):
        html = "<html><body><p>中文内容测试</p></body></html>".encode("utf-8")
        get.return_value = FakeResponse(content=html, encoding="iso-8859-1")
        _, text, _ = fetch_page("http://8.8.8.8/")
        self.assertIn("中文内容测试", text)

    def test_timeout_is_friendly(self, get):
        get.side_effect = requests.exceptions.Timeout
        with self.assertRaises(CrawlError) as ctx:
            fetch_page("http://8.8.8.8/")
        self.assertIn("timed out", str(ctx.exception))

    def test_connection_error_is_friendly(self, get):
        get.side_effect = requests.exceptions.ConnectionError
        with self.assertRaises(CrawlError) as ctx:
            fetch_page("http://8.8.8.8/")
        self.assertIn("Could not reach", str(ctx.exception))

    def test_http_error_status(self, get):
        get.return_value = FakeResponse(status_code=404)
        with self.assertRaises(CrawlError) as ctx:
            fetch_page("http://8.8.8.8/")
        self.assertIn("404", str(ctx.exception))

    def test_non_html_content_type(self, get):
        get.return_value = FakeResponse(content=b"%PDF-1.4", content_type="application/pdf")
        with self.assertRaises(CrawlError) as ctx:
            fetch_page("http://8.8.8.8/file.pdf")
        self.assertIn("not point to an HTML page", str(ctx.exception))

    def test_private_host_is_refused_before_request(self, get):
        with self.assertRaises(CrawlError):
            fetch_page("http://192.168.1.1/")
        get.assert_not_called()

    def test_redirect_to_private_host_is_refused(self, get):
        get.return_value = FakeResponse(content=b"<html><body>x</body></html>", url="http://127.0.0.1/")
        with self.assertRaises(CrawlError):
            fetch_page("http://8.8.8.8/")


@mock.patch("apps.crawler.views.fetch_page")
class HomeViewTests(TestCase):
    def test_get_renders_form_with_clear_button(self, fetch):
        response = self.client.get(reverse("crawler:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="url"')
        self.assertContains(response, 'id="clear-input"')
        fetch.assert_not_called()

    def test_invalid_url_shows_form_error(self, fetch):
        response = self.client.post(reverse("crawler:home"), {"url": "not a url"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Enter a valid URL.")
        fetch.assert_not_called()

    def test_ftp_scheme_is_rejected(self, fetch):
        response = self.client.post(reverse("crawler:home"), {"url": "ftp://example.com/file"})
        self.assertContains(response, "Enter a valid URL.")
        fetch.assert_not_called()

    def test_successful_post_redirects_and_renders_result(self, fetch):
        fetch.return_value = ("Title", "Hello crawled text.", False)
        response = self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        self.assertRedirects(response, reverse("crawler:home"), fetch_redirect_response=False)
        response = self.client.get(reverse("crawler:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hello crawled text.")
        self.assertContains(response, "Title")
        self.assertContains(response, "Download as TXT")
        self.assertContains(response, "Download as Word")
        self.assertContains(response, reverse("crawler:download_txt"))
        self.assertContains(response, reverse("crawler:download_docx"))

    def test_result_persists_across_visits(self, fetch):
        fetch.return_value = ("Title", "Persisted text.", False)
        self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        for _ in range(2):  # leave the page and come back
            response = self.client.get(reverse("crawler:home"))
            self.assertContains(response, "Persisted text.")

    def test_new_fetch_replaces_persisted_result(self, fetch):
        fetch.return_value = ("Old", "Old content.", False)
        self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        fetch.return_value = ("New", "New content.", False)
        self.client.post(reverse("crawler:home"), {"url": "http://1.1.1.1/"})
        response = self.client.get(reverse("crawler:home"))
        self.assertContains(response, "New content.")
        self.assertNotContains(response, "Old content.")

    def test_fetch_error_keeps_previous_result(self, fetch):
        fetch.return_value = ("Old", "Old content.", False)
        self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        fetch.side_effect = CrawlError("Could not reach the site. Check the URL and try again.")
        response = self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Could not reach the site.")
        self.assertContains(response, "Old content.")

    def test_fetch_error_renders_friendly_message(self, fetch):
        fetch.side_effect = CrawlError("Could not reach the site. Check the URL and try again.")
        response = self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Could not reach the site.")

    def test_empty_text_shows_error(self, fetch):
        fetch.return_value = ("", "", False)
        response = self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        self.assertContains(response, "No text content found on this page.")

    def test_js_rendered_page_shows_specific_error(self, fetch):
        fetch.return_value = ("", "", True)
        response = self.client.post(reverse("crawler:home"), {"url": "http://8.8.8.8/"})
        self.assertContains(response, "JavaScript")


class DownloadViewTests(SimpleTestCase):
    def test_txt_download(self):
        response = self.client.post(
            reverse("crawler:download_txt"), {"text": "Hello\nWorld", "filename": "My Page"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain; charset=utf-8")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertTrue(response.content.startswith(b"\xef\xbb\xbf"))  # UTF-8 BOM
        self.assertIn("Hello", response.content.decode("utf-8-sig"))

    def test_txt_filename_is_sanitized(self):
        response = self.client.post(
            reverse("crawler:download_txt"), {"text": "x", "filename": "a/b\\c:*?\"<>|"}
        )
        filename = response["Content-Disposition"].split('filename="')[1].rstrip('"')
        self.assertNotIn("/", filename)
        self.assertNotIn("\\", filename)
        self.assertTrue(filename.endswith(".txt"))

    def test_docx_download(self):
        response = self.client.post(
            reverse("crawler:download_docx"), {"text": "Hello\nWorld", "filename": "My Page"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertTrue(response.content.startswith(b"PK"))  # docx is a zip archive
        self.assertTrue(response["Content-Disposition"].endswith('.docx"'))

    def test_get_on_download_redirects_home(self):
        for name in ("crawler:download_txt", "crawler:download_docx"):
            response = self.client.get(reverse(name))
            self.assertRedirects(response, reverse("crawler:home"), fetch_redirect_response=False)
