"""Step 1: Discover papers across OpenAlex, PubMed, Europe PMC, Crossref, Unpaywall, and Semantic Scholar."""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from tqdm import tqdm

from src.config import (
    CONTACT_EMAIL,
    INPUT_DIR,
    METADATA_DIR,
    NCBI_API_KEY,
    OPENALEX_API_KEY,
    RAW_CACHE_DIR,
    SEMANTIC_SCHOLAR_API_KEY,
    UNPAYWALL_EMAIL,
    build_session,
    clean_xml_tags,
    ensure_directories,
    format_apa_citation,
    normalize_doi,
    rate_limit,
    reconstruct_openalex_abstract,
    safe_article_id,
)

REQUEST_TIMEOUT = 20

# Journal prefixes/publishers that commonly provide legitimate direct OA PDFs
DIRECT_OA_PATTERNS = (
    ("10.1186/", lambda doi: f"https://link.springer.com/content/pdf/{doi}.pdf"),
    ("10.1038/s41598-", lambda doi: f"https://www.nature.com/articles/{doi.split('/', 1)[1]}.pdf"),
    ("10.3389/", lambda doi: f"https://www.frontiersin.org/articles/{doi}/pdf"),
    ("10.1136/bmjopen-", lambda doi: f"https://bmjopen.bmj.com/content/bmjopen/early/{doi}"),
)


