"""DeepL 로 논문 제목·초록을 한국어로 옮겨 papers.json 에 함께 저장한다.

무료 한도(DeepL API Free: 한 달 50만 자)를 아껴 쓰는 순서
  1. 이번에 새로 실린 논문(최근 14일)의 제목 → 초록
  2. 지난 논문의 제목(짧아서 먼저 모두)
  3. 지난 논문의 초록(최신순). 단, 새 논문 몫(keep_for_new_papers)은 남겨 둔다.
남는 것은 다음 실행·다음 달에 이어서 번역한다. 원문이 바뀌면(초록이 늦게 채워지는 등) 그 부분만 다시 번역한다.
"""
import hashlib
import re
from datetime import timedelta

from util import QuotaError, SourceError, parse_iso_date

EN_WORDS = re.compile(r"\b(the|of|and|in|to|for|with|on|an?|is|are|was|were|from|by|this|that|we|our)\b", re.I)
ES_WORDS = re.compile(r"\b(el|la|los|las|del|que|y|para|con|por|una|según|sobre|se|su|sus|es|al|lo)\b", re.I)
ES_MARKS = re.compile(r"[áéíóúñ¿¡]", re.I)
NEW_DAYS = 14
CHUNK_TEXTS = 40
CHUNK_CHARS = 60000


def short_hash(s):
    return hashlib.sha1((s or "").encode("utf-8")).hexdigest()[:10]


def is_english(text):
    return len(EN_WORDS.findall(text)) >= len(ES_WORDS.findall(text)) + 2 * len(ES_MARKS.findall(text))


def paragraphs(text):
    return [x.strip() for x in re.split(r"\n{2,}", text or "") if x.strip()]


