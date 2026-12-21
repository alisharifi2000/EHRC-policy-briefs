"""Import PMC HTML full texts saved by the Playwright browser session.

Usage (from extraction/):
    python scripts/import_browser_fulltext.py
"""
from __future__ import annotations

import json
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import FULLTEXT_DIR, HTML_DIR, TEXT_DIR  # noqa: E402
from src.step2_extract import extract_html_article, export_step2_manifest  # noqa: E402

MANIFEST = FULLTEXT_DIR / "fulltext_manifest.json"


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    changed = 0
    for record in manifest:
        if record.get("is_fulltext"):
            continue
        safe_id = record["safe_id"]
        html_path = HTML_DIR / f"{safe_id}.html"
        if not html_path.exists():
            continue
        html_text = html_path.read_text(encoding="utf-8")
        _pdfs, parsed = extract_html_article(html_text, "https://pmc.ncbi.nlm.nih.gov/")
        if not parsed or parsed.get("word_count", 0) < 700:
            print(f"SKIP {record['article_id']}: HTML did not parse to full text")
            continue
        out_json = TEXT_DIR / f"{safe_id}.json"
        out_txt = TEXT_DIR / f"{safe_id}.txt"
        out_txt.write_text(parsed["full_text"], encoding="utf-8")
        result = dict(record)
        result.update(
            {
                "extraction_status": "FULLTEXT_HTML",
                "is_fulltext": True,
                "source_used": "pmc_browser",
                "source_url": f"https://pmc.ncbi.nlm.nih.gov/articles/{record.get('pmcid', '')}/",
                "binary_file": f"data\\fulltext\\html\\{safe_id}.html",
                "text_file": f"data\\fulltext\\text\\{safe_id}.txt",
                "word_count": parsed["word_count"],
                "page_count": parsed.get("page_count"),
                "tables_count": parsed.get("tables_count", 0),
                "sections_found": sorted(k for k, v in parsed["sections"].items() if v),
                "sections": parsed["sections"],
                "tables": parsed.get("tables", []),
                "artifact_sha256": hashlib.sha256(html_path.read_bytes()).hexdigest(),
                "extracted_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        result.setdefault("attempts", []).append(
            {
                "kind": "browser_html",
                "source": "pmc_browser",
                "url": result["source_url"],
                "result": f"OK_HTML_{parsed['word_count']}w",
            }
        )
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        record.clear()
        record.update(result)
        changed += 1
        print(f"OK {record['article_id']} {parsed['word_count']}w {record['sections_found']}")
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    export_step2_manifest(manifest, FULLTEXT_DIR / "step2_fulltext_manifest.xlsx")
    print(f"Imported {changed} browser-retrieved full texts")


if __name__ == "__main__":
    main()
