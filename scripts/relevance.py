"""진술분석 관련도 판별.

config.json 의 topics 에 적힌 핵심어를 제목·초록에서 찾아 점수를 매긴다.

핵심어 적는 법
  - 띄어쓰기와 하이픈(-)은 같게 본다: "criteria-based content analysis" = "criteria based content analysis"
  - 끝에 * 를 붙이면 뒤에 무엇이 와도 된다: "interview*" → interview, interviews, interviewing, interviewer
  - 전부 대문자인 낱말(CBCA, SVA, SCAN …)은 대소문자를 구분한다(일반 낱말 scan 과 헷갈리지 않게).
  - "A && B" 는 같은 칸(제목 또는 초록)에 A 와 B 가 함께 나와야 한다.
  - "A && B|C" 처럼 | 로 나열하면 그중 하나만 있으면 된다.
"""
import re
import unicodedata

# 핵심어 한 개가 한 칸에서 잡힐 때 더하는 점수 (제목, 초록)
WEIGHTS = {"strong": (5, 3), "related": (2, 1)}
TOPIC_CAP = 20      # 주제 하나가 낼 수 있는 최대 점수
TOPIC_MIN = 3       # 주제 꼬리표를 붙이는 최소 점수
LEVELS = ((15, 3), (8, 2), (0, 1))   # 점수 → 관련도 단계(3 핵심, 2 높음, 1 관련)

_DASHES = "‐‑‒–—―−­"


def norm_text(s):
    s = unicodedata.normalize("NFKC", s or "")
    for d in _DASHES:
        s = s.replace(d, "-")
    return s.replace("’", "'").replace("‘", "'").replace("ʼ", "'")


def _alt_regex(alt):
    alt = norm_text(alt).strip()
    if not alt:
        return None
    letters = re.sub(r"[^A-Za-z]", "", alt)
    case_sensitive = bool(letters) and letters.isupper() and len(letters) >= 2
    parts = []
    for tok in re.split(r"[\s\-]+", alt):
        if not tok:
            continue
        star = tok.endswith("*")
        core = tok.rstrip("*")
        esc = re.escape(core).replace("'", "'?")
        parts.append(esc + (r"\w*" if star else ""))
    if not parts:
        return None
    # 낱말 사이에는 띄어쓰기나 하이픈이 하나 이상 있어야 한다
    body = r"[\s\-]+".join(parts) if len(parts) > 1 else parts[0]
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(r"(?<![\w])" + body + r"(?![\w])", flags)


class Pattern:
    """config 의 핵심어 한 줄."""

    def __init__(self, spec):
        self.label = spec.strip()
        self.parts = []
        for part in self.label.split("&&"):
            alts = [rx for rx in (_alt_regex(a) for a in part.split("|")) if rx is not None]
            if alts:
                self.parts.append(alts)

    def find(self, text):
        """모든 조각이 text 에 있으면 잡힌 글자들을, 아니면 None."""
        if not text or not self.parts:
            return None
        got = []
        for alts in self.parts:
            hit = None
            for rx in alts:
                m = rx.search(text)
                if m:
                    hit = m.group(0)
                    break
            if hit is None:
                return None
            got.append(hit)
        return got


class Scorer:
    def __init__(self, cfg):
        self.topics = []
        for t in cfg.get("topics", []):
            self.topics.append({
                "id": t["id"], "name": t.get("name", t["id"]),
                "strong": [Pattern(p) for p in t.get("strong", []) if p.strip()],
                "related": [Pattern(p) for p in t.get("related", []) if p.strip()],
            })
        self.penalties = [(Pattern(p["pattern"]), float(p.get("weight", -1)))
                          for p in cfg.get("penalties", []) if p.get("pattern")]
        prefixes = [re.escape(norm_text(x).strip()) for x in cfg.get("exclude_title_prefixes", []) if x.strip()]
        self.exclude_rx = re.compile(r"^\W*(?:" + "|".join(prefixes) + r")", re.I) if prefixes else None

    def excluded_title(self, title):
        t = norm_text(title).strip()
        if not t:
            return True
        return bool(self.exclude_rx and self.exclude_rx.search(t))

    def score(self, title, abstract="", keywords=()):
        t = norm_text(title)
        a = norm_text((abstract or "") + ("\n" + "; ".join(keywords) if keywords else ""))
        has_abs = bool(a.strip())
        total = 0.0
        topics = []
        hits, rhits, why = [], [], []
        title_strong = False
        for tp in self.topics:
            ts = 0.0
            for kind in ("strong", "related"):
                wt, wa = WEIGHTS[kind]
                for p in tp[kind]:
                    mt = p.find(t)
                    ma = p.find(a) if has_abs else None
                    bucket = hits if kind == "strong" else rhits
                    if mt:
                        ts += wt
                        bucket.append(mt[0])
                        rhits.extend(mt[1:])      # && 로 붙인 맥락 낱말은 약하게 표시
                        why.append((wt, " + ".join(mt), "제목", kind))
                        if kind == "strong":
                            title_strong = True
                    if ma:
                        ts += wa
                        bucket.append(ma[0])
                        rhits.extend(ma[1:])
                        if not mt:
                            why.append((wa, " + ".join(ma), "초록", kind))
            ts = min(ts, TOPIC_CAP)
            if ts >= TOPIC_MIN:
                topics.append((ts, tp["id"]))
            total += ts
        for p, w in self.penalties:
            if p.find(t) or (has_abs and p.find(a)):
                total += w
        topics.sort(key=lambda x: -x[0])
        # 형광 표시용 낱말: 대소문자 무시하고 중복 제거(강한 핵심어 먼저)
        def uniq_of(lst, seen):
            out = []
            for h in lst:
                k = h.lower()
                if k not in seen and len(h) >= 2:
                    seen.add(k)
                    out.append(h)
            return out
        seen = set()
        uniq = uniq_of(hits, seen)
        runiq = uniq_of(rhits, seen)
        why.sort(key=lambda x: (-x[0], x[2] != "제목"))
        why_out, seen_w = [], set()
        for w, text, where, kind in why:
            k = (text.lower(), where)
            if k in seen_w or any(text.lower() in o["t"].lower() for o in why_out):
                continue
            seen_w.add(k)
            why_out.append({"t": text, "w": where, "k": "s" if kind == "strong" else "r"})
            if len(why_out) >= 5:
                break
        return {
            "score": round(total, 1),
            "topics": [tid for _, tid in topics],
            "hits": uniq[:16],
            "rhits": runiq[:12],
            "why": why_out,
            "title_strong": title_strong,
        }


def level_of(score):
    for cut, lv in LEVELS:
        if score >= cut:
            return lv
    return 1
