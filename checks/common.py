"""Helpers shared by the checks that read the built site (dist/)."""
import html
import re
from pathlib import Path

_META_REFRESH = re.compile(r"<meta\b[^>]*\brefresh\b[^>]*>", re.I)
_REFRESH_URL = re.compile(r"url=['\"]?([^\"'>\s]+)", re.I)
_DROP = re.compile(r"(?is)<(script|style|template)\b[^>]*>.*?</\1>")
_TAG = re.compile(r"(?s)<[^>]+>")
_INLINE = re.compile(r"(?is)</?(?:a|abbr|b|code|em|i|small|span|strong|sub|sup)(?=[\s/>])[^>]*>")
_ATTR = re.compile(
    r"""(?is)\b(?:alt|title|aria-label|content)\s*=\s*(?:"([^"]*)"|'([^']*)')"""
    r"""|\bhref\s*=\s*(?:"(tel:[^"]*)"|'(tel:[^']*)')"""
)
_LDJSON = re.compile(
    r"""(?is)<script\b[^>]*\btype\s*=\s*["']?application/ld\+json["']?[^>]*>(.*?)</script>"""
)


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


_BLOCK_END = re.compile(r"(?i)</(?:p|li|h[1-6]|td|dd|dt|summary|div)\s*>")


def visible_text(text, block_breaks=False):
    """Visible text of a page. With block_breaks=True every closing block tag
    also ends a sentence (". "), for checks that reason about sentences."""
    t = _DROP.sub(" ", text)
    if block_breaks:
        t = _BLOCK_END.sub(lambda m: m.group(0) + ". ", t)
    t = _INLINE.sub("", t)
    t = _TAG.sub(" ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def attribute_text(text):
    """Text that is not visible but still published: some attribute values,
    tel: links and the raw bodies of JSON-LD blocks."""
    parts = [m.group(1).strip() for m in _LDJSON.finditer(text)]
    for m in _ATTR.finditer(_DROP.sub(" ", text)):
        v = next(g for g in m.groups() if g is not None)
        parts.append(html.unescape(v))
    return " ".join(parts)