def read_dois_from_input_dir(input_dir: Path = INPUT_DIR) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Scan all Excel/CSV files in input_dir and return (unique_dois, duplicates, invalid_rows)."""
    files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".xlsx", ".xlsm", ".csv"} and not p.name.startswith("~$")
    )
    if not files:
        raise FileNotFoundError(f"No Excel or CSV files found in {input_dir}")

    seen: dict[str, dict[str, Any]] = {}
    duplicates: list[dict[str, Any]] = []
    invalid_rows: list[dict[str, Any]] = []

    def handle_cell(file_name: str, sheet_name: str, row_idx: int, col_idx: int, raw_val: Any) -> None:
        doi, status = normalize_doi(raw_val)
        raw_str = "" if raw_val is None else str(raw_val).strip()
        if status == "empty":
            return
        if status == "invalid":
            invalid_rows.append(
                {
                    "source_file": file_name,
                    "sheet": sheet_name,
                    "row": row_idx,
                    "column": col_idx,
                    "raw_value": raw_str,
                    "reason": "Malformed or incomplete DOI",
                }
            )
            return

        loc = f"{file_name}:{sheet_name}:R{row_idx}C{col_idx}"
        if doi in seen:
            seen[doi]["source_locations"].append(loc)
            duplicates.append(
                {
                    "doi": doi,
                    "first_seen": seen[doi]["source_locations"][0],
                    "duplicate_at": loc,
                    "raw_value": raw_str,
                }
            )
        else:
            seen[doi] = {
                "article_id": f"ART-{len(seen) + 1:03d}",
                "doi": doi,
                "safe_id": safe_article_id(doi),
                "raw_value": raw_str,
                "source_locations": [loc],
            }

    for path in files:
        if path.suffix.lower() == ".csv":
            with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as fh:
                reader = csv.reader(fh)
                for r_idx, row in enumerate(reader, start=1):
                    for c_idx, val in enumerate(row, start=1):
                        handle_cell(path.name, "CSV", r_idx, c_idx, val)
        else:
            wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
            try:
                for sheet_name in wb.sheetnames:
                    ws = wb[sheet_name]
                    for r_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                        for c_idx, val in enumerate(row, start=1):
                            handle_cell(path.name, sheet_name, r_idx, c_idx, val)
            finally:
                wb.close()

    return list(seen.values()), duplicates, invalid_rows


def _get_json(session, source: str, url: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> tuple[dict[str, Any] | None, int | None]:
    rate_limit(source)
    try:
        resp = session.get(url, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
        status = resp.status_code
        if status == 200:
            return resp.json(), status
        return None, status
    except Exception:
        return None, None


def query_openalex(session, doi: str) -> dict[str, Any]:
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    params = {}
    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY
    data, status = _get_json(session, "openalex", url, params=params)
    if not data:
        return {"found": False, "status": status}

    oa = data.get("open_access") or {}
    best_loc = data.get("best_oa_location") or {}
    primary_loc = data.get("primary_location") or {}
    source_obj = primary_loc.get("source") or {}

    authors = []
    institutions = []
    countries = []
    seen_inst = set()
    seen_ctry = set()
    for auth in data.get("authorships") or []:
        a_obj = auth.get("author") or {}
        if a_obj.get("display_name"):
            authors.append(a_obj["display_name"])
        for inst in auth.get("institutions") or []:
            nm = inst.get("display_name")
            if nm and nm not in seen_inst:
                seen_inst.add(nm)
                institutions.append(nm)
            cc = inst.get("country_code")
            if cc and cc not in seen_ctry:
                seen_ctry.add(cc)
                countries.append(cc)
        for cc in auth.get("countries") or []:
            if cc and cc not in seen_ctry:
                seen_ctry.add(cc)
                countries.append(cc)

    topics = [
        {"name": t.get("display_name"), "score": t.get("score"), "field": (t.get("field") or {}).get("display_name"), "subfield": (t.get("subfield") or {}).get("display_name"), "domain": (t.get("domain") or {}).get("display_name")}
        for t in (data.get("topics") or [])[:8]
        if t.get("display_name")
    ]
    keywords = [kw.get("display_name") for kw in (data.get("keywords") or []) if kw.get("display_name")]
    concepts = [
        {"name": c.get("display_name"), "score": round(float(c.get("score") or 0), 3), "level": c.get("level")}
        for c in (data.get("concepts") or [])[:10]
        if c.get("display_name")
    ]
    funders = [
        {"name": g.get("funder_display_name"), "award_id": g.get("award_id")}
        for g in (data.get("grants") or [])
        if g.get("funder_display_name")
    ]

    ids = data.get("ids") or {}
    pmid = (ids.get("pmid") or "").split("/")[-1] or None
    pmcid = (ids.get("pmcid") or "").split("/")[-1] or None

    locations = []
    for loc in data.get("locations") or []:
        src = loc.get("source") or {}
        locations.append(
            {
                "is_oa": bool(loc.get("is_oa")),
                "pdf_url": loc.get("pdf_url"),
                "landing_page_url": loc.get("landing_page_url"),
                "license": loc.get("license"),
                "version": loc.get("version"),
                "source_name": src.get("display_name"),
                "host_type": src.get("type"),
            }
        )

    bib = data.get("biblio") or {}
    pages = ""
    if bib.get("first_page") and bib.get("last_page"):
        pages = f"{bib['first_page']}-{bib['last_page']}"
    elif bib.get("first_page"):
        pages = str(bib["first_page"])

    return {
        "found": True,
        "status": status,
        "openalex_id": (data.get("id") or "").split("/")[-1] or None,
        "openalex_url": data.get("id"),
        "title": data.get("title") or data.get("display_name"),
        "authors": authors,
        "year": data.get("publication_year"),
        "publication_date": data.get("publication_date"),
        "type": data.get("type"),
        "journal": source_obj.get("display_name"),
        "issn": source_obj.get("issn_l"),
        "publisher": source_obj.get("host_organization_name"),
        "volume": bib.get("volume"),
        "issue": bib.get("issue"),
        "pages": pages,
        "cited_by_count": data.get("cited_by_count"),
        "fwci": data.get("fwci"),
        "referenced_works_count": data.get("referenced_works_count"),
        "language": data.get("language"),
        "abstract": reconstruct_openalex_abstract(data.get("abstract_inverted_index")),
        "is_oa": bool(oa.get("is_oa")),
        "oa_status": oa.get("oa_status"),
        "oa_url": oa.get("oa_url"),
        "any_repository_has_fulltext": bool(oa.get("any_repository_has_fulltext")),
        "best_oa_pdf_url": best_loc.get("pdf_url"),
        "best_oa_landing_url": best_loc.get("landing_page_url"),
        "license": best_loc.get("license") or primary_loc.get("license"),
        "pmid": pmid,
        "pmcid": pmcid,
        "institutions": institutions,
        "countries": countries,
        "topics": topics,
        "keywords": keywords,
        "concepts": concepts,
        "funders": funders,
        "locations": locations,
        "is_retracted": bool(data.get("is_retracted")),
        "has_fulltext_in_openalex": bool(data.get("has_fulltext")),
        "counts_by_year": data.get("counts_by_year") or [],
    }


def query_pubmed(session, doi: str, hint_pmid: str | None = None) -> dict[str, Any]:
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    common: dict[str, Any] = {"tool": "policy_brief_pipeline", "email": CONTACT_EMAIL}
    if NCBI_API_KEY:
        common["api_key"] = NCBI_API_KEY

    pmid = hint_pmid
    if not pmid:
        rate_limit("pubmed")
        try:
            r = session.get(
                f"{base}/esearch.fcgi",
                params={**common, "db": "pubmed", "term": f'"{doi}"[DOI]', "retmode": "json", "retmax": 3},
                timeout=REQUEST_TIMEOUT,
            )
            if r.status_code == 200:
                ids = ((r.json().get("esearchresult") or {}).get("idlist")) or []
                if ids:
                    pmid = str(ids[0])
        except Exception:
            return {"found": False, "status": None}

    if not pmid:
        return {"found": False, "status": 200}

    rate_limit("pubmed")
    try:
        r = session.get(
            f"{base}/efetch.fcgi",
            params={**common, "db": "pubmed", "id": pmid, "retmode": "xml"},
            timeout=REQUEST_TIMEOUT,
        )
        if r.status_code != 200:
            return {"found": True, "pmid": pmid, "status": r.status_code}
        root = ET.fromstring(r.content)
    except Exception:
        return {"found": True, "pmid": pmid, "status": None}

    art = root.find(".//PubmedArticle")
    if art is None:
        return {"found": False, "pmid": pmid, "status": 200}

    title_el = art.find(".//ArticleTitle")
    title = clean_xml_tags(ET.tostring(title_el, encoding="unicode")) if title_el is not None else None

    abs_parts = []
    for abs_el in art.findall(".//Abstract/AbstractText"):
        label = abs_el.attrib.get("Label") or abs_el.attrib.get("NlmCategory") or ""
        txt = clean_xml_tags(ET.tostring(abs_el, encoding="unicode"))
        if txt:
            abs_parts.append(f"{label}: {txt}" if label else txt)
    abstract = "\n".join(abs_parts).strip()

    authors = []
    for au in art.findall(".//AuthorList/Author"):
        last = (au.findtext("LastName") or "").strip()
        fore = (au.findtext("ForeName") or "").strip()
        coll = (au.findtext("CollectiveName") or "").strip()
        if last or fore:
            authors.append(f"{fore} {last}".strip())
        elif coll:
            authors.append(coll)

    mesh = [m.text.strip() for m in art.findall(".//MeshHeadingList/MeshHeading/DescriptorName") if m.text]
    keywords = [k.text.strip() for k in art.findall(".//KeywordList/Keyword") if k.text]
    pub_types = [p.text.strip() for p in art.findall(".//PublicationTypeList/PublicationType") if p.text]
    journal = (art.findtext(".//Journal/Title") or "").strip() or None
    year_txt = (art.findtext(".//Journal/JournalIssue/PubDate/Year") or art.findtext(".//ArticleDate/Year") or "").strip()
    year = int(year_txt) if year_txt.isdigit() else None
    volume = (art.findtext(".//Journal/JournalIssue/Volume") or "").strip() or None
    issue = (art.findtext(".//Journal/JournalIssue/Issue") or "").strip() or None
    pages = (art.findtext(".//Pagination/MedlinePgn") or "").strip() or None

    pmcid = None
    for aid in art.findall(".//PubmedData/ArticleIdList/ArticleId"):
        if aid.attrib.get("IdType") == "pmc" and aid.text:
            pmcid = aid.text.strip()

    return {
        "found": True,
        "status": 200,
        "pmid": pmid,
        "pmcid": pmcid,
        "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        "pmc_url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/" if pmcid else None,
        "title": title,
        "authors": authors,
        "abstract": abstract,
        "journal": journal,
        "year": year,
        "volume": volume,
        "issue": issue,
        "pages": pages,
        "mesh_terms": mesh,
        "keywords": keywords,
        "publication_types": pub_types,
    }


def query_europepmc(session, doi: str) -> dict[str, Any]:
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    data, status = _get_json(
        session,
        "europepmc",
        url,
        params={"query": f'DOI:"{doi}"', "format": "json", "resultType": "core", "pageSize": 5},
    )
    if not data:
        return {"found": False, "status": status}

    results = ((data.get("resultList") or {}).get("result")) or []
    if not results:
        return {"found": False, "status": status}

    rec = results[0]
    pmcid = rec.get("pmcid")
    full_text_urls = []
    for u in ((rec.get("fullTextUrlList") or {}).get("fullTextUrl")) or []:
        full_text_urls.append(
            {
                "url": u.get("url"),
                "availability": u.get("availability"),
                "documentStyle": u.get("documentStyle"),
                "site": u.get("site"),
            }
        )

    is_oa = str(rec.get("isOpenAccess") or "").upper() == "Y"
    in_pmc = str(rec.get("inPMC") or "").upper() == "Y"
    has_pdf = str(rec.get("hasPDF") or "").upper() == "Y"
    in_epmc = str(rec.get("inEPMC") or "").upper() == "Y"

    xml_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXml" if (pmcid and (is_oa or in_epmc)) else None
    pdf_url = f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf" if (pmcid and (is_oa or has_pdf)) else None

    return {
        "found": True,
        "status": status,
        "id": rec.get("id"),
        "source": rec.get("source"),
        "pmid": rec.get("pmid"),
        "pmcid": pmcid,
        "title": rec.get("title"),
        "abstract": clean_xml_tags(rec.get("abstractText") or ""),
        "journal": rec.get("journalTitle") or ((rec.get("journalInfo") or {}).get("journal") or {}).get("title"),
        "year": int(rec["pubYear"]) if str(rec.get("pubYear") or "").isdigit() else None,
        "cited_by_count": rec.get("citedByCount"),
        "is_oa": is_oa,
        "in_pmc": in_pmc,
        "in_epmc": in_epmc,
        "has_pdf": has_pdf,
        "has_text_mined_terms": str(rec.get("hasTextMinedTerms") or "").upper() == "Y",
        "license": rec.get("license"),
        "pub_types": ((rec.get("pubTypeList") or {}).get("pubType")) or [],
        "keywords": ((rec.get("keywordList") or {}).get("keyword")) or [],
        "full_text_xml_url": xml_url,
        "europepmc_pdf_url": pdf_url,
        "full_text_urls": full_text_urls,
        "europepmc_url": f"https://europepmc.org/article/{rec.get('source', 'MED')}/{rec.get('id')}" if rec.get("id") else None,
    }


def query_crossref(session, doi: str) -> dict[str, Any]:
    url = f"https://api.crossref.org/works/{doi}"
    data, status = _get_json(session, "crossref", url)
    if not data or not data.get("message"):
        return {"found": False, "status": status}

    msg = data["message"]
    title = (msg.get("title") or [None])[0]
    journal = (msg.get("container-title") or [None])[0]

    authors = []
    for a in msg.get("author") or []:
        given = (a.get("given") or "").strip()
        family = (a.get("family") or "").strip()
        name = f"{given} {family}".strip() or (a.get("name") or "").strip()
        if name:
            authors.append(name)

    year = None
    for key in ("published-print", "published-online", "issued", "created"):
        parts = ((msg.get(key) or {}).get("date-parts")) or []
        if parts and parts[0] and str(parts[0][0]).isdigit():
            year = int(parts[0][0])
            break

    links = []
    for lk in msg.get("link") or []:
        if lk.get("URL"):
            links.append(
                {
                    "url": lk["URL"],
                    "content_type": lk.get("content-type"),
                    "intended_application": lk.get("intended-application"),
                }
            )

    licenses = [l.get("URL") for l in (msg.get("license") or []) if l.get("URL")]
    funders = [
        {"name": f.get("name"), "award": ", ".join(f.get("award") or [])}
        for f in (msg.get("funder") or [])
        if f.get("name")
    ]

    return {
        "found": True,
        "status": status,
        "title": clean_xml_tags(title or "") or None,
        "authors": authors,
        "journal": journal,
        "publisher": msg.get("publisher"),
        "year": year,
        "volume": msg.get("volume"),
        "issue": msg.get("issue"),
        "pages": msg.get("page"),
        "type": msg.get("type"),
        "abstract": clean_xml_tags(msg.get("abstract") or ""),
        "cited_by_count": msg.get("is-referenced-by-count"),
        "reference_count": msg.get("reference-count"),
        "licenses": licenses,
        "links": links,
        "funders": funders,
        "url": msg.get("URL") or f"https://doi.org/{doi}",
    }


def query_unpaywall(session, doi: str) -> dict[str, Any]:
    url = f"https://api.unpaywall.org/v2/{doi}"
    data, status = _get_json(session, "unpaywall", url, params={"email": UNPAYWALL_EMAIL})
    if not data:
        return {"found": False, "status": status}

    best = data.get("best_oa_location") or {}
    locs = []
    for l in data.get("oa_locations") or []:
        locs.append(
            {
                "url_for_pdf": l.get("url_for_pdf"),
                "url_for_landing_page": l.get("url_for_landing_page"),
                "host_type": l.get("host_type"),
                "license": l.get("license"),
                "version": l.get("version"),
                "evidence": l.get("evidence"),
            }
        )

    return {
        "found": True,
        "status": status,
        "is_oa": bool(data.get("is_oa")),
        "oa_status": data.get("oa_status"),
        "best_oa_pdf_url": best.get("url_for_pdf"),
        "best_oa_landing_url": best.get("url_for_landing_page"),
        "license": best.get("license"),
        "oa_locations": locs,
    }


def query_semanticscholar(session, doi: str) -> dict[str, Any]:
    fields = "title,year,citationCount,influentialCitationCount,openAccessPdf,tldr,externalIds,fieldsOfStudy,publicationTypes,abstract,url,isOpenAccess,journal"
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}"
    headers = {"x-api-key": SEMANTIC_SCHOLAR_API_KEY} if SEMANTIC_SCHOLAR_API_KEY else {}
    data, status = _get_json(session, "semanticscholar", url, params={"fields": fields}, headers=headers)
    if not data:
        return {"found": False, "status": status}

    oa_pdf = data.get("openAccessPdf") or {}
    ext = data.get("externalIds") or {}
    return {
        "found": True,
        "status": status,
        "paper_id": data.get("paperId"),
        "url": data.get("url"),
        "title": data.get("title"),
        "year": data.get("year"),
        "abstract": data.get("abstract") or "",
        "citation_count": data.get("citationCount"),
        "influential_citation_count": data.get("influentialCitationCount"),
        "is_oa": bool(data.get("isOpenAccess")),
        "oa_pdf_url": oa_pdf.get("url"),
        "oa_pdf_status": oa_pdf.get("status"),
        "tldr": (data.get("tldr") or {}).get("text"),
        "fields_of_study": data.get("fieldsOfStudy") or [],
        "publication_types": data.get("publicationTypes") or [],
        "pmid": str(ext["PubMed"]) if ext.get("PubMed") else None,
        "pmcid": ext.get("PubMedCentral") or None,
    }


def collect_fulltext_candidates(doi: str, raw: dict[str, Any]) -> list[dict[str, Any]]:
    """Build a prioritized, deduplicated list of legitimate OA full-text candidate URLs."""
    candidates: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    def add(url: str | None, source: str, kind: str, priority: int, is_oa_hint: bool = True, note: str = "") -> None:
        if not url or not isinstance(url, str):
            return
        u = url.strip()
        if not u.startswith(("http://", "https://")) or u in seen_urls:
            return
        seen_urls.add(u)
        candidates.append(
            {
                "url": u,
                "source": source,
                "kind": kind,  # 'xml', 'pdf', 'html'
                "priority": priority,
                "is_oa_hint": is_oa_hint,
                "note": note,
            }
        )

    epmc = raw.get("europepmc") or {}
    pm = raw.get("pubmed") or {}
    oa = raw.get("openalex") or {}
    up = raw.get("unpaywall") or {}
    ss = raw.get("semanticscholar") or {}
    cr = raw.get("crossref") or {}

    pmcid = epmc.get("pmcid") or pm.get("pmcid") or oa.get("pmcid") or ss.get("pmcid")
    if pmcid and not str(pmcid).upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"

    # Priority 1: Structured JATS XML from Europe PMC / PMC (cleanest full-text source!)
    if pmcid:
        add(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXml", "europepmc", "xml", 1, True, f"PMCID={pmcid}")
        add(f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf", "europepmc", "pdf", 2, True, f"PMCID={pmcid}")
        add(f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/", "pmc", "html", 5, True, f"PMCID={pmcid}")

    # Priority 2: Best OA PDF URLs from Unpaywall, OpenAlex, Semantic Scholar
    add(up.get("best_oa_pdf_url"), "unpaywall", "pdf", 2, True, "best_oa_location")
    add(oa.get("best_oa_pdf_url"), "openalex", "pdf", 2, True, "best_oa_location")
    add(ss.get("oa_pdf_url"), "semanticscholar", "pdf", 3, True, f"status={ss.get('oa_pdf_status')}")

    for loc in up.get("oa_locations") or []:
        add(loc.get("url_for_pdf"), "unpaywall", "pdf", 3, True, f"host={loc.get('host_type')}")
    for loc in oa.get("locations") or []:
        if loc.get("is_oa"):
            add(loc.get("pdf_url"), "openalex", "pdf", 3, True, f"source={loc.get('source_name')}")

    # Priority 3: Europe PMC listed fullTextUrlList
    for fu in epmc.get("full_text_urls") or []:
        style = (fu.get("documentStyle") or "").lower()
        avail = (fu.get("availability") or "").lower()
        is_free = "open" in avail or "free" in avail
        if is_free:
            if style == "pdf":
                add(fu.get("url"), "europepmc", "pdf", 3, True, fu.get("site") or "")
            elif style in {"html", "doi"}:
                add(fu.get("url"), "europepmc", "html", 6, True, fu.get("site") or "")

    # Priority 4: Research Square preprints (open access)
    rs_match = re.match(r"10\.21203/rs\.3\.(rs-\d+)/v(\d+)", doi, re.IGNORECASE)
    if rs_match:
        rs_id, ver = rs_match.group(1), rs_match.group(2)
        add(f"https://www.researchsquare.com/article/{rs_id}/v{ver}.pdf", "researchsquare", "pdf", 2, True, "Preprint OA PDF")
        add(f"https://www.researchsquare.com/article/{rs_id}/v{ver}", "researchsquare", "html", 6, True, "Preprint OA HTML")

    # Priority 5: Direct publisher OA patterns for known OA journals
    for prefix, builder in DIRECT_OA_PATTERNS:
        if doi.startswith(prefix):
            add(builder(doi), "publisher_oa", "pdf", 4, bool(oa.get("is_oa") or up.get("is_oa") or epmc.get("is_oa")), f"OA pattern {prefix}")

    # Priority 6: Crossref full-text links (text-mining / OA PDF or XML)
    for lk in cr.get("links") or []:
        ct = (lk.get("content_type") or "").lower()
        if "pdf" in ct:
            add(lk.get("url"), "crossref", "pdf", 4, bool(oa.get("is_oa") or up.get("is_oa")), ct)
        elif "xml" in ct:
            add(lk.get("url"), "crossref", "xml", 4, bool(oa.get("is_oa") or up.get("is_oa")), ct)

    # Priority 7: OA landing pages (for extracting meta citation_pdf_url or OA HTML)
    add(up.get("best_oa_landing_url"), "unpaywall", "html", 6, True, "best_oa_landing")
    add(oa.get("best_oa_landing_url"), "openalex", "html", 6, True, "best_oa_landing")
    add(oa.get("oa_url"), "openalex", "html", 6, bool(oa.get("is_oa")), "oa_url")
    if cr.get("url"):
        add(cr.get("url"), "doi_landing", "html", 7, bool(oa.get("is_oa") or up.get("is_oa")), "publisher_landing")

    candidates.sort(key=lambda c: c["priority"])
    return candidates


def merge_article_record(entry: dict[str, Any], raw: dict[str, Any]) -> dict[str, Any]:
    """Merge multi-source metadata into a clean, canonical, traceable article record."""
    oa = raw.get("openalex") or {}
    pm = raw.get("pubmed") or {}
    epmc = raw.get("europepmc") or {}
    cr = raw.get("crossref") or {}
    up = raw.get("unpaywall") or {}
    ss = raw.get("semanticscholar") or {}

    sources_found = [
        name for name, obj in (
            ("OpenAlex", oa),
            ("PubMed", pm),
            ("EuropePMC", epmc),
            ("Crossref", cr),
            ("Unpaywall", up),
            ("SemanticScholar", ss),
        )
        if obj.get("found")
    ]

    # Pick richest abstract (prefer PubMed structured -> Europe PMC -> OpenAlex -> Semantic Scholar -> Crossref)
    abstract = ""
    abstract_source = ""
    for src_name, txt in (
        ("PubMed", pm.get("abstract") or ""),
        ("EuropePMC", epmc.get("abstract") or ""),
        ("OpenAlex", oa.get("abstract") or ""),
        ("SemanticScholar", ss.get("abstract") or ""),
        ("Crossref", cr.get("abstract") or ""),
    ):
        if len(txt.strip()) > len(abstract):
            abstract = txt.strip()
            abstract_source = src_name

    # Pick best title, authors, journal, year
    title = oa.get("title") or pm.get("title") or epmc.get("title") or cr.get("title") or ss.get("title") or ""
    authors = oa.get("authors") or pm.get("authors") or cr.get("authors") or []
    journal = oa.get("journal") or pm.get("journal") or epmc.get("journal") or cr.get("journal") or ""
    year = oa.get("year") or pm.get("year") or epmc.get("year") or cr.get("year") or ss.get("year")
    volume = oa.get("volume") or pm.get("volume") or cr.get("volume") or ""
    issue = oa.get("issue") or pm.get("issue") or cr.get("issue") or ""
    pages = oa.get("pages") or pm.get("pages") or cr.get("pages") or ""
    publisher = oa.get("publisher") or cr.get("publisher") or ""

    # Citation count: max trustworthy count across OpenAlex, Semantic Scholar, Crossref, EuropePMC
    cit_counts = [c for c in (oa.get("cited_by_count"), ss.get("citation_count"), cr.get("cited_by_count"), epmc.get("cited_by_count")) if isinstance(c, int)]
    cited_by_count = oa.get("cited_by_count") if isinstance(oa.get("cited_by_count"), int) else (max(cit_counts) if cit_counts else 0)

    pmid = pm.get("pmid") or epmc.get("pmid") or oa.get("pmid") or ss.get("pmid")
    pmcid = epmc.get("pmcid") or pm.get("pmcid") or oa.get("pmcid") or ss.get("pmcid")
    if pmcid and not str(pmcid).upper().startswith("PMC"):
        pmcid = f"PMC{pmcid}"

    is_oa = bool(up.get("is_oa") or oa.get("is_oa") or epmc.get("is_oa") or ss.get("is_oa") or entry["doi"].startswith("10.21203/rs."))
    oa_status = up.get("oa_status") or oa.get("oa_status") or ("green" if entry["doi"].startswith("10.21203/rs.") else ("open" if is_oa else "closed"))
    work_type = oa.get("type") or cr.get("type") or ("preprint" if entry["doi"].startswith("10.21203/rs.") else "unknown")

    keywords = sorted({k.strip() for k in (pm.get("keywords") or []) + (oa.get("keywords") or []) + (epmc.get("keywords") or []) if k and k.strip()})
    mesh_terms = sorted({m.strip() for m in (pm.get("mesh_terms") or []) if m and m.strip()})
    candidates = collect_fulltext_candidates(entry["doi"], raw)

    # Determine preliminary Step 1 full-text discovery status
    has_pdf_or_xml_cand = any(c["kind"] in {"xml", "pdf"} and c["is_oa_hint"] for c in candidates)
    if not sources_found:
        ft_discovery_status = "NOT_FOUND_IN_APIS"
    elif pmcid and epmc.get("full_text_xml_url"):
        ft_discovery_status = "OA_XML_AND_PDF_CANDIDATE"
    elif has_pdf_or_xml_cand:
        ft_discovery_status = "OA_FULLTEXT_CANDIDATE"
    elif abstract:
        ft_discovery_status = "ABSTRACT_ONLY_LIKELY"
    else:
        ft_discovery_status = "METADATA_ONLY"

    rec: dict[str, Any] = {
        "article_id": entry["article_id"],
        "doi": entry["doi"],
        "safe_id": entry["safe_id"],
        "doi_url": f"https://doi.org/{entry['doi']}",
        "source_locations": entry["source_locations"],
        "sources_found": sources_found,
        "sources_count": len(sources_found),
        "title": title,
        "authors": authors,
        "first_author": authors[0] if authors else "",
        "authors_count": len(authors),
        "year": year,
        "publication_date": oa.get("publication_date") or "",
        "journal": journal,
        "publisher": publisher,
        "volume": volume,
        "issue": issue,
        "pages": pages,
        "type": work_type,
        "publication_types": pm.get("publication_types") or epmc.get("pub_types") or ss.get("publication_types") or [],
        "is_oa": is_oa,
        "oa_status": oa_status,
        "license": up.get("license") or oa.get("license") or epmc.get("license") or "",
        "is_retracted": bool(oa.get("is_retracted")),
        "cited_by_count": cited_by_count,
        "cited_by_openalex": oa.get("cited_by_count"),
        "cited_by_semanticscholar": ss.get("citation_count"),
        "cited_by_crossref": cr.get("cited_by_count"),
        "influential_citation_count": ss.get("influential_citation_count"),
        "fwci": oa.get("fwci"),
        "referenced_works_count": oa.get("referenced_works_count") or cr.get("reference_count"),
        "abstract": abstract,
        "abstract_source": abstract_source,
        "abstract_chars": len(abstract),
        "tldr": ss.get("tldr") or "",
        "pmid": pmid,
        "pmcid": pmcid,
        "openalex_id": oa.get("openalex_id"),
        "pubmed_url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        "pmc_url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/" if pmcid else "",
        "openalex_url": oa.get("openalex_url") or "",
        "europepmc_url": epmc.get("europepmc_url") or "",
        "semanticscholar_url": ss.get("url") or "",
        "keywords": keywords,
        "mesh_terms": mesh_terms,
        "topics": oa.get("topics") or [],
        "concepts": oa.get("concepts") or [],
        "institutions": oa.get("institutions") or [],
        "countries": oa.get("countries") or [],
        "funders": oa.get("funders") or cr.get("funders") or [],
        "fulltext_discovery_status": ft_discovery_status,
        "fulltext_candidates": candidates,
        "fulltext_candidates_count": len(candidates),
    }
    rec["apa_citation"] = format_apa_citation(rec)
    return rec


def discover_single_article(entry: dict[str, Any], force: bool = False) -> dict[str, Any]:
    cache_path = RAW_CACHE_DIR / f"{entry['safe_id']}.json"
    raw: dict[str, Any]
    if cache_path.exists() and not force:
        with cache_path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)
    else:
        session = build_session()
        doi = entry["doi"]
        oa = query_openalex(session, doi)
        epmc = query_europepmc(session, doi)
        hint_pmid = epmc.get("pmid") or oa.get("pmid")
        pm = query_pubmed(session, doi, hint_pmid=hint_pmid)
        cr = query_crossref(session, doi)
        up = query_unpaywall(session, doi)
        ss = query_semanticscholar(session, doi)
        raw = {
            "doi": doi,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "openalex": oa,
            "pubmed": pm,
            "europepmc": epmc,
            "crossref": cr,
            "unpaywall": up,
            "semanticscholar": ss,
        }
        with cache_path.open("w", encoding="utf-8") as fh:
            json.dump(raw, fh, ensure_ascii=False, indent=2)

    return merge_article_record(entry, raw)


def _style_header(ws, row: int = 1, fill_hex: str = "1E3A5F") -> None:
    fill = PatternFill("solid", fgColor=fill_hex)
    font = Font(color="FFFFFF", bold=True, size=10)
    for cell in ws[row]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 24


def _auto_width(ws, max_w: int = 55) -> None:
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        lengths = [len(str(ws.cell(r, col_idx).value or "")) for r in range(1, min(ws.max_row + 1, 120))]
        best = max(lengths, default=10)
        ws.column_dimensions[col_letter].width = min(max(best + 2, 10), max_w)


def export_step1_excel(records: list[dict[str, Any]], duplicates: list[dict[str, Any]], invalid_rows: list[dict[str, Any]], out_path: Path) -> None:
    wb = openpyxl.Workbook()

    # Summary sheet
    ws_sum = wb.active
    ws_sum.title = "Discovery Summary"
    ws_sum.append(["Metric", "Count", "Notes"])
    _style_header(ws_sum)
    total = len(records)
    summary_rows = [
        ("Unique Valid DOIs Processed", total, "Deduplicated across all Excel/CSV files in list_of_articles/"),
        ("Duplicate DOI Entries Removed", len(duplicates), "Recorded in 'Invalid & Duplicates' sheet"),
        ("Invalid / Incomplete DOI Rows", len(invalid_rows), "Flagged without stopping pipeline"),
        ("Found in OpenAlex", sum("OpenAlex" in r["sources_found"] for r in records), "Metadata, citations, topics, OA locations"),
        ("Found in PubMed", sum("PubMed" in r["sources_found"] for r in records), "PMID, MeSH terms, structured abstract"),
        ("Found in Europe PMC", sum("EuropePMC" in r["sources_found"] for r in records), "OA status, PMCID, JATS XML/PDF links"),
        ("Found in Crossref", sum("Crossref" in r["sources_found"] for r in records), "Publisher metadata, licenses, full-text links"),
        ("Found in Unpaywall", sum("Unpaywall" in r["sources_found"] for r in records), "Repository & publisher OA PDF lookup"),
        ("Found in Semantic Scholar", sum("SemanticScholar" in r["sources_found"] for r in records), "TLDR, influential citations, OA PDF"),
        ("Open Access (any source)", sum(r["is_oa"] for r in records), "gold/green/hybrid/bronze/preprint OA"),
        ("Has Abstract", sum(bool(r["abstract"]) for r in records), "From PubMed/EuropePMC/OpenAlex/S2/Crossref"),
        ("Has PMCID (PMC Full Text)", sum(bool(r["pmcid"]) for r in records), "Eligible for JATS XML + PDF extraction"),
        ("OA Full-Text Candidates", sum(r["fulltext_discovery_status"].startswith("OA_") for r in records), "Checked & downloaded in Step 2"),
        ("Not Found in Any API", sum(r["sources_count"] == 0 for r in records), "Verify DOI validity or publisher indexing"),
    ]
    for row in summary_rows:
        ws_sum.append(list(row))
    ws_sum.freeze_panes = "A2"
    _auto_width(ws_sum, 60)

    # Articles Master sheet
    ws_m = wb.create_sheet("Articles Master")
    headers = [
        "Article ID", "DOI", "Title", "First Author", "Authors", "Year", "Journal", "Publisher",
        "Type", "OA Status", "Is OA", "License", "Sources Found", "Sources Count",
        "Citations", "FWCI", "PMID", "PMCID", "OpenAlex ID", "Has Abstract", "Abstract Source",
        "Full-Text Discovery Status", "OA Candidate URLs", "Top Keywords / MeSH", "Source Excel Rows",
        "DOI URL", "APA Citation",
    ]
    ws_m.append(headers)
    _style_header(ws_m)
    for r in records:
        top_kw = "; ".join((r["mesh_terms"] or r["keywords"])[:8])
        ws_m.append([
            r["article_id"], r["doi"], r["title"], r["first_author"], "; ".join(r["authors"][:10]),
            r["year"], r["journal"], r["publisher"], r["type"], r["oa_status"], "Yes" if r["is_oa"] else "No",
            r["license"], ", ".join(r["sources_found"]), r["sources_count"], r["cited_by_count"],
            r["fwci"], r["pmid"], r["pmcid"], r["openalex_id"], "Yes" if r["abstract"] else "No",
            r["abstract_source"], r["fulltext_discovery_status"], r["fulltext_candidates_count"],
            top_kw, "; ".join(r["source_locations"]), r["doi_url"], r["apa_citation"],
        ])
    ws_m.freeze_panes = "C2"
    ws_m.auto_filter.ref = ws_m.dimensions
    _auto_width(ws_m, 50)

    # Candidates sheet
    ws_c = wb.create_sheet("Full-Text Candidates")
    ws_c.append(["Article ID", "DOI", "Priority", "Kind", "Source", "OA Hint", "URL", "Note"])
    _style_header(ws_c, fill_hex="2C5E4F")
    for r in records:
        for c in r["fulltext_candidates"]:
            ws_c.append([r["article_id"], r["doi"], c["priority"], c["kind"], c["source"], "Yes" if c["is_oa_hint"] else "No", c["url"], c["note"]])
    ws_c.freeze_panes = "A2"
    ws_c.auto_filter.ref = ws_c.dimensions
    _auto_width(ws_c, 70)

    # Invalid & Duplicates sheet
    ws_i = wb.create_sheet("Invalid & Duplicates")
    ws_i.append(["Issue Type", "Value / DOI", "Location", "Details"])
    _style_header(ws_i, fill_hex="8B3A3A")
    for d in duplicates:
        ws_i.append(["Duplicate DOI", d["doi"], d["duplicate_at"], f"First seen at {d['first_seen']}"])
    for inv in invalid_rows:
        ws_i.append(["Invalid DOI", inv["raw_value"], f"{inv['source_file']}:{inv['sheet']}:R{inv['row']}C{inv['column']}", inv["reason"]])
    ws_i.freeze_panes = "A2"
    _auto_width(ws_i, 65)

    wb.save(out_path)


def run_step1(force: bool = False, max_workers: int = 4) -> dict[str, Any]:
    ensure_directories()
    entries, duplicates, invalid_rows = read_dois_from_input_dir(INPUT_DIR)
    print(f"[Step 1] Found {len(entries)} unique valid DOIs, {len(duplicates)} duplicate(s), {len(invalid_rows)} invalid row(s).")

    records_by_id: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(discover_single_article, e, force): e["article_id"] for e in entries}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Step 1: Multi-source discovery"):
            rec = fut.result()
            records_by_id[rec["article_id"]] = rec

    records = [records_by_id[e["article_id"]] for e in entries]
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_dir": str(INPUT_DIR),
        "total_unique_dois": len(records),
        "duplicates": duplicates,
        "invalid_rows": invalid_rows,
        "articles": records,
    }
    json_path = METADATA_DIR / "articles_metadata.json"
    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)

    excel_path = METADATA_DIR / "step1_discovery_report.xlsx"
    export_step1_excel(records, duplicates, invalid_rows, excel_path)

    print(f"[Step 1] Done! OA={sum(r['is_oa'] for r in records)}/{len(records)}, "
          f"Abstracts={sum(bool(r['abstract']) for r in records)}/{len(records)}, "
          f"PMCIDs={sum(bool(r['pmcid']) for r in records)}/{len(records)}")
    print(f"[Step 1] Saved: {json_path} and {excel_path}")
    return payload


if __name__ == "__main__":
    run_step1()
