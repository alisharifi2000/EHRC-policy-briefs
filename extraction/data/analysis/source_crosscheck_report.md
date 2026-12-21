# Source cross-check & accuracy audit — 2026-12-21

> **Update — retrieval round 2 (2026-12-21):** the counts below describe the first cross-check snapshot. After reclassifying 4 body-less XML records, importing 10 PMC HTML full texts, 3 local-journal PDFs and 4 Springer abstracts, the final snapshot is **47/68 records and 43/64 studies with full text**, 19 abstract-only and 2 metadata-only, missing full text **21 records**, findings **322 raw → 299 unique (286 local + 13 context)**. See `retrieval_upgrade_report.md` for the full retrieval log and final numbers. The historical first-pass numbers below remain for audit traceability.

Scope: the 68 valid DOI records / 64 unique studies in `policy_brief_data.json`, the BLAS cohort page, and the numeric claims shown in the dashboard.

## 1. OpenAlex cross-check (60/68 DOIs returned)

- Endpoint: OpenAlex Works API, DOI filter in two batches; raw compact output: `data/analysis/openalex_crosscheck.json`.
- Matched **60 of 68** records.
- For matched records:
  - **Title:** 60/60 normalized titles matched the local metadata.
  - **Publication year:** 60/60 matched.
  - **Open-access flag/status:** 60/60 matched.
  - **PMCID:** 60/60 matched after normalizing the `PMC` prefix.
  - **PMID:** 59/59 local non-empty PMIDs matched; **ART-062** had an empty local PMID but OpenAlex returned `43216046`.
  - **Citations:** one difference: **ART-050** was 9 in the stored snapshot and 10 on OpenAlex at check time.
- OpenAlex did not return 8 records:
  - `ART-024` `10.1016/j.vacun.2024.08.002`
  - `ART-040` `10.34785/bums024.2022.026`
  - `ART-043` `10.21203/rs.3.rs-5741483/v1` (duplicate preprint)
  - `ART-045` `10.22037/aab.v14i1.39857`
  - `ART-053` `10.21203/rs.3.rs-2824131/v1` (duplicate preprint)
  - `ART-059` `10.21203/rs.3.rs-3197321/v1` (duplicate preprint)
  - `ART-060` `10.21203/rs.3.rs-963683/v1` (duplicate preprint)
  - `ART-063` `10.34785/bums024.2022.009`
- Crossref follow-up on those 8:
  - Returned metadata for `ART-024`, `ART-043`, `ART-053`, `ART-059`, `ART-060` (titles matched).
  - 404 (not indexed at that DOI endpoint): `ART-040`, `ART-045`, `ART-063` — these remain as supplied by the original discovery cache/input.
  - `ART-024`: Crossref issue year 2025 vs local 2024; local metadata follows the online-first/DOI year. Kept as 2024 and flagged here.
  - Raw output: `data/analysis/crossref_crosscheck_missing.json`.
- Semantic Scholar batch lookup returned HTTP 403 for missing records; Unpaywall returned the same PMC/publisher URLs already tried by the pipeline.

## 2. Metadata updates applied from the cross-check

Confirmed before updating:

- **ART-062** — PubMed confirms PMID `43216046`, DOI `10.1007/s40520-026-03548-4`, PMCID `PMC13888625`. Added PMID, PMCID, PubMed/PMC URLs and PubMed/Europe PMC source memberships.
- **ART-050** — citation count refreshed from 9 to 10 (OpenAlex).

Resulting snapshot totals after rerunning Step 3/4:

| Metric | DOI records (N=68) | Unique studies (N=64) |
|---|---:|---:|
| PubMed | 50 (73.5%) | 47 (73.4%) |
| PMC | 43 (63.2%) | 40 (62.5%) |
| Citations | — | 324 across unique studies |

Full text / abstract-only / metadata-only counts are unchanged: 38/24/6 records and 34/24/6 unique studies. Findings remain 276 raw → 23 duplicate-preprint excluded → 253 unique-study findings (243 local + 10 context).

