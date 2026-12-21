# Policy Brief Literature Pipeline & Interactive Dashboard

**Institution:** مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران — Elderly Health Research Center, Tehran University of Medical Sciences

A **general, reusable, source-traceable pipeline** that takes **any Excel/CSV list of DOIs** placed in `list_of_articles/` and automatically produces:

1. **Step 1 — Multi-Source Discovery** (`src/step1_discover.py`)
   - Scans all `.xlsx`, `.xlsm`, and `.csv` files in `list_of_articles/` (any sheet/column).
   - Cleans & normalizes DOIs, deduplicates entries, and flags invalid/incomplete rows without stopping.
   - Queries **OpenAlex**, **PubMed (NCBI E-utilities)**, **Europe PMC**, **Crossref**, **Unpaywall**, and **Semantic Scholar**.
   - Checks and prioritizes legitimate open-access full-text candidates (JATS XML, PDF, OA HTML).
   - Outputs: `data/metadata/articles_metadata.json`, cached raw responses in `data/metadata/articles_raw_sources/`, and `data/metadata/step1_discovery_report.xlsx`.

2. **Step 2 — Full-Text Download & Structured Extraction** (`src/step2_extract.py`)
   - Downloads and validates open-access **JATS XML** (Europe PMC/PMC), **PDF** (PyMuPDF), and **OA HTML** (BeautifulSoup).
   - Rejects paywall HTML, CAPTCHA/challenge pages, and truncated/invalid binaries cleanly (never bypasses paywalls).
   - Segments extracted text into structured sections (`Abstract`, `Introduction`, `Methods`, `Results`, `Discussion`, `Limitations`, `Conclusion`, `Funding`) plus table captions/text for JATS XML.
   - Preserves verified abstracts when full text is closed-access (`ABSTRACT_ONLY`).
   - Outputs: `data/fulltext/pdfs/`, `xml/`, `html/`, `text/`, and `data/fulltext/step2_fulltext_manifest.xlsx`.

3. **Step 3 — Policy Brief Evidence Synthesis & Excel Workbook** (`src/step3_synthesize.py`)
   - Extracts **traceable, verbatim-quoted quantitative findings** from full texts (preferring `Results`/`Conclusion` sections) and verified abstracts:
     - Odds Ratios (OR / aOR), Hazard Ratios (HR / aHR), Risk/Rate Ratios (RR), regression coefficients (β), correlations (r), mean differences, AUROC/AUC, sensitivity/specificity
     - Prevalence / incidence / proportion percentages
     - Sample sizes (`n = ...`), age thresholds, study design classification, follow-up duration
     - Thematic policy domains (auto-tagged from MeSH terms, OpenAlex topics/concepts, keywords, and text)
     - Author-stated conclusions & policy/clinical recommendations
   - Every single statistic, theme count, and policy brief claim links directly to its exact **Article ID, DOI, full APA citation, source section, and verbatim snippet**.
   - Outputs: `data/analysis/policy_brief_materials.xlsx`, `data/analysis/articles_without_fulltext.xlsx` (all 21 records whose full text was not retrieved), `data/analysis/policy_brief_data.json`, and `data/analysis/policy_brief_summary.md`.
   - Data contract (schema 2.0) keeps DOI records (68) and unique studies (64) explicit; see `definitions` in the JSON and `../DESIGN.md`.

4. **Step 4 — Interactive Policy Brief Dashboard** (`src/step4_build_dashboard.py`)
   - Builds a standalone, editorial-grade HTML/CSS/JS dashboard (`../dashboard/index.html`) powered by self-hosted **Apache ECharts 5.5.1** and **D3.js 7.9.0** (no CDN at runtime).
   - Uses embedded `../dashboard/data.js` so it opens directly via double-click (`file://`) with **zero CORS errors** or server setup.
   - Seven top-level groups: **Overview, Actions, Evidence Landscape, Evidence Explorer, Birjand Cohort, Source Library, Methods** (with sub-tabs and deep-link hashes).
   - Includes a **References / Sources button on every KPI card, chart, statistic, and policy recommendation** that opens an accessible Reference Dialog showing exact articles, extraction status, DOIs, PubMed/PMC/OpenAlex links, APA citations, and verbatim evidence snippets.
   - Design system: warm parchment/teal palette, **IRANSans** for Persian, self-hosted Latin fonts, tokens in `../dashboard/tokens.css`, 2026 layer in `../dashboard/redesign.css`. See `../DESIGN.md` for the full design/UX contract and `../AGENTS.md` for engineering rules.
   - Birjand Cohort page: `tab-cohort` explains the Birjand Longitudinal Aging Study with a 3D-extruded OSM city boundary, wave timeline, assessment cards, corpus publication/design charts and protocol citation. Language switches include Iran/UK flags. Iranian visual layer: supplied local photos in `../dashboard/images/` — `7.jpg` (older Iranian women around a sofreh on a Persian carpet) anchors the landing cover; `1.jpg` is a subtle tilework texture in the hero; 5/8/9 appear in a slim heritage strip. Tabler Icons (MIT) are vendored in `../dashboard/icons/` and used for scanning aids. ECharts uses the SVG renderer; D3 scatter labels its axes; KPI cards include a full-text coverage meter.
   - A **Methods** tab reconciles the two populations (68 DOI records vs 64 unique studies), explains the evidence-coverage heuristic (not GRADE), lists limitations, and provides institution/citation details.

