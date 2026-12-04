#!/usr/bin/env python3
"""진술분석 최신 논문 수집기.

  python scripts/collect.py              새 논문 수집(기본)
  python scripts/collect.py --rescan     설정한 기간(backfill_months) 전체를 다시 훑어 다시 판별
  python scripts/collect.py --diagnose   출처 연결만 점검(데이터는 바꾸지 않음)

결과
  docs/data/papers.json   사이트에 보이는 논문(관련도 기준을 넘은 것만)
  docs/data/status.json   이번 실행 상태(사이트 위쪽 안내에 쓰임)
  docs/feed.xml           RSS
  state/state.json        학술지별 진행 위치, 초록을 기다리는 논문 목록
"""
import argparse
import hashlib
import json
import os
import sys
import traceback
from datetime import datetime, timedelta
from email.utils import format_datetime
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sources  # noqa: E402
from relevance import Scorer, level_of, norm_text  # noqa: E402
from translate import Translator  # noqa: E402
from util import (Http, SourceError, dump_json, iso_now, load_gz_json, load_json, months_ago,  # noqa: E402
                  now_kst, parse_iso_date, save_gz_json, today_kst, write_if_changed)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
STATE = os.path.join(ROOT, "state", "state.json")
PAPERS = os.path.join(ROOT, "docs", "data", "papers.json")
STATUS = os.path.join(ROOT, "docs", "data", "status.json")
FEED = os.path.join(ROOT, "docs", "feed.xml")
CACHE = os.path.join(os.environ.get("TEXT_CACHE_DIR") or os.path.join(ROOT, ".cache"), "abstracts.json.gz")

OVERLAP_DAYS = 3          # 학술지마다 지난번 위치에서 며칠 겹쳐 다시 읽음
PENDING_DAYS = 21         # 초록이 공개되길 기다리는 기간(넘으면 제목만으로 판별)
ABS_RETRY_DAYS = 120      # 이미 실린 논문의 빠진 초록을 다시 찾아보는 기간
REJECT_KEEP_DAYS = 10     # 관련 없다고 본 논문을 기억하는 기간(겹쳐 읽는 구간 중복 방지)
REFRESH_DAYS = 14         # 실린 논문의 권·호·쪽·피인용 수 다시 확인 간격
REFRESH_PER_RUN = 120
ENRICH_LIMIT = 9000       # 한 번 실행에서 초록을 찾아볼 최대 논문 수
OA_LOOKUPS_PER_RUN = 400
CACHE_KEEP_DAYS = 1000

SOURCE_NAMES = {"crossref": "Crossref", "europepmc": "Europe PMC", "openalex": "OpenAlex",
                "s2": "Semantic Scholar", "unpaywall": "Unpaywall", "deepl": "DeepL"}
TRANSLATION_FIELDS = ("title_ko", "abstract_ko", "ko_h")

KEEP_FIELDS = ("pmid", "pmcid", "aff", "country", "keywords", "oa_url", "oa_status")


def say(msg):
    print(msg, flush=True)


# ── 상태 기록 ─────────────────────────────────────────────

class Status:
    def __init__(self):
        self.sources = {k: {"state": "idle", "msg": ""} for k in SOURCE_NAMES}
        self.journals = {}
        self.notes = []

    def set(self, src, state, msg=""):
        order = {"idle": 0, "ok": 1, "warn": 2, "fail": 3}
        cur = self.sources[src]
        if order[state] >= order[cur["state"]]:
            cur["state"] = state
            if msg:
                cur["msg"] = msg

    def note(self, msg):
        if msg not in self.notes:
            self.notes.append(msg)


# ── 설정 ─────────────────────────────────────────────

def load_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            cfg = json.load(f)
    except FileNotFoundError:
        raise SystemExit("config.json 이 없습니다. 저장소 첫 화면에 config.json 이 있는지 확인하세요.")
    except ValueError as e:
        raise SystemExit(
            f"config.json 을 읽지 못했습니다: {e}\n"
            "쉼표(,)나 따옴표(\")가 빠졌거나 남았는지 확인하세요. 줄 번호(line)와 칸 번호(column)를 보면 위치를 알 수 있습니다.")
    problems = []
    groups = {g.get("id") for g in cfg.get("groups", [])}
    ok_j, seen = [], set()
    for j in cfg.get("journals", []):
        if not j.get("id") or not j.get("name") or not j.get("issn"):
            problems.append(f"학술지 항목에 id·name·issn 중 빠진 것이 있어 건너뜀: {j}")
            continue
        if j["id"] in seen:
            problems.append(f"학술지 id '{j['id']}' 가 두 번 있어 뒤의 것은 건너뜀")
            continue
        if j.get("group") not in groups:
            problems.append(f"학술지 '{j['name']}' 의 group '{j.get('group')}' 이 groups 에 없어 core 로 봄")
            j["group"] = "core"
        if isinstance(j["issn"], str):
            j["issn"] = [j["issn"]]
        seen.add(j["id"])
        ok_j.append(j)
    cfg["journals"] = ok_j
    if "other" not in groups:
        cfg.setdefault("groups", []).append({"id": "other", "name": "그 밖의 학술지", "min_score": 6,
                                            "title_strong_required": True})
    if "core" not in groups:
        cfg["groups"].insert(0, {"id": "core", "name": "법심리·수사 전문지", "min_score": 3})
    for p in problems:
        say("! " + p)
    cfg["_problems"] = problems
    return cfg