## 3. Full-text retrieval status

- Missing full text remains **30 records** (24 `ABSTRACT_ONLY`, 6 `METADATA_ONLY`), all unique studies. See `articles_without_fulltext.xlsx`.
- OpenAlex/Unpaywall gave publisher or PMC links for several missing green-OA records, but direct retrieval of those links failed at verification time:
  - PMC PDF/landing URLs returned HTTP 403 or an HTML challenge page.
  - Europe PMC `fullTextXml` returned 404/502 for the probed PMC IDs.
  - Publisher URLs (e.g. Maturitas) returned HTTP 403.
- Therefore no record was silently reclassified as full text. The missing list remains an honest **“not retrieved by the pipeline”** list, not a claim that those articles do not exist elsewhere.

## 4. Numeric claims audited against the corpus/data

The following UI/recommendation numbers were checked against `policy_brief_data.json` and the source article text:

- Cognitive impairment: MMSE 58.3%, 6-CIT 64.2% (ART-014) — verified in full text.
- Illiteracy 44.96% (ART-011) — verified.
- Probable 31.02% / confirmed 10.11% sarcopenia; malnutrition aOR 2.05 (95% CI 1.33–3.15) (ART-046) — verified in abstract/full text.
- Depression 19.94% (ART-066); 34.72% in severe sarcopenia (ART-012); malnutrition aOR 2.47 (95% CI 1.95–3.14) (ART-005) — verified.
- Hypertension 56.53% (ART-011); diabetes 27.15% (Wave 1) / 32.04% (Wave 2) (ART-011 / ART-026) — verified.
- Periodontitis 32.84% (ART-026) — verified.
- DMFT missing-teeth share 84.51% in the diabetic group (and 85.46% without diabetes) (ART-026) — verified in full text; the “>84%” claim is conservative.
- Tetanus non-immunity >70% (ART-063) — verified in abstract.
- Frailty index 23.97%, frailty phenotype 21.69% (ART-051); multi-domain “some type of frailty” 62.27% (ART-002) — verified.
- Mild CKD fall crude HR 2.22 (95% CI 1.38–3.58) (ART-022) — verified in full text.
- Vitamin D insufficiency 30.28%, deficiency 25.74% (ART-003) and deficiency 8.425% in another wave (ART-065); age-standardized anemia 16.78% (ART-054) — verified.
- Osteoporosis/DXA/bone-mineral/fracture: **0 dedicated studies** — no title/abstract match in the 64 unique studies; KPI tier `Evidence Gap`.
- Polypharmacy: **13 unique studies mention polypharmacy** in title/abstract/full text, but **0 dedicated polypharmacy studies** — verified by regex search.
- Action card 08 (osteoporosis gap) had three unrelated fall/frailty papers as its sources; fixed to `article_ids: []` so the disabled “Sources (0)” state is honest.
- BLAS cohort page: 1,420 wave-I participants, 65% response, 60+ years, 10-year planned follow-up, urban/rural sampling, six assessment domains — checked against Moodi et al. 2020 (DOI `10.1007/s40200-020-00504-5`, PMID `32550207`) and included articles.
- BLAS corpus count: 58 of 64 unique studies mention Birjand/BLAS in title/abstract/keywords; year distribution 2021:3, 2022:11, 2023:6, 2024:12, 2025:13, 2026:13 (sum 58) — verified against the article data.

## 5. Remaining honest limits

- Citation counts and OA indexing change over time; they are a snapshot dated 2026-12-21 (verified/updated to OpenAlex at that time).
- 8 DOIs are absent from OpenAlex; 3 of those are also 404 at the Crossref DOI endpoint. They were not dropped.
- Wave II/III dates vary across included studies; the cohort page reports the conflicts and does not invent a reconciled date.
- “Mention of Birjand/BLAS” is not proof that a study used BLAS data; the cohort page states this caveat.
- `scripts/verify_policy_brief.py` now checks the updated PubMed/PMC/citation totals and the source/asset requirements.
