"""학술 데이터 출처.

  Crossref        학술지별 새 논문 목록(기본 출처, 인증키 없음)
  Europe PMC      초록·핵심어·무료 원문 보강(PubMed 수록 학술지)
  OpenAlex        초록·무료 원문·제1저자 소속·피인용 보강(무료 키 권장)
  Semantic Scholar 마지막 초록 보강
  Unpaywall       무료로 읽을 수 있는 원문 주소
"""
import os
from urllib.parse import quote

from util import (QuotaError, SourceError, chunks, clean_markup, clean_title, date_from_parts,
                  from_inverted_index, normalize_doi)

CROSSREF = os.environ.get("CROSSREF_BASE", "https://api.crossref.org").rstrip("/")
EPMC = os.environ.get("EPMC_BASE", "https://www.ebi.ac.uk/europepmc/webservices/rest").rstrip("/")
OPENALEX = os.environ.get("OPENALEX_BASE", "https://api.openalex.org").rstrip("/")
S2 = os.environ.get("S2_BASE", "https://api.semanticscholar.org").rstrip("/")
UNPAYWALL = os.environ.get("UNPAYWALL_BASE", "https://api.unpaywall.org").rstrip("/")
DEEPL_OVERRIDE = os.environ.get("DEEPL_BASE", "").rstrip("/")

CR_SELECT = ("DOI,title,subtitle,container-title,author,abstract,created,issued,published-print,"
             "published-online,volume,issue,page,article-number,ISSN,type,update-to,"
             "is-referenced-by-count,license")


def _safe_doi(d):
    return d and "," not in d and "|" not in d and " " not in d


# ── Crossref ─────────────────────────────────────────────

class Crossref:
    key = "crossref"

    def __init__(self, http, mailto):
        self.http = http
        self.mailto = mailto
        self.use_select = True

    def _get(self, params):
        p = dict(params)
        p["mailto"] = self.mailto
        if self.use_select:
            p["select"] = CR_SELECT
        try:
            return self.http.get_json(f"{CROSSREF}/works", params=p)
        except SourceError as e:
            if e.status == 400 and self.use_select:
                print("  · Crossref 가 항목 고르기(select)를 거절해 전체 항목으로 다시 요청합니다.")
                self.use_select = False
                p.pop("select", None)
                return self.http.get_json(f"{CROSSREF}/works", params=p)
            raise

    def journal_works(self, issn, from_date, rows=500, max_items=30000):
        """학술지 한 곳에서 from_date 이후 DOI가 등록된 논문을 모두 가져온다."""
        cursor, got, out = "*", 0, []
        while True:
            data = self._get({"filter": f"issn:{issn},from-created-date:{from_date},type:journal-article",
                              "rows": rows, "cursor": cursor})
            msg = data.get("message") or {}
            items = msg.get("items") or []
            out.extend(items)
            got += len(items)
            nxt = msg.get("next-cursor")
            if not items or not nxt or got >= (msg.get("total-results") or 0) or got >= max_items:
                return out
            cursor = nxt

    def search(self, query, from_date, rows=60):
        data = self._get({"query.bibliographic": query,
                          "filter": f"from-created-date:{from_date},type:journal-article", "rows": rows})
        return (data.get("message") or {}).get("items") or []

    def by_dois(self, dois):
        out = []
        for batch in chunks([d for d in dois if _safe_doi(d)], 40):
            data = self._get({"filter": ",".join(f"doi:{d}" for d in batch), "rows": len(batch)})
            out.extend((data.get("message") or {}).get("items") or [])
        return out

    def ping(self, issn, from_date):
        data = self._get({"filter": f"issn:{issn},from-created-date:{from_date},type:journal-article", "rows": 1})
        msg = data.get("message") or {}
        items = msg.get("items") or []
        return msg.get("total-results", 0), (parse_crossref(items[0]) if items else None)


