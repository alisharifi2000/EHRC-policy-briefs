# Retrieval round 3 — legitimate-source check for the 21 missing full texts (2026-12-22)

Scope: the 21 DOI records whose full text had not been retrieved by the pipeline after round 2 (19 `ABSTRACT_ONLY` + 2 `METADATA_ONLY`). This check used legitimate sources only. Sci-Hub and other unauthorized copies were not used.

## Bottom line

- **0 new full texts retrieved** and **0 new abstracts retrieved**.
- The corpus is unchanged: **47/68 DOI records (69.1%)** and **43/64 unique studies (67.2%)** have full text; **21 records remain missing** (19 abstract-only, 2 metadata-only).
- **8 of the 21 have an open-access route**:
  - **4 PMC green OA records** are under a confirmed delayed-release embargo; they become available in PMC on **2027-02-05**, **2027-03-03**, **2027-06-19** and **2027-05-27**.
  - **4 publisher OA/free-to-read records** (2 gold, 2 bronze) are listed as open by Unpaywall and OpenAlex, but the publisher sites returned **HTTP 403** to this environment (Cloudflare / ScienceDirect bot checks). They may open normally in a browser on another network.
- **13 records are closed** with no OA location in any of the sources checked (OpenAlex, Unpaywall, Semantic Scholar, Europe PMC, OpenAIRE, CORE, DOAJ) and no preprint version found.
- No numbers, abstracts or full texts were fabricated.

## Sources checked on 2026-12-22

- Fresh OpenAlex works lookup (locations, OA status), Unpaywall v2, Semantic Scholar Graph API, Europe PMC REST, Crossref.
- OpenAIRE search API (aggregated repository instances) and CORE API v3 (repository records and public full-text availability).
- DOAJ article API for the gold OA records; Unpaywall `oa_locations` for direct PDF URLs.
- Publisher/DOI landing pages and PMC pages via HTTP requests and a headless/headed browser (Chromium and Firefox).
- Wayback Machine availability/CDX for archived copies of the OA article URLs.
- EHRC public site (`ehrc.tums.ac.ir`) article listing and article pages (reached through a translation proxy after the direct IP was blocked).
- OpenAlex title search for alternate/preprint versions of each of the 21 papers.

Search-engine results were not usable from this environment: Google Scholar returned HTTP 429, Bing returned unrelated results, ResearchGate returned HTTP 403, CORE's web UI was behind Cloudflare, and Internet Archive Scholar required human verification. Fatcat API lookups timed out. These are access limitations, not evidence that no copy exists.

## The 8 records with an open-access route

### A. PMC green OA — confirmed embargo dates (4 records)

PMC pages returned HTTP 403 with the title "This article will be available in PMC on …" and an explicit delayed-release reason. No full text is available in PMC before those dates.

