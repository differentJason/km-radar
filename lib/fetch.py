"""Fetch new items from the sources file.

Four source types (see templates/sources.example.yaml):
  feeds:  RSS / Atom feeds, including GitHub releases (.atom)
  arxiv:  arXiv API search queries
  pages:  blogs without a feed; every new article link on an index page is an item
  watch:  single pages or GitHub issues with no feed; reports when they change

Nothing is written to disk here. fetch_all() returns the new items plus the state
that *would* be saved; radar.py saves it only after the digest is written, so a failed
run (Claude logged out, no network, ...) never loses items.
"""
import hashlib
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from defusedxml import ElementTree as ET  # feeds are untrusted third-party XML

NS = {"a": "http://www.w3.org/2005/Atom"}
USER_AGENT = "km-radar/1.0 (+https://github.com/differentJason/km-radar)"


# ---------------------------------------------------------------- HTTP

class Http:
    """urllib with keep-alive, retries on throttling, optional proxy and CA bundle."""

    def __init__(self, timeout=20, retries=2, backoff=30, proxy=None, ca_bundle=None):
        self.timeout, self.retries, self.backoff = timeout, retries, backoff
        handlers = [urllib.request.HTTPSHandler(context=make_ssl_context(ca_bundle))]
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        self.opener = urllib.request.build_opener(*handlers)

    def get(self, url):
        for attempt in range(self.retries + 1):
            try:
                return self._get_once(url)
            except urllib.error.HTTPError as exc:
                # arXiv (and GitHub) answer 406/429/503 when busy: wait and retry.
                if attempt < self.retries and exc.code in (406, 429, 503):
                    time.sleep(self.backoff)
                    continue
                raise

    def _get_once(self, url):
        req = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            # urllib defaults to "Connection: close"; arXiv's edge answers 406 to that for
            # responses over a few KB. curl and requests send keep-alive and are fine.
            "Connection": "keep-alive",
        })
        with self.opener.open(req, timeout=self.timeout) as r:
            return r.read()


def make_ssl_context(ca_bundle=None):
    """Default system trust store; fall back to certifi when Python has no CA certs.

    python.org's macOS installer ships a Python with an empty trust store until you run
    "Install Certificates.command"; every HTTPS fetch then fails with
    CERTIFICATE_VERIFY_FAILED. certifi (in requirements.txt) fixes that silently.
    """
    if ca_bundle:
        return ssl.create_default_context(cafile=str(Path(ca_bundle).expanduser()))
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats().get("x509_ca", 0) == 0:
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            pass
    return ctx


def explain_error(exc):
    """Turn a fetch exception into one plain-English line."""
    if isinstance(exc, urllib.error.HTTPError):
        hints = {
            401: "needs a login now", 403: "refused the request (blocked or needs a login)",
            404: "page not found: the feed may have moved",
            406: "site was busy or rate-limited us", 410: "the feed was removed",
            429: "rate-limited us (too many requests)",
            500: "had a server error", 502: "had a server error", 503: "was temporarily down",
        }
        return f"HTTP {exc.code}: {hints.get(exc.code, 'unexpected response')}"
    reason = getattr(exc, "reason", exc)
    text = str(reason)
    if isinstance(reason, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in text:
        return ("SSL certificate could not be verified. Behind a company proxy? Set "
                "fetch.ca_bundle in config.yaml (see docs/TROUBLESHOOTING.md)")
    if isinstance(reason, socket.gaierror) or "Name or service not known" in text \
            or "nodename nor servname" in text:
        return "could not look up the site's address (offline, or DNS/proxy problem)"
    if isinstance(reason, (socket.timeout, TimeoutError)) or "timed out" in text:
        return "timed out"
    if isinstance(reason, ConnectionRefusedError) or "Connection refused" in text:
        return "connection refused (proxy or firewall?)"
    if isinstance(exc, ET.ParseError) or type(exc).__name__ == "ParseError":
        return "response was not a valid RSS/Atom feed (moved, or now behind a login page)"
    return f"{type(exc).__name__}: {text}"


def is_network_error(message):
    return message.startswith(("could not look up", "timed out", "connection refused"))


# ---------------------------------------------------------------- parsing

def strip_html(s):
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"&nbsp;|&#160;", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def safe_link(url):
    """Only http(s) links reach the digest: feeds are untrusted and could carry javascript: URLs."""
    url = (url or "").strip()
    return url if urllib.parse.urlsplit(url).scheme in ("http", "https") else ""


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)  # RSS (RFC 822)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))  # Atom (ISO 8601)
        except ValueError:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    if root.tag.endswith("feed"):  # Atom
        for e in root.findall("a:entry", NS):
            link = ""
            for l in e.findall("a:link", NS):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
                    break
            items.append({
                "title": strip_html(e.findtext("a:title", "", NS)),
                "link": link,
                "date": parse_date(e.findtext("a:updated", "", NS) or e.findtext("a:published", "", NS)),
                "summary": strip_html(e.findtext("a:summary", "", NS) or e.findtext("a:content", "", NS)),
            })
    elif root.tag.endswith("rss") or root.tag.endswith("RDF"):  # RSS 2.0 / 1.0
        for e in root.iter():
            if not e.tag.endswith("item"):
                continue
            def txt(*names):
                for n in names:
                    v = e.findtext(n)
                    if v:
                        return v
                return ""
            items.append({
                "title": strip_html(txt("title", "{http://purl.org/rss/1.0/}title")),
                "link": txt("link", "{http://purl.org/rss/1.0/}link").strip(),
                "date": parse_date(txt("pubDate", "{http://purl.org/dc/elements/1.1/}date")),
                "summary": strip_html(txt("description", "{http://purl.org/rss/1.0/}description",
                                          "{http://purl.org/rss/1.0/modules/content/}encoded")),
            })
    else:
        raise ET.ParseError(f"not RSS or Atom (root element <{root.tag}>)")
    return items