def parse_crossref(it):
    doi = normalize_doi(it.get("DOI"))
    title = clean_title(" ".join(it.get("title") or []))
    sub = [s for s in (it.get("subtitle") or []) if s]
    if sub:
        st = clean_title(sub[0])
        if st and st.lower() not in title.lower():
            title = f"{title}: {st}" if title else st
    journal = clean_title((it.get("container-title") or [""])[0])
    authors = []
    for a in it.get("author") or []:
        given = (a.get("given") or "").strip()
        family = (a.get("family") or a.get("name") or "").strip()
        if not (given or family):
            continue
        au = {"g": clean_title(given), "f": clean_title(family)}
        orcid = (a.get("ORCID") or "").rsplit("/", 1)[-1]
        if orcid:
            au["o"] = orcid
        affs = [x.get("name") for x in (a.get("affiliation") or []) if x.get("name")]
        if affs:
            au["a"] = clean_title(affs[0])
        authors.append(au)
    online, p_on = date_from_parts(it.get("published-online"))
    issued, p_is = date_from_parts(it.get("issued"))
    printed, _ = date_from_parts(it.get("published-print"))
    created = ((it.get("created") or {}).get("date-time") or "")[:10]
    if online and p_on == "day":
        d, prec = online, "day"
    elif created:
        d, prec = created, "day"
    elif online:
        d, prec = online, p_on
    else:
        d, prec = issued, p_is
    cc = any("creativecommons.org" in (lic.get("URL") or "") for lic in (it.get("license") or []))
    rec = {
        "doi": doi,
        "title": title,
        "journal": journal,
        "issn": [x.upper() for x in (it.get("ISSN") or [])],
        "authors": authors,
        "abstract": clean_markup(it.get("abstract") or ""),
        "date": d, "date_prec": prec, "created": created, "print_date": printed,
        "volume": str(it.get("volume") or ""), "issue": str(it.get("issue") or ""),
        "page": str(it.get("page") or ""), "article_number": str(it.get("article-number") or ""),
        "cited": int(it.get("is-referenced-by-count") or 0),
        "is_update": bool(it.get("update-to")),
    }
    if rec["abstract"]:
        rec["abs_src"] = "Crossref"
    if cc and doi:
        rec["oa_url"] = f"https://doi.org/{doi}"
        rec["oa_status"] = "cc"
    return rec


# ── Europe PMC ─────────────────────────────────────────────

class EuropePMC:
    key = "europepmc"

    def __init__(self, http):
        self.http = http

    def lookup(self, dois):
        wanted = set(dois)
        out = {}
        for batch in chunks([d for d in dois if '"' not in d], 40):
            q = " OR ".join(f'DOI:"{d}"' for d in batch)
            data = self.http.post_json(f"{EPMC}/searchPOST", data={
                "query": q, "resultType": "core", "format": "json", "pageSize": 200, "cursorMark": "*"})
            for r in ((data.get("resultList") or {}).get("result") or []):
                d = normalize_doi(r.get("doi"))
                if d not in wanted:
                    continue
                info = out.setdefault(d, {})
                ab = clean_markup(r.get("abstractText") or "")
                if ab and len(ab) > len(info.get("abstract", "")):
                    info["abstract"] = ab
                    info["abs_src"] = "Europe PMC"
                kws = [clean_title(k) for k in ((r.get("keywordList") or {}).get("keyword") or []) if k]
                if kws and not info.get("keywords"):
                    info["keywords"] = kws[:12]
                for k in ("pmid", "pmcid"):
                    if r.get(k) and not info.get(k):
                        info[k] = str(r[k])
                if not info.get("oa_url"):
                    for u in ((r.get("fullTextUrlList") or {}).get("fullTextUrl") or []):
                        if u.get("availabilityCode") in ("OA", "F") and u.get("url"):
                            info["oa_url"] = u["url"]
                            info["oa_status"] = "pmc" if r.get("pmcid") else "free"
                            break
                    if not info.get("oa_url") and r.get("pmcid") and r.get("isOpenAccess") == "Y":
                        info["oa_url"] = f"https://europepmc.org/article/PMC/{r['pmcid']}"
                        info["oa_status"] = "pmc"
                if not info.get("aff"):
                    auths = (r.get("authorList") or {}).get("author") or []
                    if auths:
                        affs = ((auths[0].get("authorAffiliationDetailsList") or {})
                                .get("authorAffiliation") or [])
                        if affs and affs[0].get("affiliation"):
                            info["aff"] = clean_title(affs[0]["affiliation"])[:220]
        return out

    def ping(self):
        data = self.http.get_json(f"{EPMC}/search", params={
            "query": '"deception detection"', "format": "json", "pageSize": 1})
        return data.get("hitCount", 0)