def config_hash(cfg):
    keyed = {
        "journals": sorted([j["id"], j["issn"], j["group"]] for j in cfg["journals"]),
        "groups": cfg.get("groups"), "topics": cfg.get("topics"), "penalties": cfg.get("penalties"),
        "exclude": cfg.get("exclude_title_prefixes"), "broad": cfg.get("broad_search"),
        "backfill": cfg.get("backfill_months"),
    }
    return hashlib.sha1(json.dumps(keyed, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _norm_name(s):
    return "".join(ch for ch in norm_text(s).lower().replace("&", "and") if ch.isalnum())


# ── 한 번의 실행 ─────────────────────────────────────────────

class Run:
    def __init__(self, cfg, state, papers, cache, clients, status, rescan, rescan_reason=""):
        self.cfg = cfg
        self.state = state
        self.papers = papers
        self.cache = cache
        self.cr, self.epmc, self.oa, self.s2, self.upw = clients
        self.status = status
        self.rescan = rescan
        self.rescan_reason = rescan_reason
        self.scorer = Scorer(cfg)
        self.groups = {g["id"]: g for g in cfg["groups"]}
        self.journals = {j["id"]: j for j in cfg["journals"]}
        self.issn_to_jid = {}
        self.name_to_jid = {}
        for j in cfg["journals"]:
            for issn in j["issn"]:
                self.issn_to_jid[issn.upper()] = j["id"]
            self.name_to_jid[_norm_name(j["name"])] = j["id"]
        self.today = today_kst()
        self.now = iso_now()
        self.backfill_from = months_ago(int(cfg.get("backfill_months") or 24), self.today)
        self.jstate = state.setdefault("journals", {})
        self.pending = {p["doi"]: p for p in state.get("pending", []) if p.get("doi")}
        self.rejected = dict(state.get("rejected", {}))
        self.candidates = {}
        self.new_dois = []
        self.removed = 0
        self.enrich_used = 0
        self.enriched_now = set()
        self.cache_changed = False
        self.crossref_ok = 0
        self.crossref_fail = 0

    # ── 1. 학술지별 새 논문 ──
    def collect_journals(self):
        say(f"■ 학술지 {len(self.journals)}곳 확인" + (" (전체 다시 훑기)" if self.rescan else ""))
        for j in self.cfg["journals"]:
            jid = j["id"]
            js = self.jstate.setdefault(jid, {})
            wm = parse_iso_date(js.get("watermark"))
            if self.rescan or not wm:
                start = self.backfill_from
            else:
                start = max(wm - timedelta(days=OVERLAP_DAYS), self.backfill_from)
            try:
                raw = self.cr.journal_works(j["issn"][0], start.isoformat())
            except SourceError as e:
                self.crossref_fail += 1
                js["last_error"] = str(e)
                self.status.journals[jid] = {"ok": False, "msg": str(e)}
                say(f"  ✗ {j['name']}: {e}")
                continue
            self.crossref_ok += 1
            newest = js.get("watermark") or ""
            added = 0
            for it in raw:
                rec = sources.parse_crossref(it)
                if not rec["doi"]:
                    continue
                if rec["created"] > newest:
                    newest = rec["created"]
                if self.consider(rec, jid, j["group"]):
                    added += 1
            js.update({"watermark": newest or self.today.isoformat(), "last_ok": self.now,
                       "fetched": len(raw)})
            js.pop("last_error", None)
            self.status.journals[jid] = {"ok": True, "fetched": len(raw), "since": start.isoformat()}
            say(f"  ✓ {j['name']}: {len(raw)}편 확인(새로 판별할 것 {added}편, {start} 이후)")
        if self.crossref_ok and not self.crossref_fail:
            self.status.set("crossref", "ok")
        elif self.crossref_ok:
            names = [self.journals[k]["name"] for k, v in self.status.journals.items() if not v.get("ok")]
            self.status.set("crossref", "warn", f"학술지 {len(names)}곳을 읽지 못함: " + ", ".join(names[:4]))
        else:
            self.status.set("crossref", "fail", "Crossref 에 접속하지 못해 새 논문을 확인하지 못했습니다.")

    def consider(self, rec, jid, group):
        doi = rec["doi"]
        if rec["is_update"] or self.scorer.excluded_title(rec["title"]):
            return False
        if doi in self.candidates:
            return False
        if doi in self.papers and not self.rescan:
            self._refresh_from_record(self.papers[doi], rec)
            return False
        if not self.rescan and (doi in self.rejected or doi in self.pending):
            if doi in self.pending:
                self.pending[doi].update({k: rec[k] for k in ("title", "abstract", "volume", "issue", "page")
                                          if rec.get(k)})
            return False
        rec["jid"] = jid
        rec["group"] = group
        if jid != "other":
            rec["journal"] = self.journals[jid]["name"]
        old = self.papers.get(doi)
        if old:  # 다시 훑기: 전에 찾아 둔 초록·소속 등을 그대로 이어 씀
            for k in ("abstract", "abs_src") + KEEP_FIELDS:
                if old.get(k) and not rec.get(k):
                    rec[k] = old[k]
        self.candidates[doi] = rec
        return True

    # ── 2. 목록 밖 학술지(핵심어 검색) ──
    def broad_search(self):
        bs = self.cfg.get("broad_search") or {}
        if not bs.get("enabled") or not bs.get("queries"):
            return
        bstate = self.state.setdefault("broad", {})
        wm = parse_iso_date(bstate.get("watermark"))
        start = self.backfill_from if (self.rescan or not wm) else max(wm - timedelta(days=OVERLAP_DAYS),
                                                                        self.backfill_from)
        rows = int(bs.get("rows_per_query") or 60)
        say(f"■ 목록 밖 학술지 핵심어 검색 {len(bs['queries'])}건 ({start} 이후)")
        found = fails = 0
        for q in bs["queries"]:
            try:
                items = self.cr.search(q, start.isoformat(), rows=rows)
            except SourceError as e:
                fails += 1
                say(f"  ✗ '{q}': {e}")
                continue
            for it in items:
                rec = sources.parse_crossref(it)
                if not rec["doi"] or not rec["journal"]:
                    continue
                if any(i in self.issn_to_jid for i in rec["issn"]) or _norm_name(rec["journal"]) in self.name_to_jid:
                    continue
                if not self.scorer.score(rec["title"])["title_strong"]:
                    continue
                if self.consider(rec, "other", "other"):
                    found += 1
        if fails < len(bs["queries"]):
            bstate["watermark"] = self.today.isoformat()
        else:
            self.status.note("목록 밖 학술지 핵심어 검색을 이번에는 하지 못했습니다(Crossref 접속 문제).")
        say(f"  → 제목에 핵심어가 있는 후보 {found}편")

    # ── 3. 초록 보강 ──
    def enrich(self, recs, label=""):
        need = [r for r in recs if not r.get("abstract")]
        for r in need:
            c = self.cache.get(r["doi"])
            if c:
                self._apply(r, c)
        need = [r for r in need if not r.get("abstract")]
        room = ENRICH_LIMIT - self.enrich_used
        if room <= 0:
            return
        need = need[:room]
        self.enrich_used += len(need)
        if not need:
            return
        say(f"  · 초록 찾기{label}: {len(need)}편")
        by = {r["doi"]: r for r in need}
        for client in (self.epmc, self.oa, self.s2):
            todo = [d for d, r in by.items() if not r.get("abstract")]
            if not todo:
                break
            if getattr(client, "stopped", ""):
                continue
            try:
                got = client.lookup(todo)
            except SourceError as e:
                self.status.set(client.key, "warn", f"초록 보강 중 접속 문제: {e}")
                say(f"    {SOURCE_NAMES[client.key]}: {e}")
                continue
            if getattr(client, "stopped", ""):
                self.status.set(client.key, "warn", self._stop_msg(client))
            else:
                self.status.set(client.key, "ok")
            filled = 0
            for d, info in got.items():
                if d in by:
                    had = bool(by[d].get("abstract"))
                    self._apply(by[d], info)
                    self._cache_put(d, info)
                    if not had and by[d].get("abstract"):
                        filled += 1
            say(f"    {SOURCE_NAMES[client.key]}: {filled}편 초록 채움")
        self.enriched_now.update(by)

    def _stop_msg(self, client):
        if client.key == "openalex":
            if not client.api_key:
                return ("OpenAlex 무료 키가 없어 하루 사용량이 금방 찹니다. README 4단계대로 OPENALEX_API_KEY 를 "
                        "등록하면 초록이 더 많이 채워집니다.")
            return f"OpenAlex 를 이번에 다 쓰지 못함: {client.stopped}"
        if client.key == "s2":
            return "Semantic Scholar 가 바빠서 이번에는 건너뜀(다음 실행 때 다시 시도)"
        return client.stopped

    def _apply(self, rec, info):
        if info.get("abstract") and not rec.get("abstract"):
            rec["abstract"] = info["abstract"]
            rec["abs_src"] = info.get("abs_src", "")
        for k in KEEP_FIELDS:
            if info.get(k) and not rec.get(k):
                rec[k] = info[k]
        if info.get("cited") is not None and int(info["cited"]) > int(rec.get("cited") or 0):
            rec["cited"] = int(info["cited"])

    def _cache_put(self, doi, info):
        keep = {k: v for k, v in info.items() if v and k in ("abstract", "abs_src") + KEEP_FIELDS}
        if not keep:
            return
        old = self.cache.get(doi) or {}
        merged = dict(old)
        for k, v in keep.items():
            if not merged.get(k) or (k == "abstract" and len(v) > len(merged.get(k, ""))):
                merged[k] = v
        if merged != old:
            merged["t"] = self.today.isoformat()
            self.cache[doi] = merged
            self.cache_changed = True

    # ── 4. 판별 ──
    def judge(self, rec):
        g = self.groups.get(rec.get("group")) or self.groups["core"]
        r = self.scorer.score(rec.get("title", ""), rec.get("abstract", ""), rec.get("keywords") or [])
        ok = r["score"] >= float(g.get("min_score", 3))
        if g.get("title_strong_required") and not r["title_strong"]:
            ok = False
        return ok, r

    def _age_days(self, rec):
        d = parse_iso_date(rec.get("created") or rec.get("date"))
        return (self.today - d).days if d else 9999

    def decide_all(self):
        # 이번에 새로 들어온 후보 + 지난번부터 초록을 기다리던 논문
        waiting = []
        for d, p in list(self.pending.items()):
            if d in self.candidates:
                continue
            if p.get("jid") != "other" and p.get("jid") not in self.journals:
                del self.pending[d]      # 설정에서 빠진 학술지
                continue
            waiting.append(p)
        recs = list(self.candidates.values()) + waiting
        if not recs:
            say("■ 새로 판별할 논문 없음")
            return
        say(f"■ 판별: 새 후보 {len(self.candidates)}편 + 초록 기다리던 논문 {len(waiting)}편")
        self.enrich(recs)
        acc = pend = rej = 0
        for rec in recs:
            ok, r = self.judge(rec)
            doi = rec["doi"]
            if ok:
                self.accept(rec, r)
                acc += 1
                continue
            if self.rescan and doi in self.papers:
                del self.papers[doi]
                self.removed += 1
            if not rec.get("abstract") and self._age_days(rec) <= PENDING_DAYS:
                slim = {k: rec.get(k) for k in ("doi", "title", "journal", "jid", "group", "authors", "date",
                                                "date_prec", "created", "volume", "issue", "page",
                                                "article_number", "cited", "oa_url", "oa_status") if rec.get(k)}
                slim.setdefault("since", self.pending.get(doi, {}).get("since", self.today.isoformat()))
                self.pending[doi] = slim
                pend += 1
            else:
                self.pending.pop(doi, None)
                self.rejected[doi] = rec.get("created") or self.today.isoformat()
                rej += 1
        say(f"  → 실림 {acc}편 · 초록 기다림 {pend}편 · 관련 없음 {rej}편")

    def accept(self, rec, r):
        doi = rec["doi"]
        old = self.papers.get(doi) or {}
        item = {
            "doi": doi,
            "title": rec.get("title", ""),
            "journal": rec.get("journal", ""),
            "jid": rec.get("jid", "other"),
            "group": rec.get("group", "other"),
            "authors": rec.get("authors") or old.get("authors") or [],
            "abstract": rec.get("abstract") or old.get("abstract", ""),
            "abs_src": rec.get("abs_src") or old.get("abs_src", ""),
            "date": rec.get("date") or old.get("date", ""),
            "date_prec": rec.get("date_prec") or old.get("date_prec", "day"),
            "created": rec.get("created") or old.get("created", ""),
            "volume": rec.get("volume") or old.get("volume", ""),
            "issue": rec.get("issue") or old.get("issue", ""),
            "page": rec.get("page") or old.get("page", ""),
            "article_number": rec.get("article_number") or old.get("article_number", ""),
            "cited": max(int(rec.get("cited") or 0), int(old.get("cited") or 0)),
            "score": r["score"], "level": level_of(r["score"]),
            "topics": r["topics"], "hits": r["hits"], "rhits": r["rhits"], "why": r["why"],
            "first_seen": old.get("first_seen") or self.now,
            "checked": old.get("checked") or self.now,
        }
        for k in KEEP_FIELDS:
            v = rec.get(k) or old.get(k)
            if v:
                item[k] = v
        for k in TRANSLATION_FIELDS:   # 이미 해 둔 번역은 그대로(원문이 바뀌면 번역 단계에서 다시 함)
            if old.get(k):
                item[k] = old[k]
        if not old:
            self.new_dois.append(doi)
        self.papers[doi] = item
        self.pending.pop(doi, None)
        self.rejected.pop(doi, None)

    # ── 5. 다시 훑기: 목록에 있던 논문도 새 기준으로 다시 판별 ──
    def recheck_existing(self):
        if not self.rescan:
            return
        drop = []
        for doi, p in list(self.papers.items()):
            if doi in self.candidates:
                continue
            if p.get("jid") != "other" and p.get("jid") not in self.journals:
                drop.append(doi)          # 설정에서 뺀 학술지의 논문
                continue
            if p.get("jid") != "other":
                p["group"] = self.journals[p["jid"]]["group"]
            ok, r = self.judge(p)
            if ok:
                p.update({"score": r["score"], "level": level_of(r["score"]), "topics": r["topics"],
                          "hits": r["hits"], "rhits": r["rhits"], "why": r["why"]})
            else:
                drop.append(doi)
        for doi in drop:
            del self.papers[doi]
        self.removed += len(drop)
        if self.removed:
            say(f"  → 새 기준에 맞지 않아 목록에서 뺀 논문 {self.removed}편")

    # ── 6. 실린 논문의 빠진 초록·무료 원문 채우기 ──
    def fill_missing(self):
        miss = [p for d, p in self.papers.items()
                if not p.get("abstract") and d not in self.enriched_now and self._age_days(p) <= ABS_RETRY_DAYS]
        if miss:
            say(f"■ 실린 논문 중 초록이 빠진 {len(miss)}편 다시 찾기")
            self.enrich(miss)
            for p in miss:
                if p.get("abstract"):
                    _, r = self.judge(p)
                    p.update({"score": r["score"], "level": level_of(r["score"]), "topics": r["topics"] or p["topics"],
                              "hits": r["hits"], "rhits": r["rhits"], "why": r["why"]})
        # 새로 실린 논문: 제1저자 소속·피인용(OpenAlex), 무료 원문(Unpaywall)
        fresh = [self.papers[d] for d in self.new_dois if d in self.papers]
        if fresh and not self.oa.stopped:
            todo = [p["doi"] for p in fresh if not p.get("aff") or not p.get("oa_url")]
            if todo:
                try:
                    got = self.oa.lookup(todo)
                    for d, info in got.items():
                        if d in self.papers:
                            info = {k: v for k, v in info.items() if k != "abstract" or not self.papers[d].get("abstract")}
                            self._apply(self.papers[d], info)
                    if self.oa.stopped:
                        self.status.set("openalex", "warn", self._stop_msg(self.oa))
                    else:
                        self.status.set("openalex", "ok")
                except SourceError as e:
                    self.status.set("openalex", "warn", f"접속 문제: {e}")
        need_oa = [p for p in self.papers.values() if not p.get("oa_status")][:OA_LOOKUPS_PER_RUN]
        if need_oa:
            say(f"■ 무료 원문 확인(Unpaywall) {len(need_oa)}편")
            got = 0
            for p in need_oa:
                try:
                    info = self.upw.lookup(p["doi"])
                except SourceError as e:
                    self.status.set("unpaywall", "warn", f"접속 문제: {e}")
                    break
                if self.upw.stopped:
                    self.status.set("unpaywall", "warn", "사용 한도에 걸려 다음 실행 때 이어서 확인")
                    break
                if info:
                    p.update({k: v for k, v in info.items() if v})
                    got += bool(info.get("oa_url"))
                self.status.set("unpaywall", "ok")
            say(f"  → 무료 원문 {got}편 찾음")

    # ── 7. 권·호·쪽·피인용 수 갱신 ──
    def refresh_metadata(self):
        if self.status.sources["crossref"]["state"] == "fail":
            return
        limit = self.now
        due = []
        for p in self.papers.values():
            ck = p.get("checked") or ""
            ckd = parse_iso_date(ck)
            if not ckd or (self.today - ckd).days >= REFRESH_DAYS:
                due.append(p)
        due.sort(key=lambda p: p.get("checked") or "")
        due = due[:REFRESH_PER_RUN]
        if not due:
            return
        say(f"■ 권·호·쪽·피인용 수 갱신 {len(due)}편")
        try:
            items = self.cr.by_dois([p["doi"] for p in due])
        except SourceError as e:
            say(f"  ✗ {e}")
            return
        for it in items:
            rec = sources.parse_crossref(it)
            if rec["doi"] in self.papers:
                self._refresh_from_record(self.papers[rec["doi"]], rec)
        for p in due:
            p["checked"] = limit

    def _refresh_from_record(self, p, rec):
        for k in ("volume", "issue", "page", "article_number"):
            if rec.get(k):
                p[k] = rec[k]
        if int(rec.get("cited") or 0) > int(p.get("cited") or 0):
            p["cited"] = int(rec["cited"])
        if rec.get("abstract") and not p.get("abstract"):
            p["abstract"] = rec["abstract"]
            p["abs_src"] = rec.get("abs_src", "Crossref")
        if rec.get("date_prec") == "day" and p.get("date_prec") != "day" and rec.get("date"):
            p["date"], p["date_prec"] = rec["date"], "day"

    # ── 8. 정리 ──
    def finish_state(self, chash):
        cutoff = (self.today - timedelta(days=REJECT_KEEP_DAYS)).isoformat()
        self.rejected = {d: c for d, c in self.rejected.items() if (c or "") >= cutoff}
        pend_cut = (self.today - timedelta(days=PENDING_DAYS + 14)).isoformat()
        pend = [p for p in self.pending.values() if (p.get("created") or p.get("since") or "") >= pend_cut]
        pend.sort(key=lambda p: p.get("created") or "")
        self.state.update({
            "config_hash": chash,
            "pending": pend,
            "rejected": dict(sorted(self.rejected.items())),
        })
        if self.crossref_ok:
            self.state["last_success"] = self.now
        cut = (self.today - timedelta(days=CACHE_KEEP_DAYS)).isoformat()
        stale = [d for d, v in self.cache.items() if (v.get("t") or "") < cut]
        for d in stale:
            del self.cache[d]
            self.cache_changed = True


# ── 파일 쓰기 ─────────────────────────────────────────────

def sort_key(p):
    return (p.get("date") or "", p.get("first_seen") or "")


def build_meta(cfg, counts_by_jid):
    js = []
    for j in cfg["journals"]:
        js.append({k: j.get(k) for k in ("id", "name", "group", "index", "jif", "publisher", "note", "issn")}
                  | {"count": counts_by_jid.get(j["id"], 0)})
    return {
        "site_title": cfg.get("site_title", "진술분석 최신 논문"),
        "site_subtitle": cfg.get("site_subtitle", ""),
        "jif_label": cfg.get("jif_label", ""),
        "backfill_months": cfg.get("backfill_months", 24),
        "groups": [{k: g.get(k) for k in ("id", "name", "min_score")} for g in cfg["groups"]],
        "topics": [{"id": t["id"], "name": t.get("name", t["id"])} for t in cfg.get("topics", [])],
        "journals": js,
        "other_count": counts_by_jid.get("other", 0),
    }


def write_papers(cfg, papers, prev_doc):
    items = sorted(papers.values(), key=sort_key, reverse=True)
    counts = {}
    for p in items:
        counts[p["jid"]] = counts.get(p["jid"], 0) + 1
    meta = build_meta(cfg, counts)
    body = "[\n" + ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in items) + "\n]"
    digest = hashlib.sha1((body + json.dumps(meta, sort_keys=True, ensure_ascii=False)).encode()).hexdigest()[:12]
    prev_meta = (prev_doc or {}).get("meta") or {}
    if prev_meta.get("digest") == digest:
        meta["updated_at"] = prev_meta.get("updated_at") or iso_now()
    else:
        meta["updated_at"] = iso_now()
    meta["digest"] = digest
    meta["total"] = len(items)
    text = '{"meta":' + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ',\n"items":' + body + "}\n"
    write_if_changed(PAPERS, text)
    return items, meta


def write_feed(cfg, items):
    title = cfg.get("site_title", "진술분석 최신 논문")
    recent = sorted(items, key=lambda p: (p.get("first_seen") or "", p.get("date") or ""), reverse=True)[:60]
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0"><channel>',
           f"<title>{escape(title)}</title>", "<link>./</link>",
           f"<description>{escape(cfg.get('site_subtitle', ''))}</description>", "<language>ko</language>"]
    for p in recent:
        authors = ", ".join((a.get("f") or "") for a in (p.get("authors") or [])[:6])
        if len(p.get("authors") or []) > 6:
            authors += " 외"
        desc = (f"[한글 제목] {p['title_ko']}\n" if p.get("title_ko") else "") + f"{p.get('journal', '')} · {authors}"
        if p.get("abstract"):
            ab = p["abstract"]
            desc += "\n\n" + (ab[:600] + "…" if len(ab) > 600 else ab)
        try:
            pub = format_datetime(datetime.fromisoformat(p.get("first_seen")))
        except (TypeError, ValueError):
            pub = ""
        out.append("<item>")
        out.append(f"<title>{escape(p.get('title', ''))}</title>")
        out.append(f"<link>https://doi.org/{escape(p['doi'])}</link>")
        out.append(f'<guid isPermaLink="false">{escape(p["doi"])}</guid>')
        if pub:
            out.append(f"<pubDate>{pub}</pubDate>")
        out.append(f"<description>{escape(desc)}</description>")
        out.append("</item>")
    out.append("</channel></rss>")
    write_if_changed(FEED, "\n".join(out) + "\n")


