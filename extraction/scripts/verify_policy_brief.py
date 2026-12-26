"""Contract verification for the policy-brief data, exports and static dashboard.

Run from the repository root:
    python extraction/scripts/verify_policy_brief.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
EXTRACTION = ROOT / "extraction"
DATA_PATH = EXTRACTION / "data" / "analysis" / "policy_brief_data.json"
MISSING_XLSX = EXTRACTION / "data" / "analysis" / "articles_without_fulltext.xlsx"
MAIN_XLSX = EXTRACTION / "data" / "analysis" / "policy_brief_materials.xlsx"
DASH = ROOT / "dashboard"
ORG_FA = "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران"
ORG_EN = "Elderly Health Research Center, Tehran University of Medical Sciences"

failures: list[str] = []
checks = 0


def check(cond: bool, msg: str) -> None:
    global checks
    checks += 1
    if not cond:
        failures.append(msg)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def main() -> int:
    data = json.loads(read(DATA_PATH))
    s = data["summary"]
    rc = s["record_counts"]
    sc = s["study_counts"]
    fc = s["finding_counts"]

    # ---- populations & summary contract ---------------------------------
    check(data.get("schema_version") == "2.0", "schema_version must be 2.0")
    check(s["total_articles"] == 68 and rc["total"] == 68, "DOI records must total 68")
    check(s["unique_studies_count"] == 64 and sc["total"] == 64, "unique studies must total 64")
    check(s["preprint_dup_count"] == 4, "duplicate preprint pairs must be 4")
    check(rc == {"total": 68, "fulltext": 47, "abstract_only": 19, "metadata_only": 2, "oa": 55, "pmid": 47, "pmc": 40, "words_extracted": 356291}, f"record_counts mismatch: {rc}")
    check(sc["fulltext"] == 43 and sc["abstract_only"] == 19 and sc["metadata_only"] == 2, "study access counts mismatch")
    check(sc["oa"] == 51 and sc["pmid"] == 47 and sc["pmc"] == 40, "study OA/PMID/PMC counts mismatch")
    check(sc["words_extracted"] == 324722 and sc["citations"] == 324 and sc["policy_takeaways"] == 87, "study words/citations/takeaways mismatch")
    check(rc["fulltext"] + rc["abstract_only"] + rc["metadata_only"] == rc["total"], "record statuses must sum to 68")
    check(sc["fulltext"] + sc["abstract_only"] + sc["metadata_only"] == sc["total"], "study statuses must sum to 64")
    check(fc == {"all_record_findings": 322, "duplicate_preprint_findings": 23, "reviewed": 299,
                 "corrected": 168, "unchanged": 51, "excluded": 80, "unique_study_findings": 219,
                 "local_cohort": 209, "literature_context": 10, "fulltext_evidence": 194,
                 "abstract_evidence": 25}, f"finding_counts mismatch: {fc}")
    check(fc["all_record_findings"] - fc["duplicate_preprint_findings"] == fc["reviewed"], "candidate reconciliation")
    check(fc["reviewed"] - fc["excluded"] == fc["unique_study_findings"], "retained reconciliation")
    with (DASH / "downloads/finding_review.csv").open(encoding="utf-8-sig") as audit:
        log = list(csv.DictReader(audit))
    findings = {f["finding_id"]: f for f in data["quantitative_findings"]}
    check(len(log) == len({r["Finding ID"] for r in log}) == 299, "audit must cover all candidates once")
    check(len(findings) == len(data["quantitative_findings"]) == 219, "retained IDs")
    check(s["cached_preprint_ids"] == ["ART-014","ART-022","ART-032","ART-033","ART-038","ART-046","ART-048"], "preprint provenance")
    for r in log:
        fid = r["Finding ID"]
        f = findings.get(fid)
        if r["Decision"] == "exclude":
            check(f is None and bool(r["Source locator and decision"]), f"excluded row leaked: {fid}")
        else:
            check(f is not None and f["article_id"] == r["Article"] and f["doi_url"] == r["Source"]
                  and f["review_status"] == r["Decision"] and f["review_note"] == r["Source locator and decision"]
                  and f["value"] == r["Retained Value"] and f["source_level"] == r["Retained Source level"]
                  and f["doi"] in f["apa_citation"] and not f["is_duplicate_study"], f"review mismatch: {fid}")
    check(findings["F-0161"]["numeric_value"] == 1.13 and "PMC13391442" in findings["F-0161"]["review_note"], "journal version of pain study")
    check(all((DASH / "downloads" / name).read_bytes() == (DATA_PATH.parent / name).read_bytes()
              for name in ["finding_review.csv","policy_brief_data.json","policy_brief_materials.xlsx"]), "published copies match analysis")
    check(fc["local_cohort"] + fc["literature_context"] == fc["unique_study_findings"], "finding origins must reconcile")
    check(abs(s["study_fulltext_pct"] - round(43 / 64 * 100, 1)) < 1e-9, "study full-text pct must be 67.2")
    check(abs(s["fulltext_pct"] - round(47 / 68 * 100, 1)) < 1e-9, "record full-text pct must be 69.1")
    check(len(s["unique_article_ids"]) == 64 and len(s["all_article_ids"]) == 68, "article id lists mismatch")
    check(len(s["study_article_ids"]["fulltext"]) == 43 and len(s["study_article_ids"]["abstract_only"]) == 19 and len(s["study_article_ids"]["metadata_only"]) == 2, "study_article_ids mismatch")
    check(len(s["study_article_ids"]["oa"]) == 51 and len(s["study_article_ids"]["pmid"]) == 47 and len(s["study_article_ids"]["pmc"]) == 40, "study_article_ids OA/PMID/PMC mismatch")
    check(len(s["study_article_ids"]["cited"]) == 48, "cited unique studies must be 48")

    # ---- articles & duplicate mapping -----------------------------------
    arts = data["articles"]
    check(len(arts) == 68, "articles list must have 68 records")
    dup = [a for a in arts if a.get("is_duplicate_study")]
    check(len(dup) == 4, "exactly 4 duplicate preprint records")
    check(all(a["is_fulltext"] for a in dup), "all duplicate preprints have full text in this snapshot")
    check(len([a for a in arts if not a["is_fulltext"]]) == 21, "21 records without retrieved full text")
    check(len([a for a in arts if a["extraction_status"] == "METADATA_ONLY"]) == 2, "2 metadata-only records")
    check(len({a["doi"].lower() for a in arts}) == 68, "DOIs must be unique in articles")
    check(len({a["article_id"] for a in arts}) == 68, "article IDs must be unique")

    # ---- round-3 retrieval snapshot -------------------------------------
    r3 = data.get("retrieval_round3") or {}
    r3_records = r3.get("records") or {}
    missing_ids = {a["article_id"] for a in arts if not a["is_fulltext"]}
    check(r3.get("checked_on") == "2026-12-22", "round-3 retrieval snapshot must be embedded in policy_brief_data.json")
    check(len(r3_records) == 21 and set(r3_records) == missing_ids, "round-3 retrieval snapshot must cover the 21 missing-fulltext records")
    check(sum(1 for r in r3_records.values() if r.get("route") == "pmc_green_embargo") == 4, "round-3 snapshot must record 4 PMC-embargo routes")
    check(sum(1 for r in r3_records.values() if r.get("route") == "publisher_oa_blocked") == 4, "round-3 snapshot must record 4 publisher-OA-blocked routes")
    check(sum(1 for r in r3_records.values() if r.get("route") == "closed_no_oa") == 13, "round-3 snapshot must record 13 closed records")

    # ---- KPI scorecard & tier rules -------------------------------------
    kpis = data["kpi_scorecard"]
    check(len(kpis) == 14, "14 KPI pillars expected")
    tiers = [k["evidence_tier"] for k in kpis]
    check(tiers.count("Strong") == 9 and tiers.count("Moderate") == 3 and tiers.count("Emerging") == 1 and tiers.count("Evidence Gap") == 1, f"tier distribution mismatch: {tiers}")
    for k in kpis:
        n, ft, long = k["unique_studies_dedicated"], k["fulltext_count"], k["has_longitudinal_or_review"]
        if n == 0:
            expect = "Evidence Gap"
        elif n >= 6 and ft >= 3:
            expect = "Strong"
        elif n >= 4 or (n >= 2 and long and ft >= 1):
            expect = "Moderate"
        elif n >= 2:
            expect = "Emerging"
        else:
            expect = "Limited"
        check(k["evidence_tier"] == expect, f"tier rule mismatch for {k['id']}: {k['evidence_tier']} != {expect}")
        check(k["fulltext_count"] <= k["unique_studies_dedicated"], f"fulltext > dedicated for {k['id']}")
        if k.get("headline_prevalence"):
            hp = k["headline_prevalence"]
            check(0 <= hp["value_pct"] <= 100 and hp["article_id"] in {a["article_id"] for a in arts}, f"invalid headline prevalence for {k['id']}")

    # ---- prevalence, forest, metric stats -------------------------------
    pb = data["prevalence_benchmarks"]
    samples = {a["article_id"]: a["sample_size"] for a in arts}
    reviewed = {'ART-003': 1278, 'ART-025': 1017, 'ART-037': None, 'ART-040': 230, 'ART-041': 1348, 'ART-042': None, 'ART-044': None, 'ART-047': 1325, 'ART-050': 1344, 'ART-054': 1396, 'ART-057': 1219, 'ART-061': 104, 'ART-063': 186, 'ART-066': 1344}
    for aid, n in reviewed.items():
        check(samples[aid] == n, f"reviewed sample mismatch for {aid}")
    by_id = {b["id"]: b for b in pb}
    for key, n, total, digits in [("cognitive_impairment_mmse",789,1353,1), ("cognitive_impairment_6cit",869,1353,1), ("t2dm_wave1",366,1348,2), ("tetanus_nonimmune",132,186,0)]:
        b = by_id[key]
        check((b["numerator"], b["denominator"], b["value_pct"]) == (n, total, round(n*100/total,digits)), f"source counts for {key}")
    check(by_id["vit_d_def"]["value_pct"] == round(111 / 1319 * 100, 2), "vitamin D deficiency, ART-065")
    tet = by_id["tetanus_nonimmune"]
    check(tet["article_id"] == "ART-063" and tet["value_pct"] == round(132 / 186 * 100) and "132 (71%)" in tet["evidence_quote"], "tetanus count and percentage")
    oral = by_id["periodontitis_oral"]
    check(oral["article_id"] == "ART-026" and "without diabetes" in oral["label"] and "without DM" in oral["evidence_quote"], "periodontitis subgroup")
    check(len(pb) == 19, "19 prevalence benchmarks expected")
    check(len({b["id"] for b in pb}) == 19, "prevalence benchmark ids must be unique")
    check(all(b["evidence_quote"] and 0 <= b["value_pct"] <= 100 for b in pb), "prevalence benchmark values/quotes invalid")
    fp = data["forest_plot_data"]
    check(len(fp) == 104 and all(findings[f["finding_id"]] == f for f in fp), "104 reviewed forest estimates expected")
    check(all(not f["is_duplicate_study"] and f["origin"] == "LOCAL_COHORT" for f in fp), "forest data must be unique local cohort only")
    check(all(f["ci_low"] <= f["numeric_value"] <= f["ci_high"] for f in fp), "forest point must lie inside CI")
    check(sum(m["findings_count"] for m in data["metric_stats"]) == 219, "metric stats must sum to 219 retained findings")
    check(sum(d["count"] for d in data["design_stats"]) == 64, "design stats must sum to 64 unique studies")
    check(sum(y["count"] for y in data["year_stats"]) == 64, "year stats must sum to 64 unique studies")
    check(sum(j["count"] for j in data["journal_stats"]) == 64, "journal stats must sum to 64 unique studies")
    check(sum(d["count"] for d in data["study_db_coverage"]) >= 64, "study db coverage present")

    # ---- missing-fulltext workbook --------------------------------------
    check(MISSING_XLSX.exists(), "missing-fulltext workbook missing")
    if MISSING_XLSX.exists():
        wb = openpyxl.load_workbook(MISSING_XLSX, data_only=True)
        check("Missing Full Text" in wb.sheetnames and "Summary" in wb.sheetnames, "missing workbook sheets")
        ws = wb["Missing Full Text"]
        headers = [c.value for c in ws[1]]
        check("Name (Article Title)" in headers and "DOI" in headers, "missing workbook must contain Name and DOI columns")
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        check(len(rows) == 21, f"missing workbook must have 21 rows, got {len(rows)}")
        idx = {h: i for i, h in enumerate(headers)}
        dois = [str(r[idx["DOI"]] or "").strip() for r in rows]
        names = [str(r[idx["Name (Article Title)"]] or "").strip() for r in rows]
        check(all(dois) and all(names), "all missing-fulltext rows must have name and DOI")
        check(len(set(dois)) == 21, "missing-fulltext DOIs must be distinct")
        statuses = [r[idx["Access Status"]] for r in rows]
        check(statuses.count("ABSTRACT_ONLY") == 19 and statuses.count("METADATA_ONLY") == 2, "missing workbook status counts mismatch")
        _manifest_missing = {r["article_id"] for r in json.loads(read(EXTRACTION / "data" / "fulltext" / "fulltext_manifest.json")) if not r["is_fulltext"]}
        _workbook_ids = {str(r[idx["Article ID"]]) for r in rows}
        check(_workbook_ids == _manifest_missing, f"missing workbook IDs must equal the manifest's not-fulltext IDs: {sorted(_workbook_ids ^ _manifest_missing)}")
        summary_text = " ".join(str(c.value or "") for row in wb["Summary"].iter_rows() for c in row)
        check(ORG_FA in summary_text and ORG_EN in summary_text, "missing workbook Summary must include institution names")
        check("not retrieved" in summary_text.lower(), "missing workbook Summary must define 'not retrieved'")
        check("External Check 2026-12-22" in wb.sheetnames, "missing workbook must include the round-3 external-check sheet")
        if "External Check 2026-12-22" in wb.sheetnames:
            ws3 = wb["External Check 2026-12-22"]
            round3_rows = list(ws3.iter_rows(min_row=2, values_only=True))
            round3_ids = {str(r[0]) for r in round3_rows}
            check(len(round3_rows) == 21, f"round-3 external-check sheet must have 21 rows, got {len(round3_rows)}")
            check(round3_ids == _manifest_missing, "round-3 external-check IDs must equal the manifest's not-fulltext IDs")
    check(MAIN_XLSX.exists(), "main policy workbook missing")
    if MAIN_XLSX.exists():
        wb = openpyxl.load_workbook(MAIN_XLSX, data_only=True)
        check("Missing Full Text" in wb.sheetnames, "main workbook must include Missing Full Text sheet")
        check(wb["Missing Full Text"].max_row == 22, "main workbook missing sheet must have 21 data rows")
        exe = " ".join(str(c.value or "") for row in wb["Executive Summary"].iter_rows() for c in row)
        check(ORG_FA in exe and ORG_EN in exe, "main workbook Executive Summary must include institution names")
        check("43/64" in exe and "47/68" in exe, "main workbook must reconcile study/record full text")

    # ---- recommendation & copy guardrails -------------------------------
    rec_text = read(DASH / "recommendations.js")
    check("evidence_score" not in rec_text, "recommendations must not contain subjective evidence_score")
    check(rec_text.count("burden_pct: null") == 2, "two unmeasured recommendation burdens must be null")
    check("burden_pct: 5.0" not in rec_text and "burden_pct: 12.0" not in rec_text, "fabricated burden values must be gone")
    app_text = read(DASH / "app.js")
    check(not re.search(r"#[0-9a-fA-F]{3,8}\b", app_text), "app.js must not contain raw hex colors")
    check(app_text.count(".setOption(") == 1, "only setOpt may call chart.setOption directly")
    check("DATA.retrieval_round3" in app_text, "Methods tab must render the round-3 retrieval snapshot")
    check("downloads/retrieval_round3_report.md" in app_text and "downloads/retrieval_round3_status.csv" in app_text, "Methods tab must link the round-3 report and status CSV")
    check("radar" not in app_text.lower() or "radarTitle" in app_text, "radar chart should be replaced by same-unit bars")
    i18n_add = read(DASH / "i18n-additions.js")
    check("%%" not in i18n_add, "i18n must not double percent signs")
    check("sorted by reported local prevalence" not in i18n_add, "coverage table copy must match tier sort")
    check("most studies are cross-sectional" not in i18n_add, "removed false cross-sectional claim")
    check("Evidence Score" not in i18n_add and "امتیاز قوت شواهد" not in i18n_add, "invented evidence score copy must be gone")

    # ---- dashboard static assets ----------------------------------------
    index = read(DASH / "index.html")
    for asset in ["tokens.css", "styles.css", "redesign.css", "i18n.js", "i18n-additions.js", "icons.js", "birjand-geo.js", "recommendations.js", "app.js", "vendor/echarts.min.js", "vendor/d3.min.js", "data.js", "images/7.jpg", "images/1.jpg", "images/logos/tums.png", "images/logos/emri.png", "images/south-khorasan-birjand.png"]:
        check(asset in index, f"index.html must load {asset}")
    check("cdn.jsdelivr.net" not in index and "fonts.googleapis.com" not in index, "dashboard must not depend on CDN assets")
    check(not re.search(r'<(?:script|link)\b[^>]*(?:src|href)=["\'](?:https?:)?//', index, re.I), "dashboard must not load external JS/CSS resources")
    _css_all = " ".join(read(DASH / name) for name in ("tokens.css", "styles.css", "redesign.css"))
    check(not re.search(r'@import\s+(?:url\()?["\']?(?:https?:)?//|url\(\s*["\']?(?:https?:)?//', _css_all, re.I), "dashboard CSS must not import external resources")
    for asset in ["echarts.min.js", "d3.min.js", "fonts/IRANSansWeb.woff2", "fonts/plus-jakarta-sans-latin-wght-normal.woff2", "fonts/fraunces-latin-wght-normal.woff2", "fonts/jetbrains-mono-latin-wght-normal.woff2"]:
        check((DASH / "vendor" / asset).exists(), f"vendored asset missing: {asset}")
    check((DASH / "data.js").read_text(encoding="utf-8").startswith("window.POLICY_BRIEF_DATA = "), "data.js must be generated as a JS assignment")
    check('"schema_version": "2.0"' in read(DASH / "data.js"), "data.js must embed schema 2.0")
    redesign_css = read(DASH / "redesign.css")
    check(".chart-box svg text" in redesign_css and "direction: ltr" in redesign_css, "chart SVG labels need LTR direction so right-side y-axis labels stay visible")
    for dl in ["articles_without_fulltext.xlsx", "policy_brief_materials.xlsx", "policy_brief_summary.md"]:
        check((DASH / "downloads" / dl).exists(), f"dashboard download missing: {dl}")
    check("../data/" not in app_text, "dashboard must not link outside the Pages artifact root")
    check((EXTRACTION / "data" / "analysis" / "source_crosscheck_report.md").exists(), "source crosscheck report missing")
    check((EXTRACTION / "data" / "analysis" / "retrieval_upgrade_report.md").exists(), "retrieval upgrade report missing")
    check((DASH / "downloads" / "retrieval_upgrade_report.md").exists(), "retrieval report missing from dashboard downloads")
    check((EXTRACTION / "data" / "analysis" / "retrieval_round3_report.md").exists(), "retrieval round-3 report missing")
    check((DASH / "downloads" / "retrieval_round3_report.md").exists(), "retrieval round-3 report missing from dashboard downloads")
    check((EXTRACTION / "data" / "analysis" / "retrieval_round3_status.json").exists(), "retrieval round-3 status JSON missing")
    check((DASH / "downloads" / "retrieval_round3_status.csv").exists(), "retrieval round-3 status CSV missing from dashboard downloads")
    check((EXTRACTION / "data" / "analysis" / "accuracy_audit_2026-12-22.md").exists(), "accuracy audit report missing")
    check((DASH / "downloads" / "accuracy_audit_2026-12-22.md").exists(), "accuracy audit report missing from dashboard downloads")
    manifest = json.loads(read(EXTRACTION / "data" / "fulltext" / "fulltext_manifest.json"))
    check(sum(1 for r in manifest if r["is_fulltext"]) == 47, "full-text manifest must have 47 full-text records")
    check(sum(1 for r in manifest if r["extraction_status"] == "ABSTRACT_ONLY") == 19, "full-text manifest must have 19 abstract-only records")
    check(sum(1 for r in manifest if r["extraction_status"] == "METADATA_ONLY") == 2, "full-text manifest must have 2 metadata-only records")
    icons_js = read(DASH / "icons.js")
    check(icons_js.startswith("window.POLICY_ICONS = "), "icons.js must define the inline Tabler icon sprite")
    check('"dumbbell"' in icons_js and '"heart-handshake"' in icons_js and '"brain"' in icons_js, "selected Tabler icons missing from icons.js")
    check((DASH / "icons" / "LICENSE-tabler-icons.txt").exists(), "Tabler icon license file missing")
    check((DASH / "icons" / "SOURCES.md").exists(), "Tabler icon source note missing")
    check("landingPhotoAlt" in i18n_add and "landingPhotoCaption" in i18n_add and "heritageTileTile" in i18n_add, "Iranian visual i18n keys missing")
    check('id="tab-cohort"' in index and 'id="birjand-map"' in index and 'id="chart-cohort-years"' in index and 'id="cohort-timeline"' in index, "Birjand cohort page containers missing")
    check("tabCohort" in i18n_add and "cohortTitle" in i18n_add and "cohortTimelineTitle" in i18n_add, "cohort i18n keys missing")
    check("landingOwnersLabel" in i18n_add and "tumsLogoAlt" in i18n_add and "emriLogoAlt" in i18n_add, "landing owner logo i18n keys missing")
    check("cohortIntroTitle" in i18n_add and "cohortIntroP2" in i18n_add and "cohortStatusMentioned" in i18n_add and "cohortSamplingTitle" in i18n_add, "cohort intro/wave i18n keys missing")
    check("cohortManagedBy" in i18n_add and "cohortProtocolLink" in i18n_add and "cohortManagedByLabel" in i18n_add, "cohort management/protocol link i18n keys missing")
    check("cohortFormsTitle" in i18n_add and "cohortFormsNote" in i18n_add and 'id="cohort-forms"' in index, "cohort assessment-forms section missing")
    check((DASH / "flags" / "ir.svg").exists() and (DASH / "flags" / "gb.svg").exists(), "Iran/UK flag assets missing")
    check(index.count("data:image/svg+xml;base64,") >= 4 and (DASH / "flags" / "SOURCES.md").exists(), "language flags must be inlined with attribution")
    check(read(DASH / "birjand-geo.js").startswith("window.BIRJAND_GEOJSON = "), "Birjand boundary data missing")
    _geo = json.loads(read(DASH / "birjand-geo.js").split("=", 1)[1].strip().rstrip(";"))
    _ring = _geo["geometry"]["coordinates"][0]
    _signed = sum(_ring[i][0] * _ring[(i + 1) % len(_ring)][1] - _ring[(i + 1) % len(_ring)][0] * _ring[i][1] for i in range(len(_ring))) / 2
    check(len(_ring) == 63 and _signed < 0, "Birjand boundary must be clockwise (rewound) for D3 spherical rendering")
    check("32550207" in app_text and "10.1007/s40200-020-00504-5" in app_text, "BLAS protocol citation missing from cohort page")
    for key in ["orgNameFull", "tabOverview", "tabActions", "tabLandscape", "tabEvidence", "tabLibrary", "tabMethods", "noticeTitle", "noticeFooter"]:
        check(key in i18n_add, f"i18n-additions missing key {key}")

    # ---- institution attribution ----------------------------------------
    for path in [DASH / "index.html", DASH / "i18n-additions.js", DASH / "i18n.js", ROOT / "DESIGN.md", ROOT / "AGENTS.md", ROOT / "README.md", EXTRACTION / "data" / "analysis" / "policy_brief_summary.md"]:
        check(ORG_FA in read(path), f"institution (FA) missing in {path.relative_to(ROOT)}")
    check(ORG_EN in read(ROOT / "DESIGN.md") and ORG_EN in read(ROOT / "AGENTS.md"), "institution (EN) missing in docs")
    check(ORG_FA in read(DATA_PATH) and ORG_EN in read(DATA_PATH), "institution names missing in policy_brief_data.json definitions")

    # ---- report ----------------------------------------------------------
    if failures:
        print(f"FAILED {len(failures)} of {checks} checks:")
        for f in failures:
            print(" -", f)
        return 1
    print(f"PASS: {checks} contract checks succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
