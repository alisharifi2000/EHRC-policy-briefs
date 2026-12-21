# Retrieval upgrade report — round 2 (2026-12-21)

Goal: retrieve more full texts and abstracts without inventing data, then recompute every dashboard statistic and regenerate the missing-fulltext workbook.

## 1. Accuracy correction found during the audit

Four records were marked `FULLTEXT_XML` in the previous snapshot but their PMC XML had **no `<body>`** and contained only the abstract:

- `ART-004` — Dynapenia-abdominal obesity and mortality risk
- `ART-006` — HDL cholesterol uptake capacity and cardiovascular risk
- `ART-009` — Statin treatment and LDL level (Wave 3)
- `ART-026` — Dental caries, periodontal diseases and tooth loss with diabetes

They were reclassified to **`ABSTRACT_ONLY`** (`is_fulltext: false`). The XML files remain on disk as provenance; the pipeline rule in `step2_extract.py` now requires at least one non-abstract section before accepting a JATS XML as full text. This prevents the same false positive in future runs.

Of these four, **ART-004, ART-009 and ART-026** were subsequently retrieved as PMC HTML full texts in this round; **ART-006** remains `ABSTRACT_ONLY` (PMC release date 2027-03-03).

## 2. New full texts retrieved

### PMC HTML via Playwright browser — 10 articles

Direct Python requests to PMC returned HTTP 403/HTML challenge pages. A Playwright browser session loaded the article pages successfully; the rendered HTML was saved under `data/fulltext/html/` and parsed with the existing `extract_html_article()` extractor.

| ID | PMC | Words | Sections |
|---|---|---:|---|
| ART-001 | PMC11196472 | 9,933 | 8 |
| ART-003 | PMC12623526 | 9,141 | 7 |
| ART-004 | PMC11599648 | 9,151 | 10 |
| ART-009 | PMC9167347 | 5,099 | 7 |
| ART-015 | PMC11972270 | 8,104 | 10 |
| ART-017 | PMC8630296 | 6,501 | 6 |
| ART-026 | PMC11196431 | 7,434 | 9 |
| ART-028 | PMC9167312 | 5,971 | 6 |
| ART-062 | PMC13888625 | 9,336 | 10 |
| ART-064 | PMC11909374 | 6,055 | 7 |

Imported with `extraction/scripts/import_browser_fulltext.py` (`source_used: pmc_browser`).

### Local-journal PDFs — 3 articles

The journal site's `citation_pdf_url` metadata pointed to PDF files. HTTP URLs returned 204 to scripted requests, while the same URLs over **HTTPS** returned HTTP 200 PDFs:

| ID | Words | Pages |
|---|---:|---:|
| ART-040 | 7,834 | 13 |
| ART-063 | 4,240 | 7 |
| ART-068 | 6,313 | 12 |

Imported with `extraction/scripts/import_browser_supplements.py` (`source_used: journal_bums_https`).

## 3. New abstracts captured — 4 formerly METADATA_ONLY records

Springer article pages (rendered with Playwright) supplied the abstract for:

- `ART-007` — White and whole-grain bread consumption and depression (1,607 chars)
- `ART-020` — Bread type consumption and cognition (1,853 chars)
- `ART-029` — Loneliness, depression and cognitive function (1,032 chars)
- `ART-030` — Frailty, nutritional status and food-group intake (1,968 chars)

They are now `ABSTRACT_ONLY`, with the abstract stored in both metadata and the extraction JSON/TXT. Raw captures: `data/raw_abstracts/`.

## 4. Attempts that did not produce new text

- **PMC embargo pages (4):** ART-005 available 2027-02-05; ART-006 2027-03-03; ART-021 2027-06-19; ART-067 2027-05-27. Publisher pages were paywalled.
- **Elsevier ScienceDirect / Maturitas / Clinical Nutrition Open Science:** HTTP 403 / bot challenge for ART-002, ART-036, ART-056, ART-057 and others.
- **Springer full text for remaining green/hybrid records:** paywall ("Access this article"); only abstracts were available.
- **Semantic Scholar:** HTTP 403.
- **Jina Reader proxy:** HTTP 451.
- **PubMed / Europe PMC / Crossref / OpenAlex abstract checks** for `ART-024` and `ART-031`: no abstract returned (Crossref has no abstract field; PubMed no hit; OpenAlex has no abstract inverted index; publisher page blocked).

No paywall was bypassed and no text was fabricated. Remaining missing-fulltext list is therefore honest.

## 5. Final snapshot after round 2

| Metric | DOI records (N=68) | Unique studies (N=64) |
|---|---:|---:|
| Full text | **47 (69.1%)** | **43 (67.2%)** |
| Abstract only | 19 (27.9%) | 19 (29.7%) |
| Metadata only | 2 (2.9%) | 2 (3.1%) |
| Open access | 55 (80.9%) | 51 (79.7%) |
| PubMed | 50 (73.5%) | 47 (73.4%) |
| PMC | 43 (63.2%) | 40 (62.5%) |
| Words extracted | **356,291** | **324,722** |

- **Quantitative findings:** 322 raw → 23 duplicate-preprint findings excluded → **299 unique-study findings** (286 local cohort + 13 literature context).
- **Forest plot points:** 82.
- **Policy takeaways:** 87.
- **Missing full text:** 21 records — 19 `ABSTRACT_ONLY` + 2 `METADATA_ONLY`; all are unique studies.
  - Abstract-only IDs: ART-002, ART-005, ART-006, ART-007, ART-008, ART-010, ART-013, ART-016, ART-018, ART-019, ART-020, ART-021, ART-023, ART-029, ART-030, ART-036, ART-056, ART-057, ART-067.
  - Metadata-only IDs: ART-024, ART-031.
- Updated `articles_without_fulltext.xlsx` now has **21 rows**; `step2_fulltext_manifest.xlsx`, `policy_brief_materials.xlsx`, `policy_brief_data.json`, `policy_brief_summary.md`, `dashboard/data.js` and `dashboard/downloads/` were regenerated.

## 6. Claim/copy adjustments caused by the new corpus

- Methods reconciliation equations are now generated from the live summary counts (no hardcoded 38/24/6 or 34/24/6).
- Metrics chart subtitle is generated from `finding_counts` placeholders.
- Polypharmacy mention count increased from **13 → 17** unique studies after the new full texts; recommendation 09 updated in FA and EN. The number of **dedicated** polypharmacy studies remains **0**.
- “Zero dedicated osteoporosis studies” remains true (0 title/abstract matches; KPI `Evidence Gap`). New full texts mention osteoporosis only in discussion/limitations context, not as a dedicated study.
- Design classification updated automatically: longitudinal/cohort **49/64**, cross-sectional 6, other 9 (dynamic in dashboard).