def write_status(run, meta, mode, extra_notes=(), tr=None):
    st = run.status
    for k, v in st.sources.items():
        if v["state"] == "idle":
            v["msg"] = v["msg"] or "이번 실행에서는 쓸 일이 없었음"
    if run.oa and not run.oa.api_key:
        st.note("OpenAlex 무료 키를 등록하면 초록이 빠진 논문이 줄어듭니다(README 4단계, 선택).")
    for n in extra_notes:
        st.note(n)
    pend = len(run.state.get("pending", []))
    doc = {
        "generated_at": run.now,
        "mode": mode,
        "rescan_reason": run.rescan_reason,
        "sources": {k: dict(v, name=SOURCE_NAMES[k]) for k, v in st.sources.items()},
        "journals": st.journals,
        "counts": {
            "total": meta.get("total", 0),
            "new_this_run": len(run.new_dois),
            "removed_this_run": run.removed,
            "pending": pend,
            "journals_ok": run.crossref_ok,
            "journals_failed": run.crossref_fail,
            "translated_this_run": (tr.done_titles + tr.done_abs) if tr else 0,
            "translation_waiting": tr.waiting if tr else 0,
            "translated_papers": sum(1 for p in run.papers.values() if p.get("abstract_ko") or p.get("title_ko")),
        },
        "deepl_usage": tr.usage if tr else None,
        "notes": st.notes,
        "openalex_key": bool(run.oa and run.oa.api_key),
        "last_success": run.state.get("last_success"),
    }
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    with open(STATUS, "w", encoding="utf-8") as f:
        f.write(dump_json(doc))


