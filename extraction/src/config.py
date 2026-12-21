"""Shared configuration, path layout, DOI utilities, and HTTP session helpers."""

from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Extraction-part paths. PROJECT_ROOT is the extraction folder; the static
# dashboard is a sibling at the repository root.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PROJECT_ROOT.parent
INPUT_DIR = PROJECT_ROOT / "list_of_articles"

DATA_DIR = PROJECT_ROOT / "data"
METADATA_DIR = DATA_DIR / "metadata"
RAW_CACHE_DIR = METADATA_DIR / "articles_raw_sources"

FULLTEXT_DIR = DATA_DIR / "fulltext"
PDF_DIR = FULLTEXT_DIR / "pdfs"
XML_DIR = FULLTEXT_DIR / "xml"
HTML_DIR = FULLTEXT_DIR / "html"
TEXT_DIR = FULLTEXT_DIR / "text"

ANALYSIS_DIR = DATA_DIR / "analysis"
DASHBOARD_DIR = REPO_ROOT / "dashboard"

# Load optional environment files without overriding explicit env vars
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(Path.home() / ".env", override=False)

OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY", "").strip()
NCBI_API_KEY = os.getenv("NCBI_API_KEY", "").strip()
USER_EMAIL = os.getenv("USER_EMAIL", "").strip()
UNPAYWALL_EMAIL = os.getenv("UNPAYWALL_EMAIL", "").strip() or USER_EMAIL or "policybrief.pipeline@example.org"
SEMANTIC_SCHOLAR_API_KEY = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "").strip()

CONTACT_EMAIL = USER_EMAIL or UNPAYWALL_EMAIL
USER_AGENT = f"PolicyBriefLiteraturePipeline/1.0 (mailto:{CONTACT_EMAIL})"

# Polite rate limits (seconds between requests per host)
RATE_LIMITS = {
    "openalex": 0.12 if OPENALEX_API_KEY else 0.25,
    "pubmed": 0.15 if NCBI_API_KEY else 0.45,
    "europepmc": 0.35,
    "crossref": 0.15,
    "unpaywall": 0.20,
    "semanticscholar": 0.50 if SEMANTIC_SCHOLAR_API_KEY else 1.20,
    "publisher": 0.50,
}

# Standard DOI regex: 10.<4+ digits>/<non-whitespace suffix>
DOI_PATTERN = re.compile(r"(10\.\d{4,9}/[^\s\"'<>\]\)]+)", re.IGNORECASE)
DOI_CANDIDATE_PATTERN = re.compile(r"(doi[\s:/]*10\.\d*|10\.\d*)", re.IGNORECASE)

_LAST_CALL: dict[str, float] = {}


def ensure_directories() -> None:
    """Create all output directories if they do not exist."""
    for d in (
        METADATA_DIR,
        RAW_CACHE_DIR,
        FULLTEXT_DIR,
        PDF_DIR,
        XML_DIR,
        HTML_DIR,
        TEXT_DIR,
        ANALYSIS_DIR,
        DASHBOARD_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def rate_limit(source: str) -> None:
    """Enforce polite minimum delay between calls to the same source."""
    delay = RATE_LIMITS.get(source, 0.25)
    now = time.monotonic()
    last = _LAST_CALL.get(source, 0.0)
    wait = delay - (now - last)
    if wait > 0:
        time.sleep(wait)
    _LAST_CALL[source] = time.monotonic()


def build_session() -> requests.Session:
    """Build a requests session with sensible retries and timeouts."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.8,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD"),
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=12, pool_maxsize=12)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/xml, application/xml, text/html, application/pdf, */*",
        }
    )
    return session


def normalize_doi(raw: Any) -> tuple[str | None, str]:
    """Normalize a raw cell value to a clean lowercase DOI.

    Returns:
        (normalized_doi_or_None, status) where status is one of:
        'valid', 'invalid', 'empty'
    """
    if raw is None:
        return None, "empty"
    text = str(raw).strip()
    if not text:
        return None, "empty"

    # Decode URL-encoded characters and collapse stray whitespace
    text = unquote(text)
    text = text.replace("\u200b", "").replace("\ufeff", "").replace("\xa0", " ").strip()

    match = DOI_PATTERN.search(text)
    if not match:
        if DOI_CANDIDATE_PATTERN.search(text):
            return None, "invalid"
        return None, "empty"

    doi = match.group(1).strip()
    # Strip common trailing punctuation artifacts
    doi = doi.rstrip(".,;:")
    doi_lower = doi.lower()

    # Basic sanity check: suffix must have content and prefix must be 10.XXXX+
    if "/" not in doi_lower:
        return None, "invalid"
    prefix, suffix = doi_lower.split("/", 1)
    if not suffix or len(suffix) < 2 or not re.fullmatch(r"10\.\d{4,9}", prefix):
        return None, "invalid"

    return doi_lower, "valid"


def safe_article_id(doi: str) -> str:
    """Create a deterministic, Windows-safe filename stem from a DOI."""
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", doi).strip("_")
    if len(slug) > 90:
        digest = hashlib.sha1(doi.encode("utf-8")).hexdigest()[:8]
        slug = f"{slug[:80]}_{digest}"
    return slug


def is_valid_pdf_bytes(data: bytes) -> bool:
    """Validate that downloaded bytes are a real non-trivial PDF file."""
    if not data or len(data) < 2048:
        return False
    # Some servers prepend whitespace or BOM before %PDF-
    header = data[:1024]
    return b"%PDF-" in header


def is_valid_jats_xml(text: str) -> bool:
    """Validate that XML text looks like a real full-text JATS/PMC article."""
    if not text or len(text) < 1500:
        return False
    low = text[:4000].lower()
    return ("<article" in low or "<pmc-articleset" in low) and (
        "<body" in text.lower() or "<sec" in text.lower()
    )


def format_apa_citation(meta: dict[str, Any]) -> str:
    """Build a clean, accurate academic reference string from normalized metadata."""
    authors = meta.get("authors") or []
    if len(authors) == 0:
        author_str = "Unknown Author"
    elif len(authors) <= 6:
        author_str = ", ".join(authors)
    else:
        author_str = f"{', '.join(authors[:6])}, et al."

    year = meta.get("year") or "n.d."
    title = (meta.get("title") or "Untitled").strip().rstrip(".")
    journal = (meta.get("journal") or "").strip()
    volume = str(meta.get("volume") or "").strip()
    issue = str(meta.get("issue") or "").strip()
    pages = str(meta.get("pages") or "").strip()
    doi = meta.get("doi") or ""

    parts = [f"{author_str} ({year}). {title}."]
    if journal:
        j_part = journal
        if volume:
            j_part += f", {volume}"
            if issue:
                j_part += f"({issue})"
        if pages:
            j_part += f", {pages}"
        parts.append(f"{j_part}.")
    if doi:
        parts.append(f"https://doi.org/{doi}")
    return " ".join(parts)


def reconstruct_openalex_abstract(inverted_index: dict[str, list[int]] | None) -> str:
    """Reconstruct readable abstract text from OpenAlex abstract_inverted_index."""
    if not inverted_index or not isinstance(inverted_index, dict):
        return ""
    pos_map: dict[int, str] = {}
    for word, positions in inverted_index.items():
        if not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int):
                pos_map[pos] = word
    if not pos_map:
        return ""
    return " ".join(pos_map[k] for k in sorted(pos_map)).strip()


def clean_xml_tags(text: str) -> str:
    """Remove inline JATS/HTML tags while preserving spacing."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text