# ── OpenAlex ─────────────────────────────────────────────

class OpenAlex:
    key = "openalex"
    SELECT = "doi,abstract_inverted_index,open_access,cited_by_count,authorships"

    def __init__(self, http, api_key, mailto):
        self.http = http
        self.api_key = api_key
        self.mailto = mailto
        self.stopped = ""
        self.use_select = True

    def _params(self, extra):
        p = dict(extra)
        if self.api_key:
            p["api_key"] = self.api_key
        else:
            p["mailto"] = self.mailto
        return p

    def lookup(self, dois):
        out = {}
        if self.stopped:
            return out
        for batch in chunks([d for d in dois if _safe_doi(d)], 50):
            p = self._params({"filter": "doi:" + "|".join(batch), "per_page": 100})
            if self.use_select:
                p["select"] = self.SELECT
            try:
                data = self.http.get_json(f"{OPENALEX}/works", params=p, tries=3,
                                          quota_statuses=(429, 409, 402))
            except QuotaError as e:
                self.stopped = str(e)
                break
            except SourceError as e:
                if e.status == 400 and self.use_select:
                    self.use_select = False
                    continue
                if e.status in (401, 403):
                    self.stopped = "인증키가 맞지 않음(HTTP %s)" % e.status
                    break
                raise
            for w in data.get("results") or []:
                d = normalize_doi(w.get("doi"))
                if not d:
                    continue
                info = {}
                ab = from_inverted_index(w.get("abstract_inverted_index"))
                if ab and len(ab) > 80:
                    info["abstract"] = ab
                    info["abs_src"] = "OpenAlex"
                oa = w.get("open_access") or {}
                if oa.get("is_oa") and oa.get("oa_url"):
                    info["oa_url"] = oa["oa_url"]
                    info["oa_status"] = oa.get("oa_status") or "oa"
                if w.get("cited_by_count") is not None:
                    info["cited"] = int(w["cited_by_count"])
                auths = w.get("authorships") or []
                if auths:
                    insts = auths[0].get("institutions") or []
                    if insts and insts[0].get("display_name"):
                        info["aff"] = insts[0]["display_name"]
                        if insts[0].get("country_code"):
                            info["country"] = insts[0]["country_code"]
                    elif auths[0].get("raw_affiliation_strings"):
                        info["aff"] = clean_title(auths[0]["raw_affiliation_strings"][0])[:220]
                out[d] = info
        return out

    def ping(self):
        data = self.http.get_json(f"{OPENALEX}/works", params=self._params(
            {"filter": "doi:10.1111/lcrp.12007", "per_page": 1}), tries=2, quota_statuses=(429, 409, 402))
        return (data.get("meta") or {}).get("count", 0)


# ── Semantic Scholar ─────────────────────────────────────────────

class SemanticScholar:
    key = "s2"

    def __init__(self, http, api_key=""):
        self.http = http
        self.api_key = api_key
        self.stopped = ""

    def lookup(self, dois):
        out = {}
        if self.stopped:
            return out
        headers = {"x-api-key": self.api_key} if self.api_key else None
        for batch in chunks([d for d in dois if _safe_doi(d)], 400):
            try:
                data = self.http.post_json(f"{S2}/graph/v1/paper/batch",
                                           params={"fields": "externalIds,abstract,openAccessPdf"},
                                           json_body={"ids": [f"DOI:{d}" for d in batch]},
                                           headers=headers, tries=3)
            except QuotaError as e:
                self.stopped = str(e)
                break
            if not isinstance(data, list):
                continue
            for d, p in zip(batch, data):
                if not p:
                    continue
                info = {}
                ab = clean_markup(p.get("abstract") or "")
                if ab and len(ab) > 80:
                    info["abstract"] = ab
                    info["abs_src"] = "Semantic Scholar"
                pdf = (p.get("openAccessPdf") or {}).get("url")
                if pdf:
                    info["oa_url"] = pdf
                    info["oa_status"] = "oa"
                if info:
                    out[d] = info
        return out

    def ping(self):
        r = self.http.request("GET", f"{S2}/graph/v1/paper/DOI:10.1111/lcrp.12007",
                              params={"fields": "title"}, headers={"x-api-key": self.api_key} if self.api_key else None,
                              tries=2, ok_statuses=(404,))
        return r.status_code


