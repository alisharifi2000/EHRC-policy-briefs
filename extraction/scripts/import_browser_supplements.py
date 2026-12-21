"""Import browser-retrieved local-journal PDFs and publisher-page abstracts.

Inputs already fetched with Playwright/browser and direct HTTPS downloads:
- data/fulltext/pdfs/*.pdf for ART-040, ART-063, ART-068
- data/raw_abstracts/ART-007.json, ART-020.json, ART-029.json, ART-030.json

Usage (from extraction/):
    python scripts/import_browser_supplements.py
"""
from __future__ import annotations

import json
import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import FULLTEXT_DIR, METADATA_DIR, PDF_DIR, TEXT_DIR  # noqa: E402
from src.step2_extract import export_step2_manifest, parse_pdf_bytes  # noqa: E402

MANIFEST = FULLTEXT_DIR / "fulltext_manifest.json"
METADATA = METADATA_DIR / "articles_metadata.json"
RAW_ABSTRACTS = ROOT / "data" / "raw_abstracts"


def word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    meta_by_id = {a["article_id"]: a for a in metadata["articles"]}
    by_id = {r["article_id"]: r for r in manifest}

    # 1) Local journal PDFs (browser-discovered citation_pdf_url, downloaded over HTTPS)
    pdf_urls = {
        "ART-040": "https://journal.bums.ac.ir/files/site1/user_files_948149/tahergorabi-A-10-1578-1-ff745f6.pdf",
        "ART-063": "https://journal.bums.ac.ir/files/site1/user_files_948149/naseri-A-10-1284-3-b4fde88.pdf",
        "ART-068": "https://journal.bums.ac.ir/files/site1/user_files_948149/nahidazdaki-A-10-1814-3-7c2d7ac.pdf",
    }
    for aid, url in pdf_urls.items():
        record = by_id[aid]
        safe_id = record["safe_id"]
        pdf_path = PDF_DIR / f"{safe_id}.pdf"
        if not pdf_path.exists():
            print(f"SKIP PDF {aid}: missing {pdf_path}")
            continue
        parsed = parse_pdf_bytes(pdf_path.read_bytes())
        if parsed["word_count"] < 700:
            print(f"SKIP PDF {aid}: too short {parsed['word_count']}w")
            continue
        (TEXT_DIR / f"{safe_id}.txt").write_text(parsed["full_text"], encoding="utf-8")
        result = dict(record)
        result.update(
            {
                "extraction_status": "FULLTEXT_PDF",
                "is_fulltext": True,
                "source_used": "journal_bums_https",
                "source_url": url,
                "binary_file": f"data\\fulltext\\pdfs\\{safe_id}.pdf",
                "text_file": f"data\\fulltext\\text\\{safe_id}.txt",
                "word_count": parsed["word_count"],
                "page_count": parsed["page_count"],
                "tables_count": parsed["tables_count"],
                "sections_found": sorted(k for k, v in parsed["sections"].items() if v),
                "sections": parsed["sections"],
                "tables": parsed["tables"],
                "artifact_sha256": hashlib.sha256(pdf_path.read_bytes()).hexdigest(),
                "extracted_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        result.setdefault("attempts", []).append(
            {"kind": "browser_pdf", "source": "journal_bums_https", "url": url, "result": f"OK_PDF_{parsed['word_count']}w"}
        )
        (TEXT_DIR / f"{safe_id}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        record.clear()
        record.update(result)
        print(f"OK PDF {aid}: {parsed['word_count']}w pages={parsed['page_count']}")

    # 2) Publisher-page abstracts for formerly METADATA_ONLY records
    for path in sorted(RAW_ABSTRACTS.glob("ART-*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        aid = raw["article_id"]
        abstract = (raw.get("abstract") or "").strip()
        if not abstract:
            print(f"SKIP abstract {aid}: empty")
            continue
        record = by_id[aid]
        safe_id = record["safe_id"]
        meta = meta_by_id[aid]
        meta["abstract"] = abstract
        meta["abstract_source"] = raw.get("source", "springer_page")
        meta["abstract_chars"] = len(abstract)
        if "Springer" not in meta.setdefault("sources_found", []):
            meta["sources_found"].append("Springer")
        (TEXT_DIR / f"{safe_id}.txt").write_text(abstract, encoding="utf-8")
        result = dict(record)
        result.update(
            {
                "extraction_status": "ABSTRACT_ONLY",
                "is_fulltext": False,
                "source_used": raw.get("source", "springer_page"),
                "source_url": raw.get("url", ""),
                "binary_file": "",
                "text_file": f"data\\fulltext\\text\\{safe_id}.txt",
                "word_count": word_count(abstract),
                "page_count": None,
                "tables_count": 0,
                "sections_found": ["abstract"],
                "sections": {"abstract": abstract},
                "tables": [],
                "abstract_sha256": hashlib.sha256(abstract.encode("utf-8")).hexdigest(),
                "extracted_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        result.setdefault("attempts", []).append(
            {
                "kind": "browser_abstract",
                "source": raw.get("source", "springer_page"),
                "url": raw.get("url", ""),
                "result": f"OK_ABSTRACT_{len(abstract)}chars",
            }
        )
        (TEXT_DIR / f"{safe_id}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        record.clear()
        record.update(result)
        print(f"OK abstract {aid}: {len(abstract)} chars, {result['word_count']} words")

    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    METADATA.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    export_step2_manifest(manifest, FULLTEXT_DIR / "step2_fulltext_manifest.xlsx")
    print("Saved manifest, metadata and step2_fulltext_manifest.xlsx")


if __name__ == "__main__":
    main()