def set_output(name, value):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(f"{name}={value}\n")


# ── 연결 점검 ─────────────────────────────────────────────

def diagnose(cfg, clients, deepl):
    cr, epmc, oa, s2, upw = clients
    since = (today_kst() - timedelta(days=60)).isoformat()
    say("■ 연결 점검 (데이터는 바꾸지 않습니다)")
    bad = 0
    try:
        j = cfg["journals"][0]
        total, sample = cr.ping(j["issn"][0], since)
        say(f"  ✓ Crossref: 접속됨. '{j['name']}' 최근 60일 등록 {total}편"
            + (f" (예: {sample['title'][:70]})" if sample else ""))
    except SourceError as e:
        bad += 1
        say(f"  ✗ Crossref: {e}\n    → 잠시 뒤 다시 실행해 보세요. 계속되면 Crossref 상태(status.crossref.org)를 확인하세요.")
    try:
        say(f"  ✓ Europe PMC: 접속됨 (시험 검색 {epmc.ping()}건)")
    except SourceError as e:
        say(f"  ✗ Europe PMC: {e} — 초록 보강 일부만 빠지고 수집은 됩니다.")
    try:
        n = oa.ping()
        say(f"  ✓ OpenAlex: 접속됨 ({'무료 키 사용' if oa.api_key else '키 없이 시험 접속'}, 시험 조회 {n}건)")
        if not oa.api_key:
            say("    → 키 없이도 돌아가지만, 하루 사용량이 작아 초록 보강이 자주 멈춥니다. README 4단계(선택)를 권합니다.")
    except SourceError as e:
        msg = str(e)
        if e.status in (401, 403):
            msg += " — OPENALEX_API_KEY 값이 맞는지 확인하세요(앞뒤 띄어쓰기 없이)."
        say(f"  ✗ OpenAlex: {msg}")
    try:
        code = s2.ping()
        say(f"  ✓ Semantic Scholar: 응답 {code}")
    except SourceError as e:
        say(f"  △ Semantic Scholar: {e} — 바쁠 때가 많아 건너뛰어도 괜찮습니다.")
    try:
        code = upw.ping()
        say(f"  ✓ Unpaywall: 응답 {code}")
    except SourceError as e:
        say(f"  ✗ Unpaywall: {e} — 무료 원문 표시만 빠집니다.")
    if deepl.api_key:
        try:
            used, limit = deepl.usage()
            say(f"  ✓ DeepL: 접속됨 ({'무료' if deepl.api_key.endswith(':fx') else '유료'} 요금제 키, "
                f"이번 기간 사용량 {used:,} / {limit:,}자)")
        except SourceError as e:
            msg = str(e)
            if e.status == 403:
                msg = "키가 맞지 않습니다. DEEPL_API_KEY 값을 확인하세요(무료 요금제 키는 끝이 :fx)."
            say(f"  ✗ DeepL: {msg}")
    else:
        say("  · DeepL: 키가 없어 번역은 꺼져 있습니다(README 5단계).")
    say(f"■ 설정: 학술지 {len(cfg['journals'])}곳, 주제 {len(cfg.get('topics', []))}개, "
        f"목록 밖 검색어 {len((cfg.get('broad_search') or {}).get('queries', []))}개")
    for p in cfg.get("_problems", []):
        say("  ! " + p)
    return 1 if bad else 0