# ── Unpaywall ─────────────────────────────────────────────

class Unpaywall:
    key = "unpaywall"

    def __init__(self, http, email):
        self.http = http
        self.email = email
        self.stopped = ""

    def lookup(self, doi):
        if self.stopped:
            return {}
        try:
            r = self.http.request("GET", f"{UNPAYWALL}/v2/{quote(doi, safe='/')}",
                                  params={"email": self.email}, tries=2, ok_statuses=(404, 422))
        except QuotaError as e:
            self.stopped = str(e)
            return {}
        if r.status_code != 200:
            return {}
        try:
            data = r.json()
        except ValueError:
            return {}
        best = data.get("best_oa_location") or {}
        url = best.get("url_for_pdf") or best.get("url") or best.get("url_for_landing_page")
        if data.get("is_oa") and url:
            return {"oa_url": url, "oa_status": data.get("oa_status") or "oa"}
        return {"oa_status": "closed"}

    def ping(self):
        r = self.http.request("GET", f"{UNPAYWALL}/v2/10.1111/lcrp.12007", params={"email": self.email},
                              tries=2, ok_statuses=(404, 422))
        return r.status_code


# ── DeepL (한국어 번역) ─────────────────────────────────────────────

class DeepL:
    key = "deepl"

    def __init__(self, http, api_key):
        self.http = http
        self.api_key = api_key
        if DEEPL_OVERRIDE:
            self.base = DEEPL_OVERRIDE
        else:  # 무료 요금제 키는 끝이 :fx 이고 주소가 다르다
            self.base = "https://api-free.deepl.com" if api_key.endswith(":fx") else "https://api.deepl.com"

    def _h(self):
        return {"Authorization": f"DeepL-Auth-Key {self.api_key}"}

    def usage(self):
        d = self.http.get_json(f"{self.base}/v2/usage", headers=self._h(), tries=3, quota_statuses=(429, 456))
        return int(d.get("character_count") or 0), int(d.get("character_limit") or 0)

    def translate(self, texts, target="KO", source=None, glossary_id=None):
        body = {"text": texts, "target_lang": target, "show_billed_characters": True, "preserve_formatting": True}
        if source:
            body["source_lang"] = source
        if glossary_id:
            body["glossary_id"] = glossary_id
        d = self.http.post_json(f"{self.base}/v2/translate", json_body=body, headers=self._h(), tries=4,
                                quota_statuses=(429, 456))
        tr = d.get("translations") or []
        if len(tr) != len(texts):
            raise SourceError("번역 결과 수가 보낸 글 수와 맞지 않음")
        billed = sum(int(t.get("billed_characters") or len(src)) for t, src in zip(tr, texts))
        return [(t.get("text") or "").strip() for t in tr], billed

    def create_glossary(self, name, tsv, source="en", target="ko"):
        d = self.http.post_json(f"{self.base}/v2/glossaries", headers=self._h(), tries=2, json_body={
            "name": name, "source_lang": source, "target_lang": target, "entries": tsv, "entries_format": "tsv"})
        return d.get("glossary_id"), bool(d.get("ready", True))

    def delete_glossary(self, gid):
        self.http.request("DELETE", f"{self.base}/v2/glossaries/{gid}", headers=self._h(), tries=1,
                          ok_statuses=(404,))
