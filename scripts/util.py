"""공통 도구: 접속, 날짜, 글자 정리, 파일 읽고 쓰기."""
import collections
import gzip
import html
import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlparse

import requests

KST = timezone(timedelta(hours=9))


def now_kst():
    return datetime.now(KST)


def today_kst():
    return now_kst().date()


def iso_now():
    return now_kst().isoformat(timespec="seconds")


def months_ago(n, base=None):
    base = base or today_kst()
    y, m = base.year, base.month - n
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, min(base.day, 28))


class SourceError(Exception):
    """이번 실행에서 그 출처를 읽지 못함."""

    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status


class QuotaError(SourceError):
    """사용 한도에 걸림(429·409 등). 이번 실행에서는 그 출처를 더 부르지 않는다."""


class Http:
    """출처(호스트)마다 간격을 두고 차례로 부르는 접속기."""

    def __init__(self, contact, intervals=None, timeout=60):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = (
            f"StatementPapersMonitor/1.0 (personal literature alert; mailto:{contact})")
        self.s.headers["Accept"] = "application/json"
        self.intervals = intervals or {}
        self.timeout = timeout
        self.last = {}
        self.calls = collections.Counter()
        fast = os.environ.get("FAST_TEST") == "1"
        self.scale = 0.0 if fast else 1.0

    def request(self, method, url, *, params=None, data=None, json_body=None, headers=None,
                tries=4, quota_statuses=(429,), ok_statuses=()):
        host = urlparse(url).netloc
        gap = self.intervals.get(host, 0.25) * self.scale
        last_err = SourceError("접속 실패")
        for attempt in range(tries):
            dt = time.monotonic() - self.last.get(host, 0.0)
            if dt < gap:
                time.sleep(gap - dt)
            self.last[host] = time.monotonic()
            self.calls[host] += 1
            try:
                r = self.s.request(method, url, params=params, data=data, json=json_body,
                                   headers=headers, timeout=self.timeout)
            except requests.RequestException as e:
                last_err = SourceError(f"접속 실패({type(e).__name__})")
                time.sleep(min(20, 2 * 2 ** attempt) * self.scale)
                continue
            if r.status_code in ok_statuses:
                return r
            if r.status_code in quota_statuses:
                ra = r.headers.get("Retry-After", "")
                delay = float(ra) if ra.replace(".", "", 1).isdigit() else 3 * 2 ** attempt
                last_err = QuotaError(f"사용 한도 초과(HTTP {r.status_code})", r.status_code)
                if r.status_code == 429 and attempt < tries - 1 and delay <= 60:
                    time.sleep(delay * self.scale)
                    continue
                raise last_err
            if r.status_code >= 500:
                last_err = SourceError(f"서버 오류(HTTP {r.status_code})", r.status_code)
                time.sleep(min(30, 3 * 2 ** attempt) * self.scale)
                continue
            if r.status_code >= 400:
                raise SourceError(f"요청 거절(HTTP {r.status_code}) {r.text[:160]}", r.status_code)
            return r
        raise last_err

    def get_json(self, url, **kw):
        r = self.request("GET", url, **kw)
        try:
            return r.json()
        except ValueError:
            raise SourceError("응답을 읽지 못함(JSON 아님)")

    def post_json(self, url, **kw):
        r = self.request("POST", url, **kw)
        try:
            return r.json()
        except ValueError:
            raise SourceError("응답을 읽지 못함(JSON 아님)")


# ── 글자 정리 ─────────────────────────────────────────────

_TITLE_RE = re.compile(r"<(?:jats:)?title[^>]*>\s*(.*?)\s*</(?:jats:)?title>", re.S | re.I)
_HEAD_RE = re.compile(r"<h[1-6][^>]*>\s*(.*?)\s*</h[1-6]>", re.S | re.I)
_BLOCK_RE = re.compile(r"</?(?:jats:)?(?:p|sec|list|list-item|div|br|abstract)\b[^>]*>", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_LEAD_LABEL_RE = re.compile(r"^\s*(?:abstract|summary|resumen|graphical abstract)\s*[:.]?\s*", re.I)


def _heading(m):
    t = _TAG_RE.sub("", m.group(1)).strip().rstrip(":").strip()
    if not t or t.lower() in ("abstract", "summary", "resumen"):
        return "\n\n"
    return f"\n\n{t}: "


def clean_markup(s):
    """JATS·HTML 꼬리표를 걷어 내고 읽기 좋은 문단으로 만든다."""
    if not s:
        return ""
    s = str(s)
    s = _TITLE_RE.sub(_heading, s)
    s = _HEAD_RE.sub(_heading, s)
    s = _BLOCK_RE.sub("\n\n", s)
    s = _TAG_RE.sub("", s)
    s = html.unescape(html.unescape(s))
    s = s.replace(" ", " ").replace(" ", " ").replace("\r", "")
    s = re.sub(r"[ \t\f\v]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"(: )\n+", r"\1", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    s = _LEAD_LABEL_RE.sub("", s, count=1).strip()
    return s


def clean_title(s):
    s = clean_markup(s)
    return re.sub(r"\s+", " ", s).strip()


def from_inverted_index(inv):
    """OpenAlex 초록(낱말→위치 목록)을 문장으로 되돌린다."""
    if not inv or not isinstance(inv, dict):
        return ""
    pos = []
    for word, idxs in inv.items():
        for i in idxs or ():
            if isinstance(i, int):
                pos.append((i, word))
    pos.sort()
    return " ".join(w for _, w in pos).strip()


def normalize_doi(doi):
    if not doi:
        return ""
    d = str(doi).strip()
    d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", d, flags=re.I)
    return d.strip().lower()


def date_from_parts(obj):
    """Crossref date-parts → ('2026-11-28', 'day') / ('2026-11', 'month') / ('2026', 'year')."""
    try:
        p = (obj or {}).get("date-parts", [[None]])[0]
    except (AttributeError, IndexError, TypeError):
        return "", ""
    if not p or p[0] is None:
        return "", ""
    p = [int(x) for x in p if x is not None]
    if len(p) >= 3:
        return f"{p[0]:04d}-{p[1]:02d}-{p[2]:02d}", "day"
    if len(p) == 2:
        return f"{p[0]:04d}-{p[1]:02d}", "month"
    return f"{p[0]:04d}", "year"


def parse_iso_date(s):
    if not s:
        return None
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        try:
            if len(s) >= 7:
                return date(int(s[:4]), int(s[5:7]), 1)
            return date(int(s[:4]), 1, 1)
        except ValueError:
            return None


# ── 파일 ─────────────────────────────────────────────

def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (ValueError, OSError) as e:
        print(f"! {path} 를 읽지 못해 새로 시작합니다: {e}")
        return default


def dump_json(obj, compact=False):
    if compact:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return json.dumps(obj, ensure_ascii=False, indent=1)


def write_if_changed(path, text):
    """내용이 같으면 쓰지 않는다(쓸데없는 커밋 줄이기). 바뀌었으면 True."""
    try:
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return False
    except FileNotFoundError:
        pass
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    return True


def load_gz_json(path, default):
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default
    except (OSError, ValueError, EOFError) as e:
        print(f"! 보관함 {path} 를 읽지 못해 비우고 시작합니다: {e}")
        return default


def save_gz_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def chunks(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]
