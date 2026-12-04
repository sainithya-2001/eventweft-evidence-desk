"""Safe page fetching: watch-list URLs only, public addresses only, capped, never worked around."""
from __future__ import annotations

import gzip
import hashlib
import http.client
import ipaddress
import socket
import ssl
import time
import zlib
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import Callable, Iterable
from urllib.parse import urljoin, urlsplit

MAX_BYTES = 2 * 1024 * 1024
TOTAL_TIMEOUT = 20.0
MAX_REDIRECTS = 5
MIN_TEXT_CHARS = 200
BLOCKED_STATUSES = (401, 403, 429, 451)
ACCEPTED_TYPES = ("text/html", "application/xhtml+xml", "text/plain")
USER_AGENT = "EventweftEvidenceDesk/0.1 (read-only evidence check; human-reviewed)"

Resolver = Callable[[str, int], Iterable[str]]


class FetchError(Exception):
    """A fetch that did not produce a usable page. `code` is stable; `message` is for people."""

    def __init__(self, code: str, message: str, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status  # set when the site answered with an HTTP error status


@dataclass
class Fetched:
    url: str
    final_url: str
    http_status: int
    content_type: str
    text: str
    content_hash: str
    truncated: bool


def default_resolver(host: str, port: int) -> list[str]:
    return [info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]


def validate_url(url: str) -> tuple[str, str, int]:
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https"):
        raise FetchError("bad_scheme", "only http and https URLs can be fetched")
    if not parts.hostname:
        raise FetchError("bad_url", "the URL has no host")
    if parts.username or parts.password:
        raise FetchError("bad_url", "URLs with embedded credentials are refused")
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        raise FetchError("bad_url", "the URL has an invalid port") from None
    return parts.scheme, parts.hostname, port


def public_address(host: str, port: int, resolver: Resolver) -> str:
    """Return one checked address for host. Refuse the host if ANY resolved address is not public."""
    try:
        addrs = list(resolver(host, port))
    except OSError as exc:
        raise FetchError("dns_failed", f"could not resolve {host}: {exc}") from None
    if not addrs:
        raise FetchError("dns_failed", f"no address for {host}")
    for a in addrs:
        ip = ipaddress.ip_address(a.split("%")[0])
        mapped = getattr(ip, "ipv4_mapped", None)
        if mapped is not None:
            ip = mapped
        if not ip.is_global:
            raise FetchError("private_address", f"{host} resolves to a non-public address ({a}); refused")
    return addrs[0]


class _PinnedHTTPConnection(http.client.HTTPConnection):
    """Dials the address that was checked, not whatever DNS says the second time."""

    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout)
        self._ip = ip

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, port, ip, timeout):
        super().__init__(host, port, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self):
        raw = socket.create_connection((self._ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


def _default_open(scheme, host, port, ip, path, timeout):
    cls = _PinnedHTTPSConnection if scheme == "https" else _PinnedHTTPConnection
    conn = cls(host, port, ip, timeout)
    conn.request("GET", path, headers={
        "User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
        "Accept-Encoding": "gzip, deflate", "Connection": "close",
    })
    return conn, conn.getresponse()


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "head"}
    BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table",
             "section", "article", "blockquote", "header", "footer", "main", "pre", "hr", "dd", "dt"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(html: str) -> str:
    p = _TextExtractor()
    p.feed(html)
    p.close()
    lines = (" ".join(line.split()) for line in "".join(p.parts).splitlines())
    return "\n".join(line for line in lines if line)


def _decode_body(raw: bytes, encoding: str | None) -> bytes:
    enc = (encoding or "").lower()
    try:
        if enc == "gzip":
            return gzip.decompress(raw)[: MAX_BYTES + 1]
        if enc == "deflate":
            return zlib.decompressobj().decompress(raw, MAX_BYTES + 1)
    except (OSError, zlib.error, EOFError):
        raise FetchError("bad_encoding", "the page body could not be decompressed") from None
    return raw


def fetch(url: str, watchlist_urls: Iterable[str], *, resolver: Resolver = default_resolver,
          opener=_default_open, now: Callable[[], float] = time.monotonic) -> Fetched:
    if url not in set(watchlist_urls):
        raise FetchError("not_on_watch_list", "this URL is not on the watch list; add it in the Desk UI first")
    deadline = now() + TOTAL_TIMEOUT
    current = url
    for _hop in range(MAX_REDIRECTS + 1):
        scheme, host, port = validate_url(current)
        ip = public_address(host, port, resolver)
        remaining = deadline - now()
        if remaining <= 0:
            raise FetchError("timeout", f"gave up after {TOTAL_TIMEOUT:.0f} seconds")
        parts = urlsplit(current)
        path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
        try:
            conn, resp = opener(scheme, host, port, ip, path, min(remaining, TOTAL_TIMEOUT))
        except (TimeoutError, socket.timeout):
            raise FetchError("timeout", f"timed out connecting to {host}") from None
        except (OSError, http.client.HTTPException, ssl.SSLError) as exc:
            raise FetchError("connect_failed", f"could not fetch {host}: {exc}") from None
        try:
            status = resp.status
            if status in (301, 302, 303, 307, 308):
                location = resp.getheader("Location")
                if not location:
                    raise FetchError("bad_redirect", f"HTTP {status} without a Location header", status)
                current = urljoin(current, location)
                continue
            if status in BLOCKED_STATUSES:
                raise FetchError("blocked", f"HTTP {status}: the site refused the request. Not worked around.", status)
            if status != 200:
                raise FetchError("http_error", f"HTTP {status}", status)
            ctype = (resp.getheader("Content-Type") or "").split(";")[0].strip().lower()
            if ctype not in ACCEPTED_TYPES:
                raise FetchError("unsupported_type", f"content type {ctype or 'unknown'} is not supported")
            chunks, total, truncated = [], 0, False
            while True:
                if now() > deadline:
                    raise FetchError("timeout", f"gave up after {TOTAL_TIMEOUT:.0f} seconds")
                try:
                    chunk = resp.read(65536)
                except (TimeoutError, socket.timeout):
                    raise FetchError("timeout", "the site stopped sending data") from None
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > MAX_BYTES:
                    raise FetchError("too_large", f"the page is larger than {MAX_BYTES // 1024 // 1024} MiB")
            body = _decode_body(b"".join(chunks), resp.getheader("Content-Encoding"))
            if len(body) > MAX_BYTES:
                raise FetchError("too_large", f"the page is larger than {MAX_BYTES // 1024 // 1024} MiB")
            charset = "utf-8"
            ct_header = resp.getheader("Content-Type") or ""
            if "charset=" in ct_header.lower():
                charset = ct_header.lower().split("charset=")[1].split(";")[0].strip().strip('"') or "utf-8"
            try:
                html = body.decode(charset, errors="replace")
            except LookupError:
                html = body.decode("utf-8", errors="replace")
            text = html_to_text(html) if ctype != "text/plain" else "\n".join(l.strip() for l in html.splitlines() if l.strip())
            if len(text) < MIN_TEXT_CHARS:
                raise FetchError("needs_javascript",
                                 f"only {len(text)} characters of readable text: the page is blocked or needs JavaScript. Not worked around.")
            return Fetched(url, current, status, ctype, text, hashlib.sha256(text.encode("utf-8")).hexdigest(), truncated)
        finally:
            try:
                conn.close()
            except Exception:  # noqa: BLE001 - closing must never mask the real error
                pass
    raise FetchError("too_many_redirects", f"more than {MAX_REDIRECTS} redirects")
