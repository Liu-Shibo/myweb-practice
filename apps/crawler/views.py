"""Web crawler: fetch the text content of a public URL and offer downloads."""
import ipaddress
import re
import socket
from io import BytesIO
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup, UnicodeDammit
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from docx import Document

from .forms import CrawlForm

FETCH_TIMEOUT = 10
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
MAX_DISPLAY_CHARS = 5000
SESSION_KEY = "crawler_result"


class CrawlError(Exception):
    """Friendly, user-facing fetch failure."""


def _is_private_hostname(hostname: str) -> bool:
    """True when hostname resolves to a non-public address (SSRF guard).

    Hostnames that fail to resolve are not blocked here: requests will fail
    on them anyway, surfacing its own connection error to the user.
    """
    try:
        info = socket.getaddrinfo(hostname, None)
    except socket.gaierror:
        return False
    for entry in info:
        ip = ipaddress.ip_address(entry[4][0])
        if any(
            (
                ip.is_private,
                ip.is_loopback,
                ip.is_link_local,
                ip.is_reserved,
                ip.is_unspecified,
                ip.is_multicast,
            )
        ):
            return True
    return False


def _decode_html(response: requests.Response) -> str:
    """Decode raw bytes: trust the HTTP charset header first, then auto-detect."""
    declared = (response.encoding or "").lower()
    if declared and declared not in ("iso-8859-1", "ascii", "windows-1252"):
        try:
            return response.content.decode(declared)
        except (LookupError, UnicodeDecodeError):
            pass
    return UnicodeDammit(response.content).unicode_markup


def _extract_text(html: str):
    """Return (title, body, js_rendered) with boilerplate removed.

    js_rendered is a heuristic: no readable body text but the page does ship
    scripts — typical of client-side rendered pages.
    """
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    root = soup.body or soup  # fall back to the whole document for fragments
    has_script = root.find("script") is not None
    for tag in root(
        [
            "script", "style", "noscript", "nav", "footer", "header",
            "aside", "form", "iframe", "svg",
        ]
    ):
        tag.decompose()
    body = root.get_text(" ")
    body = re.sub(r"[ \t\r\f\v]+", " ", body)
    body = re.sub(r"\n\s*\n+", "\n\n", body)
    body = body.strip()
    return title, body, bool(has_script and not body)


def fetch_page(url: str):
    """Fetch url and return (title, text, js_rendered). Raises CrawlError on failure."""
    host = urlparse(url).hostname
    if not host or _is_private_hostname(host):
        raise CrawlError("Fetching private or local addresses is not allowed.")
    try:
        response = requests.get(url, timeout=FETCH_TIMEOUT, headers={"User-Agent": USER_AGENT})
    except requests.exceptions.Timeout:
        raise CrawlError("The request timed out. Please try again.")
    except requests.exceptions.RequestException:
        raise CrawlError("Could not reach the site. Check the URL and try again.")
    if response.status_code >= 400:
        raise CrawlError(
            f"The site responded with HTTP {response.status_code}. Check the URL and try again."
        )
    # Redirects are followed by requests; refuse if they landed on a private host.
    final_host = urlparse(response.url).hostname
    if final_host and _is_private_hostname(final_host):
        raise CrawlError("Fetching private or local addresses is not allowed.")
    content_type = response.headers.get("Content-Type", "")
    if "text/html" not in content_type.lower():
        raise CrawlError("The URL does not point to an HTML page.")
    return _extract_text(_decode_html(response))


def _build_stem(title: str, host: str) -> str:
    """Sanitized download filename stem: <title|host|page>_<timestamp>."""
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", title or host or "page").strip("-")
    return f"{base or 'page'}_{timezone.now().strftime('%Y%m%d-%H%M%S')}"


def _sanitize_stem(raw: str) -> str:
    """Re-sanitize a client-supplied filename stem (never trust the client)."""
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", raw).strip("-")
    return stem or "page"


def _page_context(form, saved, error=None):
    """Shared context builder: the form, an optional error, and the saved result."""
    context = {"form": form}
    if error:
        context["error"] = error
    if saved:
        text = saved["text"]
        context.update(
            {
                "page_title": saved["title"],
                "page_url": saved["url"],
                "page_text": text,
                "display_text": text[:MAX_DISPLAY_CHARS],
                "truncated": len(text) > MAX_DISPLAY_CHARS,
                "display_limit": MAX_DISPLAY_CHARS,
                "filename": saved["filename"],
            }
        )
    return context


def home(request):
    """Crawler page: POST fetches a URL, GET shows the form.

    The last successful result is kept in the session, so leaving the page
    and coming back still shows it (until replaced by a new successful fetch).
    """
    saved = request.session.get(SESSION_KEY)
    if request.method == "POST":
        form = CrawlForm(request.POST)
        if form.is_valid():
            url = form.cleaned_data["url"]
            if not urlparse(url).scheme:
                url = f"http://{url}"  # URLField assumes http when no scheme is typed
            try:
                title, text, js_rendered = fetch_page(url)
            except CrawlError as exc:
                return render(
                    request,
                    "crawler/crawl.html",
                    _page_context(form, saved, error=str(exc)),
                )
            if not text:
                if js_rendered:
                    error = (
                        "No text content found: this page appears to render its "
                        "content with JavaScript, which this crawler cannot run. "
                        "Try a page that serves plain HTML."
                    )
                else:
                    error = "No text content found on this page."
                return render(
                    request, "crawler/crawl.html", _page_context(form, saved, error=error)
                )
            request.session[SESSION_KEY] = {
                "url": url,
                "title": title or urlparse(url).hostname,
                "text": text,
                "filename": _build_stem(title, urlparse(url).hostname),
            }
            return redirect("crawler:home")
        return render(request, "crawler/crawl.html", _page_context(form, saved))
    return render(request, "crawler/crawl.html", _page_context(CrawlForm(), saved))


def download_txt(request):
    """Serve the fetched text as a TXT file (UTF-8 with BOM for Windows Notepad)."""
    if request.method != "POST":
        return redirect("crawler:home")
    text = request.POST.get("text", "")
    filename = f"{_sanitize_stem(request.POST.get('filename', ''))}.txt"
    response = HttpResponse(text.encode("utf-8-sig"), content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def download_docx(request):
    """Serve the fetched text as a Word (.docx) file."""
    if request.method != "POST":
        return redirect("crawler:home")
    document = Document()
    for line in request.POST.get("text", "").splitlines():
        document.add_paragraph(line)
    buf = BytesIO()
    document.save(buf)
    filename = f"{_sanitize_stem(request.POST.get('filename', ''))}.docx"
    response = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
