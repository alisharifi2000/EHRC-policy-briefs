# Accuracy audit — 2026-12-22

Scope: dashboard statistics, cohort-page numbers, assessment-form source links, and the missing-fulltext workbook.

## 1. Snapshot totals (from `policy_brief_data.json`)

| Metric | DOI records (N=68) | Unique studies (N=64) |
|---|---:|---:|
| Full text | 47 (69.1%) | 43 (67.2%) |
| Abstract only | 19 (27.9%) | 19 (29.7%) |
| Metadata only | 2 (2.9%) | 2 (3.1%) |
| Open access | 55 (80.9%) | 51 (79.7%) |
| PubMed | 50 (73.5%) | 47 (73.4%) |
| PMC | 43 (63.2%) | 40 (62.5%) |
| Words extracted | 356,291 | 324,722 |
| Citations | — | 324 |

- Findings: **322 raw → 23 duplicate-preprint findings excluded → 299 unique-study findings** = **286 local cohort + 13 literature context**.
- Forest plot: **82** estimates.
- Policy takeaways: **87**.
- Prevalence benchmarks: **19**; KPI pillars: **14**; evidence-gap KPIs: **1**.
- Related corpus filter (title/abstract/keywords mention Birjand or BLAS, unique studies): **60 of 64**; dynamically computed on the cohort charts and caveats.

## 2. Numeric-token audit of dashboard copy

All numbers in `i18n.js`, `i18n-additions.js` and `recommendations.js` were extracted and checked against `policy_brief_data.json` and the extracted full texts.

- Percentage/value tokens matched the source data: 58.3, 64.2, 44.96, 31.02, 10.11, 2.05, 56.53, 27.15, 32.04, 32.84, 34.72, 19.94, 23.97, 62.27, 30.28, 16.78, 8.43, 25.8, 70, 84, etc.
- Effect values matched: aOR 2.05 (95% CI 1.33–3.15), aOR 2.47 (95% CI 1.95–3.14), HR 2.22 (95% CI 1.38–3.58), etc. — see `verify_policy_brief.py` for contract assertions; these values were previously checked against verbatim article sentences.
- The only tokens not present literally in the extracted blob were:
  - `1405` / `2027` — Persian/English **calendar dates**, not study statistics.
  - `31.0` and `34.7` — **rounded display forms** of stored 31.02% and 34.72%.
- The hard-coded fallback in static cohort HTML and the dynamic caveat were updated from 58 to **60 of 64** related studies.

## 3. Cohort wave numbers verified in source text

Search of extracted texts/abstracts of unique studies:

- `1420` / `1,420` present (13 unique studies; also protocol article link in page).
- `65%` present (10 unique studies; protocol response rate).
- `1025` / `1,025` present (ART-025, ART-026, ART-041).
- `1017` / `1,017` present (ART-025, ART-062, etc.).
- `293` microbiota sub-study present (including ART-048).
- Wave III is explicitly reported as **mentioned only / date not reported** and is not assigned a sample size.
- A true funnel was rejected after senior consultation because no cohort-level Wave-II/Wave-III retention counts exist; node sizes are explicitly not proportional to sample size.

## 4. Assessment-forms source audit

All **17 form cards / 46 source-ID buttons** were checked against the corpus. For every listed source article, the instrument term was found in the article's title/abstract/keywords or extracted full text:

- MMSE, 6-CIT, AMT, PHQ-9, MNA/MNA-SF, FFQ, PSQI, IPAQ, SF-12, Barthel, Lawton IADL, Social Capital Questionnaire, Frailty Index, Fried phenotype, SPPB, TUG, DMFT — **0 missing source matches**.
- Page note explicitly states the list is extracted from methods reported in included articles and may not be exhaustive.

## 5. Missing-fulltext workbook

- File: `extraction/data/analysis/articles_without_fulltext.xlsx` (copy published at `dashboard/downloads/articles_without_fulltext.xlsx`).
- **21 rows**: **19 `ABSTRACT_ONLY` + 2 `METADATA_ONLY`**.
- IDs: ART-002, 005, 006, 007, 008, 010, 013, 016, 018, 019, 020, 021, 023, 024, 029, 030, 031, 036, 056, 057, 067.
- Matches the manifest exactly: 21 missing IDs and 21 workbook IDs, no duplicates or omissions.
- Summary timestamp refreshed: 2026-12-22T09:13:02 UTC.
- Workbook definition retained: “full text not retrieved by the automated pipeline” is **not** a claim that no full text exists elsewhere.

## 6. Local-resource / verification status

- No external JS/CSS/CDN URLs in dashboard HTML or CSS; runtime network audit showed only the dashboard’s own origin.
- Verification: **175 contract checks passed** after the refresh.