| ID | DOI | PMCID | PMC release date |
|---|---|---|---|
| ART-005 | [10.1007/s40200-025-01852-w](https://doi.org/10.1007/s40200-025-01852-w) | PMC12876493 | **2027-02-05** |
| ART-006 | [10.1007/s40200-026-01927-2](https://doi.org/10.1007/s40200-026-01927-2) | PMC12957666 | **2027-03-03** |
| ART-021 | [10.1007/s40200-026-01947-y](https://doi.org/10.1007/s40200-026-01947-y) | PMC13282431 | **2027-06-19** |
| ART-067 | [10.1007/s40200-026-01962-z](https://doi.org/10.1007/s40200-026-01962-z) | PMC13216449 | **2027-05-27** |

Next step: re-check PMC after the listed date. Until then, the publisher versions are behind a paywall.

### B. Publisher OA / free-to-read — blocked by publisher bot protection (4 records)

These are flagged as open or free-to-read by Unpaywall and OpenAlex. The publisher pages returned HTTP 403 from this environment, so the text could not be downloaded here. Direct links for a normal browser:

| ID | DOI | OA status | Direct link(s) | 2026-12-22 result |
|---|---|---|---|---|
| ART-002 | [10.1016/j.maturitas.2023.107905](https://doi.org/10.1016/j.maturitas.2023.107905) | bronze | [publisher PDF](https://www.maturitas.org/article/S037851222300511X/pdf) | HTTP 403 (Cloudflare) |
| ART-036 | [10.1016/j.aggp.2024.100005](https://doi.org/10.1016/j.aggp.2024.100005) | gold (CC BY 4.0) | [ScienceDirect article](https://www.sciencedirect.com/science/article/pii/S295030782400002X) | HTTP 403 (ScienceDirect) |
| ART-056 | [10.1016/j.nutos.2024.10.004](https://doi.org/10.1016/j.nutos.2024.10.004) | gold (CC BY-NC-ND 4.0) | [publisher PDF](https://www.clinicalnutritionopenscience.com/article/S2667-2685(24)00099-8/pdf) | HTTP 403 (Cloudflare) |
| ART-057 | [10.1016/j.tjnut.2023.06.033](https://doi.org/10.1016/j.tjnut.2023.06.033) | bronze | [DOI / ScienceDirect](https://doi.org/10.1016/j.tjnut.2023.06.033) | HTTP 403 (ScienceDirect) |

Next step: open these links in a normal browser or through the library. They are free to read / open access; the failure here is a publisher bot block, not a paywall.

## The 13 closed records — no OA copy found (13 records)

All are `closed` in OpenAlex and Unpaywall. OpenAIRE returned only publisher/PubMed records (no repository instances); CORE returned no public full text; OpenAlex title searches found no matching preprint version. DOI links for library/document-delivery requests:

| ID | DOI | Journal (year) | Status |
|---|---|---|---|
| ART-007 | [10.1186/s41110-025-00408-5](https://doi.org/10.1186/s41110-025-00408-5) | Nutrire (2025) | ABSTRACT_ONLY |
| ART-008 | [10.3233/mnm-230087](https://doi.org/10.3233/mnm-230087) | Mediterranean Journal of Nutrition and Metabolism (2024) | ABSTRACT_ONLY |
| ART-010 | [10.2174/1567205019666220913114154](https://doi.org/10.2174/1567205019666220913114154) | Current Alzheimer Research (2022) | ABSTRACT_ONLY |
| ART-013 | [10.1016/j.gerinurse.2025.03.052](https://doi.org/10.1016/j.gerinurse.2025.03.052) | Geriatric Nursing (2025) | ABSTRACT_ONLY |
| ART-016 | [10.1093/ageing/afag226](https://doi.org/10.1093/ageing/afag226) | Age and Ageing (2026) | ABSTRACT_ONLY |
| ART-018 | [10.3233/mnm-230096](https://doi.org/10.3233/mnm-230096) | Mediterranean Journal of Nutrition and Metabolism (2024) | ABSTRACT_ONLY |
| ART-019 | [10.2174/1573399818666220606143934](https://doi.org/10.2174/1573399818666220606143934) | Current Diabetes Reviews (2022) | ABSTRACT_ONLY |
| ART-020 | [10.1186/s41110-026-00550-8](https://doi.org/10.1186/s41110-026-00550-8) | Nutrire (2026) | ABSTRACT_ONLY |
| ART-023 | [10.1111/psyg.12809](https://doi.org/10.1111/psyg.12809) | Psychogeriatrics (2022) | ABSTRACT_ONLY |
| ART-024 | [10.1016/j.vacun.2024.08.002](https://doi.org/10.1016/j.vacun.2024.08.002) | Vacunas (English Edition) (2024) | METADATA_ONLY |
| ART-029 | [10.1007/s12144-024-05740-z](https://doi.org/10.1007/s12144-024-05740-z) | Current Psychology (2024) | ABSTRACT_ONLY |
| ART-030 | [10.1007/s12126-025-09619-7](https://doi.org/10.1007/s12126-025-09619-7) | Ageing International (2025) | ABSTRACT_ONLY |
| ART-031 | [10.1016/j.clnesp.2024.07.049](https://doi.org/10.1016/j.clnesp.2024.07.049) | Clinical Nutrition ESPEN (2024) | METADATA_ONLY |

Notes:
- ART-024 has an alternate English-edition DOI listed by OpenAlex, [10.1016/j.vacune.2025.100373](https://doi.org/10.1016/j.vacune.2025.100373); it is also closed and has no OA location.
- ART-031 is typed as `conference-abstract` by OpenAlex; it remains `METADATA_ONLY`.
- No abstract was found for ART-024 or ART-031 in OpenAlex or Semantic Scholar on this check.

Next step: request through the TUMS library/document-delivery service, or email the corresponding author for the accepted manuscript. Because these are EHRC/BLAS papers, a co-author copy is likely the fastest legitimate route.

## EHRC website check

The public EHRC site article listing (`ehrc.tums.ac.ir/article`, two pages, 17 unique article entries) was reachable through a translation proxy. None of the 21 missing titles appears in that listing. The article pages checked are news summaries and contained no PDF/attachment link. This is not an exhaustive search of all EHRC publications; it only confirms that the public listing reachable on 2026-12-22 does not provide these texts.

## Impact on the dataset

No data were added, removed or changed. The pipeline was not rerun with new full texts. The current summary remains:

| Metric | DOI records (N=68) | Unique studies (N=64) |
|---|---:|---:|
| Full text | 47 (69.1%) | 43 (67.2%) |
| Abstract only | 19 (27.9%) | 19 (29.7%) |
| Metadata only | 2 (2.9%) | 2 (3.1%) |

## Artifacts

- `retrieval_round3_status.json` — per-record structured result (route, OA status, PMCID, release date, next step).
- `retrieval_round3_status.csv` — same table for spreadsheet use.
- `retrieval_round3_sources.json` — fresh OpenAlex, Unpaywall, Semantic Scholar and Europe PMC responses.
- `retrieval_round3_openalex_search.json` — OpenAlex title search results (alternate/preprint versions).
- `retrieval_round3_openaire.json` — OpenAIRE repository instances.
- `retrieval_round3_core.json` — CORE records and public full-text availability.

## Suggested author-request text

> Dear [author], we are compiling the EHRC/BLAS evidence base and could not retrieve the full text of "[title]" (DOI: [DOI]) through the publisher or open repositories. Could you please share the accepted manuscript or the version you are permitted to distribute for our internal research synthesis? Thank you.