def parse_links(html, base_url, pattern):
    """Feedless blogs: every article link on the index page that matches `pattern`."""
    best = {}
    for href, inner in re.findall(r'<a\b[^>]*?href="([^"#?]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        url = safe_link(urllib.parse.urljoin(base_url, href))
        if not url or not re.search(pattern, url) or url.rstrip("/") == base_url.rstrip("/"):
            continue
        text = strip_html(inner)
        if len(text) > len(best.get(url, "")):
            best[url] = text
    items = []
    for url, text in best.items():
        slug = url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
        items.append({"title": text if len(text) >= 8 else slug, "link": url, "date": None, "summary": ""})
    return items


def watch_fingerprint(body, spec):
    """What we compare between runs for a `watch:` source: (hash, human-readable fields)."""
    fields = spec.get("json_fields")
    if fields:
        data = json.loads(body)
        values = {f: data.get(f) for f in fields}
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest(), values
    text = strip_html(body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
    if spec.get("ignore_pattern"):
        text = re.sub(spec["ignore_pattern"], "", text)
    return hashlib.sha256(text.encode()).hexdigest(), None


# ---------------------------------------------------------------- state

def load_json(path, default):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        print(f"[fetch] WARNING: {path} is corrupt; starting it fresh", file=sys.stderr)
        return default


class State:
    """Everything kept between runs, in the state/ folder."""

    def __init__(self, state_dir):
        self.dir = Path(state_dir)
        self.seen = set(load_json(self.dir / "seen.json", []))
        self.baselined = set(load_json(self.dir / "baselines.json", []))
        self.watch = load_json(self.dir / "watch.json", {})
        self.health = load_json(self.dir / "source-health.json", {})

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        for name, data in (("seen.json", sorted(self.seen)), ("baselines.json", sorted(self.baselined)),
                           ("watch.json", self.watch), ("source-health.json", self.health)):
            tmp = self.dir / (name + ".tmp")
            tmp.write_text(json.dumps(data, indent=1))
            tmp.replace(self.dir / name)  # atomic: a crash never leaves half a file


# ---------------------------------------------------------------- main entry

def fetch_all(sources_cfg, state, opts, http=None, log=None):
    """Fetch every source. Mutates `state` in memory only (caller decides whether to save).

    opts: max_age_days, summary_chars, arxiv_spacing_seconds, arxiv_max_results,
          warn_after_failures, today (YYYY-MM-DD)
    Returns {"items", "errors", "warnings", "sources_total", "sources_failed"}.
    """
    log = log or (lambda msg: print(f"[fetch] {msg}", file=sys.stderr))
    http = http or Http()
    cutoff = datetime.now(timezone.utc) - timedelta(days=opts.get("max_age_days", 3))
    summary_chars = opts.get("summary_chars", 700)
    today = opts.get("today") or datetime.now().date().isoformat()
    out, errors = [], []
    total = 0

    def record(name, url, exc=None):
        h = state.health.setdefault(name, {"failures": 0})
        if exc is None:
            h.update(failures=0, last_ok=today)
            h.pop("last_error", None)
            return
        msg = explain_error(exc)
        h["failures"] = h.get("failures", 0) + 1
        h["last_error"] = msg
        errors.append({"source": name, "url": url, "error": msg})
        log(f"FAILED {name}: {msg}")

    feed_sources = [(f["name"], f["url"], [k.lower() for k in f.get("keywords") or []])
                    for f in sources_cfg.get("feeds") or []]
    for q in sources_cfg.get("arxiv") or []:
        url = ("https://export.arxiv.org/api/query?search_query="
               + urllib.parse.quote_plus(f"all:{q}")
               + f"&sortBy=submittedDate&max_results={opts.get('arxiv_max_results', 15)}")
        feed_sources.append((f"arXiv: {q}", url, []))

    first_arxiv = True
    for name, url, keywords in feed_sources:
        total += 1
        if "arxiv.org" in url:
            # arXiv asks for >= 3 s between calls; bursts at 3-5 s still drew 406s.
            if not first_arxiv:
                time.sleep(opts.get("arxiv_spacing_seconds", 8))
            first_arxiv = False
        try:
            items = parse_feed(http.get(url))
        except Exception as exc:  # network, HTTP, parse: report and keep going
            record(name, url, exc)
            continue
        record(name, url)
        for it in items:
            key = it["link"] or it["title"]
            if not key or key in state.seen:
                continue
            if it["date"] and it["date"] < cutoff:
                continue
            if keywords:
                hay = f'{it["title"]} {it["summary"]}'.lower()
                if not any(k in hay for k in keywords):
                    continue
            out.append({"source": name, "title": it["title"], "link": safe_link(it["link"]),
                        "date": it["date"].date().isoformat() if it["date"] else None,
                        "summary": it["summary"][:summary_chars]})
            state.seen.add(key)

    for pg in sources_cfg.get("pages") or []:
        total += 1
        name = pg["name"]
        try:
            items = parse_links(http.get(pg["url"]).decode("utf-8", "replace"), pg["url"], pg["link_pattern"])
        except Exception as exc:
            record(name, pg["url"], exc)
            continue
        record(name, pg["url"])
        first_sight = name not in state.baselined
        for it in items:
            if it["link"] in state.seen:
                continue
            state.seen.add(it["link"])
            if not first_sight:  # first sight only records links, so old posts don't flood you
                out.append({"source": name, "title": it["title"], "link": it["link"],
                            "date": None, "summary": "(title and link only: this blog has no feed)"})
        if first_sight:
            state.baselined.add(name)
            log(f"baselined {name} ({len(items)} existing links; new ones appear from the next run)")

    for w in sources_cfg.get("watch") or []:
        total += 1
        name = w["name"]
        try:
            digest_hash, values = watch_fingerprint(http.get(w["url"]), w)
        except Exception as exc:
            record(name, w["url"], exc)
            continue
        record(name, w["url"])
        prev = state.watch.get(name)
        state.watch[name] = {"hash": digest_hash, "values": values, "checked": today}
        if prev is None:
            log(f"baselined watch {name}")
            continue
        if prev.get("hash") == digest_hash:
            continue
        changed = ""
        if values and prev.get("values"):
            diffs = [f"{k}: {prev['values'].get(k)} -> {v}" for k, v in values.items()
                     if prev["values"].get(k) != v]
            changed = " Changed: " + "; ".join(diffs) + "."
        out.append({"source": name, "title": f"{name} changed since {prev.get('checked', 'last check')}",
                    "link": w.get("link") or w["url"], "date": today,
                    "summary": (w.get("note", "") + changed).strip()
                               or "The page content changed; open it to see what is new."})

    # Forget health records for sources that were removed from sources.yaml.
    current = {n for n, _, _ in feed_sources} | {p["name"] for p in sources_cfg.get("pages") or []} \
        | {w["name"] for w in sources_cfg.get("watch") or []}
    for gone in set(state.health) - current:
        del state.health[gone]

    warn_after = opts.get("warn_after_failures", 3)
    warnings = [f"{name} has failed {h['failures']} runs in a row ({h.get('last_error', '?')}). "
                f"The feed may have moved: check its URL in sources.yaml."
                for name, h in sorted(state.health.items())
                if h.get("failures", 0) >= warn_after]
    return {"items": out, "errors": errors, "warnings": warnings,
            "sources_total": total, "sources_failed": len(errors)}
