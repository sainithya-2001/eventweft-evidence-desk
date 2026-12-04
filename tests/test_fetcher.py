import gzip
import io

import pytest

from desk import fetcher, proposals
from desk.fetcher import FetchError

URL = "https://example.org/page"
BODY = "<html><head><title>x</title><script>var a=1</script></head><body><h1>Heading</h1><p>" + ("Readable sentence about the outage. " * 12) + "</p></body></html>"


def public(host, port):
    return ["93.184.216.34"]


class FakeResp:
    def __init__(self, status=200, body=BODY.encode(), headers=None):
        self.status, self._b, self._h = status, io.BytesIO(body), {"Content-Type": "text/html; charset=utf-8", **(headers or {})}

    def getheader(self, name, default=None):
        return self._h.get(name, default)

    def read(self, n=-1):
        return self._b.read(n)


class FakeConn:
    def close(self): pass


def opener_for(*responses, seen=None):
    it = iter(responses)

    def _open(scheme, host, port, ip, path, timeout):
        if seen is not None:
            seen.append((scheme, host, ip, path))
        return FakeConn(), next(it)
    return _open


def fetch(url=URL, listed=(URL,), resolver=public, opener=None):
    return fetcher.fetch(url, listed, resolver=resolver, opener=opener or opener_for(FakeResp()))


def code_of(**kw):
    with pytest.raises(FetchError) as e:
        fetch(**kw)
    return e.value.code


def test_fetch_extracts_text_and_hash():
    got = fetch()
    assert "Heading" in got.text and "var a=1" not in got.text
    assert len(got.content_hash) == 64


def test_url_not_on_watch_list_is_refused():
    assert code_of(url="https://other.example/", listed=(URL,)) == "not_on_watch_list"


@pytest.mark.parametrize("url", ["ftp://example.org/x", "file:///C:/Windows/win.ini", "javascript:alert(1)", "gopher://example.org/"])
def test_only_http_and_https(url):
    assert code_of(url=url, listed=(url,)) in ("bad_scheme", "bad_url")


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.9", "172.16.0.1", "169.254.169.254", "::1", "0.0.0.0", "fe80::1", "::ffff:127.0.0.1", "100.64.0.1"])
def test_private_and_loopback_addresses_are_refused(ip):
    assert code_of(resolver=lambda h, p: [ip]) == "private_address"


def test_one_private_answer_among_public_ones_refuses_the_host():
    assert code_of(resolver=lambda h, p: ["93.184.216.34", "10.0.0.1"]) == "private_address"


def test_localhost_url_is_refused_by_default_resolver():
    assert code_of(url="http://localhost:8080/x", listed=("http://localhost:8080/x",), resolver=fetcher.default_resolver) == "private_address"


def test_connection_uses_the_checked_address():
    seen = []
    fetch(opener=opener_for(FakeResp(), seen=seen))
    assert seen[0][2] == "93.184.216.34"


def test_redirect_to_private_address_is_refused():
    def resolver(host, port):
        return ["10.0.0.1"] if host == "internal.example" else ["93.184.216.34"]
    redirect = FakeResp(302, b"", {"Location": "http://internal.example/secret"})
    assert code_of(resolver=resolver, opener=opener_for(redirect)) == "private_address"


def test_redirect_limit():
    redirects = [FakeResp(302, b"", {"Location": "/next"}) for _ in range(10)]
    assert code_of(opener=opener_for(*redirects)) == "too_many_redirects"


def test_redirect_is_followed_when_public():
    got = fetch(opener=opener_for(FakeResp(301, b"", {"Location": "/moved"}), FakeResp()))
    assert got.final_url.endswith("/moved")


@pytest.mark.parametrize("status", [401, 403, 429, 451])
def test_blocked_pages_are_recorded_not_worked_around(status):
    assert code_of(opener=opener_for(FakeResp(status, b"nope"))) == "blocked"


def test_http_error():
    assert code_of(opener=opener_for(FakeResp(500, b"x"))) == "http_error"


def test_javascript_only_page_is_flagged():
    shell = b"<html><body><div id=root></div><script>render()</script><noscript>Enable JavaScript</noscript></body></html>"
    assert code_of(opener=opener_for(FakeResp(200, shell))) == "needs_javascript"


def test_size_cap():
    big = FakeResp(200, b"a" * (fetcher.MAX_BYTES + 10), {"Content-Type": "text/plain"})
    assert code_of(opener=opener_for(big)) == "too_large"


def test_gzip_bomb_is_capped():
    bomb = gzip.compress(b"a" * (fetcher.MAX_BYTES * 3))
    r = FakeResp(200, bomb, {"Content-Encoding": "gzip", "Content-Type": "text/plain"})
    assert code_of(opener=opener_for(r)) == "too_large"


def test_unsupported_type():
    assert code_of(opener=opener_for(FakeResp(200, b"%PDF", {"Content-Type": "application/pdf"}))) == "unsupported_type"


def test_timeout_is_enforced():
    t = iter([0.0, 0.0, 100.0, 100.0, 100.0])
    with pytest.raises(FetchError) as e:
        fetcher.fetch(URL, [URL], resolver=public, opener=opener_for(FakeResp()), now=lambda: next(t))
    assert e.value.code == "timeout"


def test_failure_is_recorded_on_the_watch_list_entry(conn):
    conn.execute("INSERT INTO watchlist(url,origin,added_at) VALUES(?,?,?)", (URL, "user", "2026-01-01T00:00:00+00:00"))
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError):
        proposals.fetch_and_store(conn, run, URL, resolver=public, opener=opener_for(FakeResp(403, b"")))
    row = conn.execute("SELECT * FROM watchlist WHERE url=?", (URL,)).fetchone()
    assert row["last_status"] == "blocked" and "Not worked around" in row["last_error"]
    assert conn.execute("SELECT code FROM run_log WHERE event='fetch_failed'").fetchone()["code"] == "blocked"


def test_success_stores_snapshot_with_time_and_hash(conn):
    conn.execute("INSERT INTO watchlist(url,origin,added_at) VALUES(?,?,?)", (URL, "user", "2026-01-01T00:00:00+00:00"))
    run = proposals.start_run(conn)["run_id"]
    got = proposals.fetch_and_store(conn, run, URL, resolver=public, opener=opener_for(FakeResp()))
    snap = conn.execute("SELECT * FROM snapshots WHERE id=?", (got["snapshot_id"],)).fetchone()
    assert snap["content_hash"] == got["content_hash"] and snap["fetched_at"] and "Heading" in snap["text"]
    assert conn.execute("SELECT last_status FROM watchlist").fetchone()[0] == "fetched"


def test_add_url_validation(conn):
    with pytest.raises(proposals.DeskError):
        proposals.add_url(conn, "ftp://x.example/")
    with pytest.raises(proposals.DeskError):
        proposals.add_url(conn, "not a url")
    proposals.add_url(conn, "https://example.org/a")
    with pytest.raises(proposals.DeskError) as e:
        proposals.add_url(conn, "https://example.org/a")
    assert e.value.code == "already_watched"