# ── 시작 ─────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rescan", action="store_true")
    ap.add_argument("--diagnose", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    contact = (cfg.get("contact_email") or os.environ.get("CONTACT_EMAIL") or "").strip() or "statement-papers@example.com"
    http = Http(contact, intervals={
        "api.crossref.org": 0.4, "www.ebi.ac.uk": 0.35, "api.openalex.org": 0.15,
        "api.semanticscholar.org": 1.2, "api.unpaywall.org": 0.12})
    clients = (sources.Crossref(http, contact), sources.EuropePMC(http),
               sources.OpenAlex(http, os.environ.get("OPENALEX_API_KEY", "").strip(), contact),
               sources.SemanticScholar(http, os.environ.get("S2_API_KEY", "").strip()),
               sources.Unpaywall(http, contact))
    deepl = sources.DeepL(http, os.environ.get("DEEPL_API_KEY", "").strip())
    if args.diagnose:
        return diagnose(cfg, clients, deepl)

    state = load_json(STATE, {})
    prev_doc = load_json(PAPERS, {"meta": {}, "items": []})
    papers = {p["doi"]: p for p in prev_doc.get("items", []) if p.get("doi")}
    cache = load_gz_json(CACHE, {})
    chash = config_hash(cfg)
    reason = ""
    if args.rescan:
        reason = "직접 '다시훑기'로 실행"
    elif state.get("config_hash") and state["config_hash"] != chash:
        reason = "config.json(학술지·핵심어 설정)이 바뀌어 전체를 다시 판별"
    rescan = bool(reason)
    mode = "다시훑기" if rescan else ("첫 수집" if not state.get("config_hash") else "수집")
    say(f"진술분석 논문 수집 시작 — {now_kst():%Y-%m-%d %H:%M} ({mode}{', ' + reason if reason else ''})")

    status = Status()
    run = Run(cfg, state, papers, cache, clients, status, rescan, reason)
    exit_code = 0
    try:
        run.collect_journals()
        run.broad_search()
        run.decide_all()
        run.recheck_existing()
        run.fill_missing()
        run.refresh_metadata()
    except Exception as e:  # 예상 못 한 오류도 사이트는 지난 데이터로 유지
        traceback.print_exc()
        status.note(f"수집 중 예상하지 못한 오류가 나서 일부만 반영했습니다: {type(e).__name__}: {e}")
        exit_code = 1
    tr = Translator(deepl, cfg, state, status, run.today, run.new_dois, say)
    try:
        tr.run(run.papers)
    except Exception as e:  # 번역이 안 돼도 수집 결과는 저장
        traceback.print_exc()
        status.set("deepl", "warn", f"번역 중 예상하지 못한 오류: {type(e).__name__}")
    run.finish_state(chash)
    items, meta = write_papers(cfg, run.papers, prev_doc)
    write_feed(cfg, items)
    notes = []
    if run.crossref_fail and not run.crossref_ok:
        notes.append("이번에는 Crossref 에 접속하지 못해 새 논문을 확인하지 못했습니다. 다음 실행 때 다시 시도합니다.")
        exit_code = 1
    elif run.crossref_fail:
        notes.append(f"학술지 {run.crossref_fail}곳을 이번에 읽지 못했습니다. 다음 실행 때 이어서 확인합니다.")
    if run.state.get("pending"):
        notes.append(f"초록이 아직 공개되지 않은 논문 {len(run.state['pending'])}편은 초록이 나오면 다시 판별합니다.")
    write_status(run, meta, mode, notes, tr)
    write_if_changed(STATE, dump_json(run.state))
    if run.cache_changed:
        save_gz_json(CACHE, cache)
        set_output("cache_changed", "true")
    say(f"끝 — 사이트 논문 {meta['total']}편 (이번에 새로 {len(run.new_dois)}편"
        + (f", 뺀 것 {run.removed}편" if run.removed else "") + ")")
    if tr.done_titles or tr.done_abs:
        say(f"   번역: 제목 {tr.done_titles}건 · 초록 {tr.done_abs}건")
    total_calls = sum(clients[0].http.calls.values())
    say(f"   요청 수: {dict(clients[0].http.calls)} (합계 {total_calls})")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
