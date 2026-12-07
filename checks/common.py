"""Helpers shared by the checks that read the built site (dist/)."""
import html
import re
from pathlib import Path

_META_REFRESH = re.compile(r"<meta\b[^>]*\brefresh\b[^>]*>", re.I)
_REFRESH_URL = re.compile(r"url=([^\"'>\s]+)", re.I)
_DROP = re.compile(r"(?is)<(script|style|template)\b[^>]*>.*?</\1>")
_TAG = re.compile(r"(?s)<[^>]+>")


def html_files(root):
    return sorted(Path(root).rglob("*.html"))


def redirect_target(text):
    """Return the URL of a meta-refresh redirect stub, or None for a real page."""
    m = _META_REFRESH.search(text)
    if not m:
        return None
    u = _REFRESH_URL.search(m.group(0))
    return u.group(1) if u else None


def content_pages(root):
    return [p for p in html_files(root) if redirect_target(p.read_text(encoding="utf-8")) is None]


def url_path(root, file):
    rel = Path(file).relative_to(root)
    if rel.name == "index.html":
        parent = rel.parent.as_posix()
        return "/" if parent == "." else f"/{parent}/"
    return "/" + rel.as_posix()


def visible_text(text):
    t = _DROP.sub(" ", text)
    t = _TAG.sub(" ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()