## Usage

```bash
# Run all 4 steps on whatever Excel/CSV files are inside list_of_articles/
python -m src.run_pipeline

# Run specific steps
python -m src.run_pipeline --steps 3,4

# Force re-download of cached metadata and full texts
python -m src.run_pipeline --steps 1,2 --force

# Verify the data contract, workbooks and dashboard guardrails
python scripts/verify_policy_brief.py
```

## Outputs

- `data/analysis/policy_brief_data.json` — canonical data contract (schema 2.0)
- `data/analysis/policy_brief_materials.xlsx` — KPI scorecard, prevalence, forest data, findings, takeaways, article master, data-quality log, missing-fulltext sheet
- `data/analysis/articles_without_fulltext.xlsx` — **21 records** with Name, DOI, DOI link, status, links, last-attempt summary and next step (19 abstract-only + 2 metadata-only)
- `data/analysis/policy_brief_summary.md` — concise policy brief summary
- `data/analysis/source_crosscheck_report.md` — OpenAlex/Crossref/PubMed audit of metadata, citations, missing full text and numeric claims (plus raw `openalex_crosscheck.json` and `crossref_crosscheck_missing.json`)
- `data/analysis/retrieval_upgrade_report.md` — round-2 browser/PMC/local-journal retrieval log and reclassification audit
- `../dashboard/index.html` — open directly; `../dashboard/data.js` is generated

## Data semantics (short)

- **DOI records = 68**, **unique studies = 64** after merging 4 duplicate preprint pairs. Study-level charts use the 64 unique studies; record-level figures are labelled separately.
- **Full text:** 43/64 unique studies (67.2%) — record level 47/68 (69.1%). **Abstract only:** 19; **metadata only:** 2.
- **Quantitative findings:** 299 from unique studies (286 local cohort + 13 literature context); 23 findings from duplicate preprints are excluded from the evidence table/forest plot.
- **Evidence tiers** are an evidence-coverage heuristic based on dedicated-study count and full-text availability — not GRADE, not a quality score.
- **Recommendations** are proposed policy actions (expert judgement); unmeasured burdens are `null`, not invented numbers.
- **Retrieval round 2 (2026-12-21):** 10 PMC HTML full texts imported through Playwright, 3 local-journal PDFs imported over HTTPS, 4 Springer abstracts captured; 4 body-less XML records reclassified as abstract-only. See `data/analysis/retrieval_upgrade_report.md`.
- **“Full text not retrieved”** means the automated pipeline did not retrieve it — not proof that the article is unavailable elsewhere.

See `../DESIGN.md` for the complete data/visual contract and `../AGENTS.md` for change rules and verification.

## Optional API Keys

Copy `.env.example` to `.env` to raise API rate limits for very large DOI lists:
- `OPENALEX_API_KEY`
- `NCBI_API_KEY`
- `USER_EMAIL` / `UNPAYWALL_EMAIL`
- `SEMANTIC_SCHOLAR_API_KEY`

The pipeline works without any API keys.

## Data Terms & Licenses

Please review terms and individual paper licenses before redistributing retrieved materials:
- OpenAlex: https://help.openalex.org/
- PubMed / NCBI: https://pubmed.ncbi.nlm.nih.gov/disclaimer/
- Europe PMC: https://europepmc.org/
- Crossref / Unpaywall / Semantic Scholar respective terms.
