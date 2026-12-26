"""Step 4: Build standalone interactive HTML/CSS/JS Policy Brief Dashboard (Apache ECharts + D3.js)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from src.config import ANALYSIS_DIR, DASHBOARD_DIR, ensure_directories


def run_step4() -> Path:
    ensure_directories()
    data_path = ANALYSIS_DIR / "policy_brief_data.json"
    if not data_path.exists():
        raise FileNotFoundError(f"Missing Step 3 output: {data_path}. Run step3 first.")

    with data_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    # Embed JSON inside dashboard/data.js so index.html works seamlessly via file:// (no CORS error)
    data_js_path = DASHBOARD_DIR / "data.js"
    serialized = json.dumps(data, ensure_ascii=False)
    data_js_path.write_text(f"window.POLICY_BRIEF_DATA = {serialized};\n", encoding="utf-8")

    # Publish dashboard downloads as sibling files so GitHub Pages artifact root
    # (dashboard/) works without reaching outside the artifact.
    download_dir = DASHBOARD_DIR / "downloads"
    download_dir.mkdir(parents=True, exist_ok=True)
    downloads = [
        "finding_review.csv",
        "articles_without_fulltext.xlsx",
        "policy_brief_materials.xlsx",
        "policy_brief_summary.md",
        "policy_brief_data.json",
        "source_crosscheck_report.md",
        "retrieval_upgrade_report.md",
        "retrieval_round3_report.md",
        "retrieval_round3_status.csv",
        "accuracy_audit_2026-12-22.md",
        "openalex_crosscheck.json",
        "crossref_crosscheck_missing.json",
    ]
    for name in downloads:
        source = ANALYSIS_DIR / name
        if source.exists():
            shutil.copy2(source, download_dir / name)
        else:
            print(f"[Step 4] Warning: linked download missing: {source}")

    # Sanity-check required static dashboard files
    index_path = DASHBOARD_DIR / "index.html"
    required = [
        index_path,
        DASHBOARD_DIR / "tokens.css",
        DASHBOARD_DIR / "styles.css",
        DASHBOARD_DIR / "redesign.css",
        DASHBOARD_DIR / "i18n.js",
        DASHBOARD_DIR / "i18n-additions.js",
        DASHBOARD_DIR / "icons.js",
        DASHBOARD_DIR / "birjand-geo.js",
        DASHBOARD_DIR / "flags" / "ir.svg",
        DASHBOARD_DIR / "flags" / "gb.svg",
        DASHBOARD_DIR / "flags" / "SOURCES.md",
        DASHBOARD_DIR / "recommendations.js",
        DASHBOARD_DIR / "app.js",
        DASHBOARD_DIR / "images" / "7.jpg",
        DASHBOARD_DIR / "images" / "1.jpg",
        DASHBOARD_DIR / "vendor" / "echarts.min.js",
        DASHBOARD_DIR / "vendor" / "d3.min.js",
        DASHBOARD_DIR / "vendor" / "fonts" / "IRANSansWeb.woff2",
        DASHBOARD_DIR / "icons" / "dumbbell.svg",
    ]
    missing = [p.name for p in required if not p.exists()]
    if missing:
        print(f"[Step 4] Warning: missing dashboard template file(s): {', '.join(missing)}")
    else:
        print(f"[Step 4] Dashboard ready! Open: {index_path}")
    print(f"[Step 4] Embedded data size: {data_js_path.stat().st_size / 1024:.1f} KB "
          f"({data['summary']['total_articles']} articles, {data['summary']['total_quant_findings']} quant findings)")
    return index_path


if __name__ == "__main__":
    run_step4()
