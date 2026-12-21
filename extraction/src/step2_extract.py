"""Step 2: Download and extract verified open-access full texts (JATS XML, PDF, OA HTML) with section parsing."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import openpyxl
import pymupdf
from bs4 import BeautifulSoup
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from tqdm import tqdm

from src.config import (
    FULLTEXT_DIR,
    HTML_DIR,
    METADATA_DIR,
    PDF_DIR,
    TEXT_DIR,
    XML_DIR,
    build_session,
    clean_xml_tags,
    ensure_directories,
    is_valid_jats_xml,
    is_valid_pdf_bytes,
    rate_limit,
)

DOWNLOAD_TIMEOUT = 35
MAX_PDF_BYTES = 45 * 1024 * 1024  # 45 MB safety cap
MIN_FULLTEXT_WORDS = 350

PAYWALL_MARKERS = (
    "purchase this article",
    "buy this article",
    "rent this article",
    "access through your institution",
    "subscribe to read",
    "verify you are human",
    "cf-browser-verification",
    "recaptcha",
    "hcaptcha",
    "just a moment...",
    "sign in to access",
    "log in to view",
)

SECTION_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("abstract", re.compile(r"^\s*(?:\d+\.?\s*)?abstract\s*$", re.I)),
    ("introduction", re.compile(r"^\s*(?:\d+\.?\s*)?(?:introduction|background(?:\s+and\s+(?:aims?|objectives?))?)\s*$", re.I)),
    ("methods", re.compile(r"^\s*(?:\d+\.?\s*)?(?:materials?\s+and\s+methods?|methods?(?:\s+and\s+materials?)?|methodology|study\s+design(?:\s+and\s+methods?)?|patients?\s+and\s+methods?|participants?\s+and\s+methods?|subjects?\s+and\s+methods?)\s*$", re.I)),
    ("results", re.compile(r"^\s*(?:\d+\.?\s*)?(?:results?(?:\s+and\s+discussion)?|findings?)\s*$", re.I)),
    ("discussion", re.compile(r"^\s*(?:\d+\.?\s*)?discussion\s*$", re.I)),
    ("limitations", re.compile(r"^\s*(?:\d+\.?\s*)?(?:strengths?\s+and\s+limitations?|limitations?)\s*$", re.I)),
    ("conclusion", re.compile(r"^\s*(?:\d+\.?\s*)?(?:conclusions?(?:\s+and\s+(?:recommendations?|implications?))?|summary\s+and\s+conclusions?|implications?\s+for\s+(?:policy|practice))\s*$", re.I)),
    ("funding", re.compile(r"^\s*(?:\d+\.?\s*)?(?:funding|financial\s+support|acknowledg(?:e)?ments?\s+and\s+funding)\s*$", re.I)),
    ("references", re.compile(r"^\s*(?:\d+\.?\s*)?(?:references|bibliography|literature\s+cited)\s*$", re.I)),
]


def _word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text or ""))


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _element_text(el: ET.Element | None) -> str:
    if el is None:
        return ""
    raw = "".join(el.itertext())
    return re.sub(r"\s+", " ", raw).strip()


def _classify_section(heading: str) -> str:
    h = re.sub(r"\s+", " ", (heading or "")).strip(" :.-")
    hl = h.lower()
    if any(k in hl for k in ("conclusion", "implication", "take-home")):
        return "conclusion"
    if "limitation" in hl:
        return "limitations"
    if "discussion" in hl and "result" not in hl:
        return "discussion"
    if "result" in hl or "finding" in hl:
        return "results"
    if any(k in hl for k in ("method", "material", "study design", "participant", "sampling", "statistical analysis", "data collection")):
        return "methods"
    if any(k in hl for k in ("introduction", "background", "rationale", "objective")):
        return "introduction"
    if "abstract" in hl:
        return "abstract"
    if "funding" in hl or "grant" in hl:
        return "funding"
    if "ethic" in hl:
        return "ethics"
    if "reference" in hl:
        return "references"
    return "other"


def parse_jats_xml(xml_text: str) -> dict[str, Any]:
    """Extract clean structured full text, sections, and table snippets from JATS/PMC XML."""
    root = ET.fromstring(xml_text)
    sections: dict[str, list[str]] = {
        "abstract": [],
        "introduction": [],
        "methods": [],
        "results": [],
        "discussion": [],
        "limitations": [],
        "conclusion": [],
        "funding": [],
        "ethics": [],
        "other": [],
    }
    tables_text: list[str] = []

    for ab in root.findall(".//{*}abstract"):
        txt = _element_text(ab)
        if txt:
            sections["abstract"].append(txt)

    body = root.find(".//{*}body")
    if body is not None:
        # Walk top-level sections inside body
        top_secs = [ch for ch in list(body) if _local_tag(ch.tag) == "sec"]
        if top_secs:
            for sec in top_secs:
                title_el = next((ch for ch in list(sec) if _local_tag(ch.tag) == "title"), None)
                heading = _element_text(title_el)
                bucket = _classify_section(heading)
                if bucket == "references":
                    continue
                sec_txt = _element_text(sec)
                if heading and sec_txt.startswith(heading):
                    sec_txt = sec_txt[len(heading):].strip()
                if sec_txt:
                    sections.setdefault(bucket, []).append(f"[{heading}] {sec_txt}" if heading else sec_txt)
        else:
            txt = _element_text(body)
            if txt:
                sections["other"].append(txt)

    for tw in root.findall(".//{*}table-wrap"):
        label = _element_text(tw.find(".//{*}label"))
        caption = _element_text(tw.find(".//{*}caption"))
        tbl = _element_text(tw.find(".//{*}table"))
        snippet = " | ".join(p for p in (label, caption, tbl[:1800]) if p)
        if snippet:
            tables_text.append(snippet)

    # Funding & ethics notes outside body
    for grp in root.findall(".//{*}funding-group"):
        txt = _element_text(grp)
        if txt:
            sections["funding"].append(txt)

    joined_sections = {k: "\n\n".join(v).strip() for k, v in sections.items() if v}
    full_parts = []
    for key in ("abstract", "introduction", "methods", "results", "discussion", "limitations", "conclusion", "other"):
        if joined_sections.get(key):
            full_parts.append(f"## {key.upper()}\n{joined_sections[key]}")
    full_text = "\n\n".join(full_parts).strip()

    return {
        "full_text": full_text,
        "sections": joined_sections,
        "tables": tables_text,
        "tables_count": len(tables_text),
        "word_count": _word_count(full_text),
        "page_count": None,
    }


def split_plain_text_sections(text: str) -> dict[str, str]:
    """Segment extracted PDF/HTML plain text into logical scholarly sections."""
    lines = text.splitlines()
    buckets: dict[str, list[str]] = {"preamble": []}
    current = "preamble"

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        matched_bucket = None
        if len(stripped) <= 90:
            for name, pat in SECTION_RULES:
                if pat.match(stripped):
                    matched_bucket = name
                    break
            # Secondary match for numbered headings like "3. Results" or "4 Discussion"
            if not matched_bucket and re.match(r"^(?:\d{1,2}\.?\s+)?[A-Za-z][A-Za-z\s,&/-]{2,55}$", stripped):
                candidate = _classify_section(stripped)
                if candidate != "other" and len(stripped.split()) <= 7:
                    matched_bucket = candidate
        if matched_bucket:
            current = matched_bucket
            buckets.setdefault(current, [])
            continue
        buckets.setdefault(current, []).append(stripped)

    return {k: "\n".join(v).strip() for k, v in buckets.items() if v and k != "references"}


def parse_pdf_bytes(pdf_bytes: bytes) -> dict[str, Any]:
    """Extract readable text and sections from validated PDF bytes using PyMuPDF."""
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        page_count = doc.page_count
        pages = []
        for page in doc:
            pages.append(page.get_text("text"))
        raw_text = "\n\n".join(pages)
    finally:
        doc.close()

    # Clean hyphenated line breaks and excessive blank lines
    cleaned = re.sub(r"(\w)-\n(\w)", r"\1\2", raw_text)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    sections = split_plain_text_sections(cleaned)
    return {
        "full_text": cleaned,
        "sections": sections,
        "tables": [],
        "tables_count": 0,
        "word_count": _word_count(cleaned),
        "page_count": page_count,
    }


def _looks_like_paywall_or_challenge(html_text: str) -> bool:
    low = html_text[:60000].lower()
    return any(m in low for m in PAYWALL_MARKERS)


def extract_html_article(html_text: str, base_url: str) -> tuple[list[str], dict[str, Any] | None]:
    """Inspect an OA HTML page for (1) meta PDF/XML URLs and (2) clean article body text."""
    soup = BeautifulSoup(html_text, "lxml")

    discovered_pdfs: list[str] = []
    for meta in soup.find_all("meta"):
        name = (meta.get("name") or meta.get("property") or "").lower()
        if name in {"citation_pdf_url", "wkhealth_pdf_url", "bepress_citation_pdf_url"}:
            content = (meta.get("content") or "").strip()
            if content:
                discovered_pdfs.append(urljoin(base_url, content))
    # Also look for obvious direct PDF anchors
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        txt = (a.get_text(" ", strip=True) or "").lower()
        if (href.lower().endswith(".pdf") or "download pdf" in txt or "pdf full text" in txt) and len(discovered_pdfs) < 4:
            full_href = urljoin(base_url, href)
            if full_href.startswith(("http://", "https://")) and full_href not in discovered_pdfs:
                discovered_pdfs.append(full_href)

    if _looks_like_paywall_or_challenge(html_text):
        return discovered_pdfs, None

    # Remove noise tags
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "noscript", "form"]):
        tag.decompose()

    # Try known scholarly article body containers first
    selectors = [
        "div.c-article-body",
        "div.article__body",
        "div.article-section__content",
        "div.jig-ncbiinpagenav",
        "article",
        "main",
    ]
    container = None
    for sel in selectors:
        found = soup.select_one(sel)
        if found and _word_count(found.get_text(" ", strip=True)) >= 700:
            container = found
            break

    if container is None:
        return discovered_pdfs, None

    text = container.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    wc = _word_count(text)
    if wc < 700:
        return discovered_pdfs, None

    sections = split_plain_text_sections(text)
    return discovered_pdfs, {
        "full_text": text,
        "sections": sections,
        "tables": [],
        "tables_count": 0,
        "word_count": wc,
        "page_count": None,
    }


def _download_pdf(session, url: str) -> tuple[bytes | None, str]:
    rate_limit("publisher")
    try:
        headers = {"Accept": "application/pdf,*/*;q=0.8"}
        with session.get(url, headers=headers, timeout=DOWNLOAD_TIMEOUT, allow_redirects=True, stream=True) as resp:
            status = resp.status_code
            if status != 200:
                return None, f"HTTP_{status}"
            chunks = []
            total = 0
            for chunk in resp.iter_content(chunk_size=32768):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_PDF_BYTES:
                    return None, "PDF_TOO_LARGE"
                chunks.append(chunk)
            data = b"".join(chunks)
            if is_valid_pdf_bytes(data):
                return data, "OK_PDF"
            # Check if response was an HTML challenge/paywall
            ctype = (resp.headers.get("content-type") or "").lower()
            if "html" in ctype:
                return None, "HTML_NOT_PDF"
            return None, "INVALID_PDF"
    except Exception as exc:
        return None, f"ERR_{type(exc).__name__}"


def _download_xml(session, url: str) -> tuple[str | None, str]:
    rate_limit("europepmc")
    try:
        resp = session.get(url, headers={"Accept": "application/xml,text/xml,*/*"}, timeout=DOWNLOAD_TIMEOUT, allow_redirects=True)
        if resp.status_code != 200:
            return None, f"HTTP_{resp.status_code}"
        text = resp.text
        if is_valid_jats_xml(text):
            return text, "OK_XML"
        return None, "INVALID_OR_NON_FULLTEXT_XML"
    except Exception as exc:
        return None, f"ERR_{type(exc).__name__}"


def extract_single_article(art: dict[str, Any], force: bool = False) -> dict[str, Any]:
    safe_id = art["safe_id"]
    out_json = TEXT_DIR / f"{safe_id}.json"
    out_txt = TEXT_DIR / f"{safe_id}.txt"

    if out_json.exists() and not force:
        with out_json.open("r", encoding="utf-8") as fh:
            cached = json.load(fh)
        if cached.get("extraction_status") in {"FULLTEXT_XML", "FULLTEXT_PDF", "FULLTEXT_HTML"}:
            return cached

    session = build_session()
    attempts: list[dict[str, str]] = []
    candidates = list(art.get("fulltext_candidates") or [])
    # Always prioritize official NCBI E-utilities PMC full-text JATS XML when PMCID exists
    pmcid = art.get("pmcid")
    if pmcid:
        pmc_num = re.sub(r"\D+", "", str(pmcid))
        if pmc_num:
            from src.config import CONTACT_EMAIL, NCBI_API_KEY
            efetch_url = (
                f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
                f"?db=pmc&id={pmc_num}&retmode=xml&tool=policy_brief_pipeline&email={CONTACT_EMAIL}"
            )
            if NCBI_API_KEY:
                efetch_url += f"&api_key={NCBI_API_KEY}"
            candidates.insert(
                0,
                {
                    "url": efetch_url,
                    "source": "ncbi_pmc_efetch",
                    "kind": "xml",
                    "priority": 0,
                    "is_oa_hint": True,
                    "note": f"PMCID={pmcid}",
                },
            )
    visited_urls: set[str] = set()

    extracted: dict[str, Any] | None = None
    extraction_status = ""
    source_used = ""
    source_url = ""
    saved_binary_path = ""

    # Pass 1: Try XML and PDF candidates directly
    for cand in candidates:
        url = cand["url"]
        if url in visited_urls:
            continue
        if cand["kind"] not in {"xml", "pdf"}:
            continue
        visited_urls.add(url)

        if cand["kind"] == "xml":
            xml_text, note = _download_xml(session, url)
            attempts.append({"kind": "xml", "source": cand["source"], "url": url, "result": note})
            if xml_text:
                try:
                    parsed = parse_jats_xml(xml_text)
                    section_keys = set(parsed.get("sections_found", []))
                    substantive = {"introduction", "methods", "results", "discussion", "conclusion", "limitations"}
                    has_body = bool(section_keys & substantive) or (
                        "other" in section_keys and parsed["word_count"] >= 1500
                    )
                    if parsed["word_count"] >= MIN_FULLTEXT_WORDS and has_body:
                        xml_path = XML_DIR / f"{safe_id}.xml"
                        xml_path.write_text(xml_text, encoding="utf-8")
                        extracted = parsed
                        extraction_status = "FULLTEXT_XML"
                        source_used = cand["source"]
                        source_url = url
                        saved_binary_path = str(xml_path.relative_to(FULLTEXT_DIR.parent.parent))
                        break
                    elif not has_body:
                        attempts.append({"kind": "xml_parse", "source": cand["source"], "url": url, "result": f"ABSTRACT_ONLY_XML_{parsed['word_count']}w"})
                    else:
                        attempts.append({"kind": "xml_parse", "source": cand["source"], "url": url, "result": f"TOO_SHORT_{parsed['word_count']}w"})
                except Exception as exc:
                    attempts.append({"kind": "xml_parse", "source": cand["source"], "url": url, "result": f"PARSE_ERR_{type(exc).__name__}"})

        elif cand["kind"] == "pdf":
            pdf_bytes, note = _download_pdf(session, url)
            attempts.append({"kind": "pdf", "source": cand["source"], "url": url, "result": note})
            if pdf_bytes:
                try:
                    parsed = parse_pdf_bytes(pdf_bytes)
                    if parsed["word_count"] >= MIN_FULLTEXT_WORDS:
                        pdf_path = PDF_DIR / f"{safe_id}.pdf"
                        pdf_path.write_bytes(pdf_bytes)
                        extracted = parsed
                        extraction_status = "FULLTEXT_PDF"
                        source_used = cand["source"]
                        source_url = url
                        saved_binary_path = str(pdf_path.relative_to(FULLTEXT_DIR.parent.parent))
                        break
                    else:
                        attempts.append({"kind": "pdf_parse", "source": cand["source"], "url": url, "result": f"TOO_SHORT_{parsed['word_count']}w"})
                except Exception as exc:
                    attempts.append({"kind": "pdf_parse", "source": cand["source"], "url": url, "result": f"PARSE_ERR_{type(exc).__name__}"})

    # Pass 2: Try OA HTML landing pages (limit to 4) to discover meta citation_pdf_url or clean OA body
    if extracted is None:
        html_cands = [c for c in candidates if c["kind"] == "html"][:4]
        for cand in html_cands:
            url = cand["url"]
            if url in visited_urls:
                continue
            visited_urls.add(url)
            rate_limit("publisher")
            try:
                resp = session.get(url, timeout=DOWNLOAD_TIMEOUT, allow_redirects=True)
                if resp.status_code != 200:
                    attempts.append({"kind": "html", "source": cand["source"], "url": url, "result": f"HTTP_{resp.status_code}"})
                    continue
                ctype = (resp.headers.get("content-type") or "").lower()
                if "pdf" in ctype and is_valid_pdf_bytes(resp.content):
                    parsed = parse_pdf_bytes(resp.content)
                    if parsed["word_count"] >= MIN_FULLTEXT_WORDS:
                        pdf_path = PDF_DIR / f"{safe_id}.pdf"
                        pdf_path.write_bytes(resp.content)
                        extracted = parsed
                        extraction_status = "FULLTEXT_PDF"
                        source_used = cand["source"]
                        source_url = str(resp.url)
                        saved_binary_path = str(pdf_path.relative_to(FULLTEXT_DIR.parent.parent))
                        attempts.append({"kind": "html_redirect_pdf", "source": cand["source"], "url": str(resp.url), "result": "OK_PDF"})
                        break

                discovered_pdfs, html_parsed = extract_html_article(resp.text, str(resp.url))
                attempts.append({"kind": "html", "source": cand["source"], "url": url, "result": f"OK_HTML_PDFS={len(discovered_pdfs)}_BODY={'YES' if html_parsed else 'NO'}"})

                # Try PDF links discovered on the landing page (preferring verified OA hints)
                for pdf_url in discovered_pdfs:
                    if pdf_url in visited_urls:
                        continue
                    visited_urls.add(pdf_url)
                    pdf_bytes, note = _download_pdf(session, pdf_url)
                    attempts.append({"kind": "html_discovered_pdf", "source": cand["source"], "url": pdf_url, "result": note})
                    if pdf_bytes:
                        try:
                            parsed = parse_pdf_bytes(pdf_bytes)
                            if parsed["word_count"] >= MIN_FULLTEXT_WORDS:
                                pdf_path = PDF_DIR / f"{safe_id}.pdf"
                                pdf_path.write_bytes(pdf_bytes)
                                extracted = parsed
                                extraction_status = "FULLTEXT_PDF"
                                source_used = f"{cand['source']}_meta_pdf"
                                source_url = pdf_url
                                saved_binary_path = str(pdf_path.relative_to(FULLTEXT_DIR.parent.parent))
                                break
                        except Exception as exc:
                            attempts.append({"kind": "pdf_parse", "source": cand["source"], "url": pdf_url, "result": f"PARSE_ERR_{type(exc).__name__}"})
                if extracted is not None:
                    break

                if html_parsed and cand.get("is_oa_hint") and html_parsed["word_count"] >= 700:
                    html_path = HTML_DIR / f"{safe_id}.html"
                    html_path.write_text(resp.text, encoding="utf-8")
                    extracted = html_parsed
                    extraction_status = "FULLTEXT_HTML"
                    source_used = cand["source"]
                    source_url = str(resp.url)
                    saved_binary_path = str(html_path.relative_to(FULLTEXT_DIR.parent.parent))
                    break
            except Exception as exc:
                attempts.append({"kind": "html", "source": cand["source"], "url": url, "result": f"ERR_{type(exc).__name__}"})

    # Fallback: preserve verified abstract text when full text is closed/unavailable
    if extracted is None:
        abstract_text = (art.get("abstract") or "").strip()
        if abstract_text:
            extracted = {
                "full_text": abstract_text,
                "sections": {"abstract": abstract_text},
                "tables": [],
                "tables_count": 0,
                "word_count": _word_count(abstract_text),
                "page_count": None,
            }
            extraction_status = "ABSTRACT_ONLY"
            source_used = art.get("abstract_source") or "metadata"
            source_url = art.get("doi_url") or ""
        else:
            extracted = {
                "full_text": "",
                "sections": {},
                "tables": [],
                "tables_count": 0,
                "word_count": 0,
                "page_count": None,
            }
            extraction_status = "METADATA_ONLY" if art.get("sources_count", 0) > 0 else "NOT_FOUND"
            source_used = ""
            source_url = art.get("doi_url") or ""

    # Write plain text file if we have content
    if extracted["full_text"]:
        out_txt.write_text(extracted["full_text"], encoding="utf-8")

    result = {
        "article_id": art["article_id"],
        "doi": art["doi"],
        "safe_id": safe_id,
        "title": art.get("title") or "",
        "year": art.get("year"),
        "journal": art.get("journal") or "",
        "is_oa": art.get("is_oa", False),
        "oa_status": art.get("oa_status", ""),
        "extraction_status": extraction_status,
        "is_fulltext": extraction_status.startswith("FULLTEXT_"),
        "source_used": source_used,
        "source_url": source_url,
        "binary_file": saved_binary_path,
        "text_file": str(out_txt.relative_to(FULLTEXT_DIR.parent.parent)) if extracted["full_text"] else "",
        "word_count": extracted["word_count"],
        "page_count": extracted["page_count"],
        "tables_count": extracted["tables_count"],
        "sections_found": sorted(k for k, v in extracted["sections"].items() if v),
        "sections": extracted["sections"],
        "tables": extracted["tables"],
        "attempts": attempts,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
    }
    with out_json.open("w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


def export_step2_manifest(results: list[dict[str, Any]], out_path: Path) -> None:
    wb = openpyxl.Workbook()

    ws_sum = wb.active
    ws_sum.title = "Extraction Summary"
    ws_sum.append(["Extraction Status", "Count", "Share (%)"])
    fill = PatternFill("solid", fgColor="1E3A5F")
    for c in ws_sum[1]:
        c.fill = fill
        c.font = Font(color="FFFFFF", bold=True)
        c.alignment = Alignment(horizontal="center")

    total = len(results) or 1
    from collections import Counter
    counts = Counter(r["extraction_status"] for r in results)
    for k, v in counts.most_common():
        ws_sum.append([k, v, round(v * 100.0 / total, 1)])
    ws_sum.append(["TOTAL FULL-TEXT EXTRACTED", sum(r["is_fulltext"] for r in results), round(sum(r["is_fulltext"] for r in results) * 100.0 / total, 1)])
    ws_sum.append(["TOTAL WITH TEXT (Full Text + Abstract)", sum(r["word_count"] > 0 for r in results), round(sum(r["word_count"] > 0 for r in results) * 100.0 / total, 1)])
    ws_sum.append(["TOTAL WORDS EXTRACTED", sum(r["word_count"] for r in results), ""])
    ws_sum.column_dimensions["A"].width = 40
    ws_sum.column_dimensions["B"].width = 14
    ws_sum.column_dimensions["C"].width = 14

    ws = wb.create_sheet("Full-Text Manifest")
    headers = [
        "Article ID", "DOI", "Year", "Journal", "OA Status", "Extraction Status", "Full Text?",
        "Source Used", "Word Count", "Pages", "Tables", "Sections Found", "Binary File", "Text File",
        "Source URL", "Attempts Summary",
    ]
    ws.append(headers)
    for c in ws[1]:
        c.fill = fill
        c.font = Font(color="FFFFFF", bold=True)
        c.alignment = Alignment(horizontal="center", wrap_text=True)

    for r in results:
        att_sum = "; ".join(f"{a['kind']}:{a['source']}={a['result']}" for a in r["attempts"][:6])
        ws.append([
            r["article_id"], r["doi"], r["year"], r["journal"], r["oa_status"],
            r["extraction_status"], "Yes" if r["is_fulltext"] else "No",
            r["source_used"], r["word_count"], r["page_count"], r["tables_count"],
            ", ".join(r["sections_found"]), r["binary_file"], r["text_file"],
            r["source_url"], att_sum,
        ])
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        lengths = [len(str(ws.cell(row, col_idx).value or "")) for row in range(1, min(ws.max_row + 1, 100))]
        ws.column_dimensions[col_letter].width = min(max(max(lengths, default=10) + 2, 10), 50)

    wb.save(out_path)


def run_step2(force: bool = False, max_workers: int = 4) -> list[dict[str, Any]]:
    ensure_directories()
    meta_path = METADATA_DIR / "articles_metadata.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Missing Step 1 output: {meta_path}. Run step1 first.")
    with meta_path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    articles = payload["articles"]

    results_by_id: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(extract_single_article, a, force): a["article_id"] for a in articles}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Step 2: Extracting full texts"):
            res = fut.result()
            results_by_id[res["article_id"]] = res

    results = [results_by_id[a["article_id"]] for a in articles]

    # Save compact manifest JSON (without duplicating giant full texts)
    manifest = [
        {k: v for k, v in r.items() if k not in {"sections", "tables"}}
        for r in results
    ]
    manifest_json = FULLTEXT_DIR / "fulltext_manifest.json"
    with manifest_json.open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    excel_path = FULLTEXT_DIR / "step2_fulltext_manifest.xlsx"
    export_step2_manifest(results, excel_path)

    ft_count = sum(r["is_fulltext"] for r in results)
    abs_count = sum(r["extraction_status"] == "ABSTRACT_ONLY" for r in results)
    print(f"[Step 2] Done! Full text extracted: {ft_count}/{len(results)} | "
          f"Abstract-only: {abs_count}/{len(results)} | "
          f"Total words: {sum(r['word_count'] for r in results):,}")
    print(f"[Step 2] Saved: {manifest_json} and {excel_path}")
    return manifest


if __name__ == "__main__":
    run_step2()