class Translator:
    def __init__(self, client, cfg, state, status, today, new_dois, say):
        self.client = client
        self.tcfg = cfg.get("translation") or {}
        self.state = state
        self.status = status
        self.today = today
        self.new_dois = set(new_dois)
        self.say = say
        self.done_titles = self.done_abs = 0
        self.waiting = 0
        self.spent = 0
        self.usage = None
        self.glossary_id = None
        self.glossary_ok = True

    # ── 용어집 ──
    def ensure_glossary(self):
        entries = self.tcfg.get("glossary") or {}
        rows = []
        for src, dst in entries.items():
            src, dst = str(src).strip(), str(dst).strip()
            if src and dst and not any(c in src + dst for c in "\t\n\r"):
                rows.append((src, dst))
        if not rows:
            return None
        tsv = "\n".join(f"{s}\t{d}" for s, d in rows)
        h = short_hash(tsv)
        g = self.state.get("deepl_glossary") or {}
        if g.get("hash") == h and g.get("id"):
            return g["id"]
        gid = ready = None
        try:
            gid, ready = self.client.create_glossary(f"statement-papers-{h}", tsv)
        except SourceError as e:
            if e.status == 400:  # 대소문자만 다른 항목을 중복으로 볼 수 있어 하나씩만 남기고 다시
                seen, dedup = set(), []
                for s, d in rows:
                    if s.lower() not in seen:
                        seen.add(s.lower())
                        dedup.append((s, d))
                try:
                    gid, ready = self.client.create_glossary(
                        f"statement-papers-{h}", "\n".join(f"{s}\t{d}" for s, d in dedup))
                except SourceError as e2:
                    self.say(f"    용어집을 만들지 못해 용어집 없이 번역합니다: {e2}")
            else:
                self.say(f"    용어집을 만들지 못해 용어집 없이 번역합니다: {e}")
        if not gid:
            return None
        if g.get("id") and g["id"] != gid:
            try:
                self.client.delete_glossary(g["id"])
            except SourceError:
                pass
        self.state["deepl_glossary"] = {"id": gid, "hash": h}
        self.say(f"    전문용어 용어집 {len(rows)}개 항목 준비")
        return gid if ready else None

    # ── 실행 ──
    def _is_new(self, p):
        """최근 두 달 안에 나온 논문 가운데 이번에(또는 2주 안에) 새로 실린 것. 처음 훑어 온 지난 논문은 제외."""
        if (p.get("date") or "") < (self.today - timedelta(days=60)).isoformat():
            return False
        if p["doi"] in self.new_dois:
            return True
        d = parse_iso_date((p.get("first_seen") or "")[:10])
        return bool(d and (self.today - d) <= timedelta(days=NEW_DAYS))

    def run(self, papers):
        if self.tcfg.get("enabled") is False:
            self.status.set("deepl", "idle", "config.json 에서 번역을 꺼 둠")
            return
        if not self.client.api_key:
            self.status.set("deepl", "idle", "DeepL 키가 없어 번역하지 않음")
            self.status.note("DeepL 무료 키를 등록하면 제목·초록이 한국어로 번역되어 보입니다(README 5단계).")
            return
        items = sorted(papers.values(), key=lambda p: (p.get("date") or "", p.get("first_seen") or ""), reverse=True)
        need_t = [p for p in items if p.get("title") and (p.get("ko_h") or {}).get("t") != short_hash(p["title"])]
        need_a = [p for p in items if p.get("abstract") and (p.get("ko_h") or {}).get("a") != short_hash(p["abstract"])]
        if not need_t and not need_a:
            self.status.set("deepl", "ok", "번역할 새 글 없음")
            return
        try:
            used, limit = self.client.usage()
        except QuotaError:
            self.status.set("deepl", "warn", "DeepL 사용 한도에 걸려 이번에는 번역하지 못함")
            return
        except SourceError as e:
            self.status.set("deepl", "warn", self._err_msg(e))
            return
        self.usage = {"count": used, "limit": limit}
        remaining = (limit - used) if limit else 10 ** 9
        floor_new = int(self.tcfg.get("keep_free_chars", 3000))
        floor_old = max(floor_new, int(self.tcfg.get("keep_for_new_papers", 60000)))
        cap = int(self.tcfg.get("max_chars_per_run", 200000))
        target = self.tcfg.get("target_lang", "KO")

        queue = ([(p, "t") for p in need_t if self._is_new(p)] + [(p, "a") for p in need_a if self._is_new(p)]
                 + [(p, "t") for p in need_t if not self._is_new(p)] + [(p, "a") for p in need_a if not self._is_new(p)])
        picked, planned, quota_short = [], 0, False
        for p, f in queue:
            text = p["title"] if f == "t" else p["abstract"]
            cost = len(text)
            floor = floor_new if self._is_new(p) else floor_old
            if planned + cost > cap:
                self.waiting += 1
                continue
            if remaining - planned - cost < floor:
                self.waiting += 1
                quota_short = True
                continue
            planned += cost
            picked.append((p, f, text))
        self.say(f"■ 한국어 번역(DeepL): 제목 {sum(f == 't' for _, f, _ in picked)}건 · 초록 "
                 f"{sum(f == 'a' for _, f, _ in picked)}건 (약 {planned:,}자, 이번 기간 남은 한도 {remaining:,}자)")
        if picked:
            self.glossary_id = self.ensure_glossary()
            en = [x for x in picked if is_english(x[2])]
            other = [x for x in picked if not is_english(x[2])]
            for group, use_gloss in ((en, True), (other, False)):
                if not self._send(group, target, use_gloss):
                    break
        if self.usage:
            self.usage["count"] = used + self.spent
        msg = f"이번 기간 사용량 {used + self.spent:,} / {limit:,}자" if limit else "사용량 확인 불가"
        if self.status.sources["deepl"]["state"] != "warn":
            self.status.set("deepl", "ok", msg)
        if self.waiting:
            if quota_short:
                self.status.note(f"번역을 기다리는 논문 글 {self.waiting}건은 DeepL 무료 한도가 다시 채워지면(다음 달) "
                                 "이어서 번역합니다. 새로 실리는 논문은 남겨 둔 몫으로 먼저 번역합니다.")
            else:
                self.status.note(f"번역을 기다리는 논문 글 {self.waiting}건은 다음 실행 때 이어서 번역합니다.")
        self.say(f"  → 제목 {self.done_titles}건 · 초록 {self.done_abs}건 번역 (실제 {self.spent:,}자)"
                 + (f", 남은 것 {self.waiting}건" if self.waiting else ""))

    def _err_msg(self, e):
        if e.status == 403:
            return ("DeepL 키가 맞지 않습니다. GitHub Secrets 의 DEEPL_API_KEY 값을 확인하세요"
                    "(무료 요금제 키는 끝이 :fx 입니다).")
        return f"DeepL 접속 문제: {e}"

    def _send(self, group, target, use_gloss):
        """group: [(paper, 't'|'a', text)]. 실패해 멈춰야 하면 False."""
        # 글 단위를 문단으로 나눠 묶음으로 보낸다
        units = []
        for p, f, text in group:
            parts = [text] if f == "t" else paragraphs(text)
            units.append((p, f, text, parts))
        i = 0
        while i < len(units):
            batch, n_txt, n_chr = [], 0, 0
            while i < len(units):
                parts = units[i][3]
                size = sum(len(x) for x in parts)
                if batch and (n_txt + len(parts) > CHUNK_TEXTS or n_chr + size > CHUNK_CHARS):
                    break
                batch.append(units[i])
                n_txt += len(parts)
                n_chr += size
                i += 1
            texts = [t for u in batch for t in u[3]]
            gid = self.glossary_id if (use_gloss and self.glossary_ok) else None
            try:
                out, billed = self.client.translate(texts, target=target, source="EN" if gid else None,
                                                    glossary_id=gid)
            except QuotaError as e:
                if e.status == 456:
                    self.status.set("deepl", "warn", "이번 기간 DeepL 무료 한도를 다 썼습니다. 한도가 다시 채워지면 이어서 번역합니다.")
                else:
                    self.status.set("deepl", "warn", "DeepL 이 바빠서 일부만 번역했습니다. 다음 실행 때 이어서 번역합니다.")
                self.waiting += len(units) - i + len(batch)
                return False
            except SourceError as e:
                if gid and e.status in (400, 404):
                    self.say(f"    용어집 문제로 용어집 없이 다시 보냅니다: {e}")
                    self.glossary_ok = False
                    self.state.pop("deepl_glossary", None)
                    i -= len(batch)
                    continue
                self.status.set("deepl", "warn", self._err_msg(e))
                self.waiting += len(units) - i + len(batch)
                return False
            self.spent += billed
            k = 0
            for p, f, text, parts in batch:
                got = out[k:k + len(parts)]
                k += len(parts)
                ko = got[0] if f == "t" else "\n\n".join(got)
                if not ko:
                    continue
                h = p.setdefault("ko_h", {})
                if f == "t":
                    p["title_ko"] = ko
                    h["t"] = short_hash(text)
                    self.done_titles += 1
                else:
                    p["abstract_ko"] = ko
                    h["a"] = short_hash(text)
                    self.done_abs += 1
        return True
