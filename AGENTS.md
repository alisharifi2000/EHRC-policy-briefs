# AGENTS.md — Policy Brief Pipeline & Dashboard

Read this before changing the pipeline, data contract, or dashboard. See [`DESIGN.md`](DESIGN.md) for the visual/UX contract and [`README.md`](README.md) for usage.

## 1. Project in one paragraph

`extraction/src/step1_discover.py` reads DOI lists in `extraction/list_of_articles/` and enriches them from OpenAlex, PubMed, Europe PMC, Crossref, Unpaywall, Semantic Scholar. `extraction/src/step2_extract.py` downloads/validates open-access full text (JATS XML, PDF, OA HTML) and stores verified abstracts when full text is unavailable. `extraction/src/step3_synthesize.py` builds the KPI scorecard, prevalence benchmarks, forest-plot data, quantitative findings, takeaways, policy Excel/Markdown, and the missing-fulltext workbook. `extraction/src/step4_build_dashboard.py` embeds `extraction/data/analysis/policy_brief_data.json` into `dashboard/data.js`. The dashboard is static vanilla HTML/CSS/JS (ECharts 5.5.1 + D3 7.9.0 vendored), opened from `file://`.

**Institution:** `مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران` / `Elderly Health Research Center, Tehran University of Medical Sciences`.

## 2. Commands

```powershell
# Full pipeline (network-heavy Steps 1/2 only if inputs/cache changed)
cd extraction; python -m src.run_pipeline

# Rebuild synthesis + dashboard data from cached metadata/full text
cd extraction; python -m src.run_pipeline --steps 3,4

# Verification
python extraction/scripts/verify_policy_brief.py

# Local preview for Playwright (do not replace the DSH GUI server)
python -m http.server 8765 --bind 127.0.0.1
# http://127.0.0.1:8765/dashboard/index.html
```

Do not run Steps 1/2 casually: they make external API calls and can overwrite cached metadata/full text. Step 3 is deterministic from cached data; Step 4 only embeds JSON and checks assets.

## 3. Source of truth & generated files

- Input DOI list: `extraction/list_of_articles/DOI of BLAS articles.xlsx`
- Metadata: `extraction/data/metadata/articles_metadata.json`, raw cache in `extraction/data/metadata/articles_raw_sources/`
- Full text: `extraction/data/fulltext/` (pdfs/xml/html/text), `extraction/data/fulltext/fulltext_manifest.json`, `extraction/data/fulltext/step2_fulltext_manifest.xlsx`
- Synthesis: `extraction/data/analysis/policy_brief_data.json` (canonical numbers), `policy_brief_materials.xlsx`, `policy_brief_summary.md`, **`articles_without_fulltext.xlsx`**
- Source audit: `extraction/data/analysis/source_crosscheck_report.md`, `retrieval_upgrade_report.md` and raw `openalex_crosscheck.json` / `crossref_crosscheck_missing.json`; **ART-062** was enriched with PubMed PMID/PMCID (`43216046` / `PMC13888625`) and **ART-050** citation refreshed to 10 from OpenAlex on 2026-12-21. After removing article identifiers from duplicate preprints, PubMed 47/68 records and 47/64 studies; PMC 40/68 and 40/64; citations 324.
- Retrieval round 2 (2026-12-21): reclassified **4 XML records without `<body>`** (ART-004, ART-006, ART-009, ART-026) from FULLTEXT_XML to ABSTRACT_ONLY; imported **10 PMC HTML full texts** via Playwright browser (`pmc_browser`); imported **3 local-journal PDFs** (ART-040, ART-063, ART-068 via `journal_bums_https`); captured **4 Springer abstracts** (ART-007, ART-020, ART-029, ART-030). New totals: fulltext 47/68 records, 43/64 studies; missing 21 (19 abstract-only + 2 metadata-only); findings 322 raw → 299 unique (286 local + 13 context); forest points 82; takeaways 87.
- Retrieval round 3 (2026-12-22): legitimate-source check of all 21 missing records; **0 new full texts**, counts unchanged. 4 PMC green records have confirmed release dates in 2027 (ART-005 2027-02-05, ART-006 2027-03-03, ART-021 2027-06-19, ART-067 2027-05-27); 4 publisher OA/free-to-read records (ART-002, ART-036, ART-056, ART-057) were blocked by HTTP 403 bot checks; 13 are closed with no OA copy. See `extraction/data/analysis/retrieval_round3_report.md`, `retrieval_round3_status.json` / `.csv`; the missing-fulltext workbook gets a dated "External Check 2026-12-22" sheet from the status JSON. Step 3 also embeds the snapshot as `policy_brief_data.json → retrieval_round3`, and the Methods tab renders a dated follow-up card with counts, PMC dates, OA links and report/CSV downloads.
- Dashboard data: `dashboard/data.js` — **generated; never edit by hand**. Edit `extraction/src/step3_synthesize.py` / `extraction/src/step4_build_dashboard.py` and rerun.

## 4. Statistical contract (do not break)

The dataset mixes DOI records and unique studies. **Never silently mix denominators.**

Audited snapshot (schema 2.0, 2026-12-26):

| Metric | DOI records (N=68) | Unique studies (N=64) |
|---|---:|---:|
| Full text | 47 (69.1%) | 43 (67.2%) |
| Abstract only | 19 (27.9%) | 19 (29.7%) |
| Metadata only | 2 (2.9%) | 2 (3.1%) |
| Open access | 55 (80.9%) | 51 (79.7%) |
| PubMed | 47 (69.1%) | 47 (73.4%) |
| PMC | 40 (58.8%) | 40 (62.5%) |
| Words extracted | 356,291 | 324,722 |
| Citations | — | 324 across unique studies |

- **Default analytical population for study-level charts: unique studies (N=64).** Record-level figures use all 68 DOI records and must be labelled as such.
- 4 duplicate preprint pairs are merged (`ART-043→ART-022`, `ART-053→ART-032`, `ART-059→ART-014`, `ART-060→ART-033`). `preprint_dup_count=4`.
- Findings: `all_record_findings=322`, `duplicate_preprint_findings=23`, `reviewed=299`, `excluded=80`, `unique_study_findings=219`, `local_cohort=209`, `literature_context=10`. The evidence table and forest plot exclude duplicate-preprint findings.
- Summary keys: legacy keys (`fulltext_count`, `abstract_only_count`, `oa_count`, etc.) are **record-level** for compatibility. Prefer `summary.record_counts`, `summary.study_counts`, `summary.finding_counts`, `summary.study_article_ids`.
- `study_counts.total = 64`, `record_counts.total = 68`, `finding_counts.unique_study_findings = 219`.
- KPI `unique_studies_dedicated` = title-regex match; `unique_studies_any` = title or body match. Counts overlap across KPIs and can exceed 64.
- Evidence tiers are a **heuristic**: 0 dedicated → Evidence Gap; ≥6 dedicated and ≥3 full text → Strong; ≥4 dedicated or (≥2 with longitudinal/review and ≥1 full text) → Moderate; ≥2 → Emerging; else Limited. **Not GRADE, not risk of bias, not a quality score.** Label it wherever shown.
- Prevalence benchmarks are single-study local-cohort estimates, not pooled. Never rank across outcome definitions as “burden”.
- Recommendations in `dashboard/recommendations.js`: `burden_pct` must be `null` when no local prevalence exists (currently osteoporosis gap and polypharmacy gap). Do not invent values or subjective `evidence_score`. Phasing/priority is editorial judgement and must be labelled.
- `fulltext_count` for a KPI is the count among dedicated studies; UI displays `fulltext_count / unique_studies_dedicated`.

If you add a statistic: add the explicit numerator/denominator to the Step 3 contract, update `definitions` in `policy_brief_data.json`, update the dashboard to read the new key, and add an assertion to `extraction/scripts/verify_policy_brief.py`. Never hardcode a number in JS that can be derived from data.

## 5. Dashboard architecture

- **No build step, no framework, no network at runtime.** Scripts are classic `<script>` tags; `file://` must work. Do not add CDN links or `fetch()`.
- **Vendored assets:** `dashboard/vendor/echarts.min.js`, `dashboard/vendor/d3.min.js`, `dashboard/vendor/fonts/*.woff2`. Font source/licence: `dashboard/vendor/fonts/SOURCES.md`. Persian UI font is **IRANSans** (self-hosted from GitHub mirror; FontIran licence applies to redistribution).
- **Iranian visual layer:** supplied local images live in `dashboard/images/` (never hotlink); `7.jpg` is the dignified landing photo (older women around a sofreh on a carpet), `1.jpg` is a subtle tilework texture in landing/Overview hero, and 5/8/9 are a decorative heritage strip. Keep imagery out of chart/table backgrounds. New tokens: `--firoozeh`, `--firoozeh-light`, `--lapis`, `--saffron`, `--wood` in `tokens.css`.
- **Landing owner logos:** the landing top bar shows TUMS and EMRI marks in white badges between the institution pill and language switch. Assets: `dashboard/images/logos/tums.png`, `dashboard/images/logos/emri.png`; provenance: `dashboard/images/logos/SOURCE.md`. Alt text uses `tumsLogoAlt` / `emriLogoAlt` and the group label `landingOwnersLabel`; keep these keys and `data-i18n-alt` wiring when editing the landing.
- **Icons:** Tabler Icons (MIT) are vendored as SVGs in `dashboard/icons/` and embedded as `window.POLICY_ICONS` in `dashboard/icons.js`; use `icon(name)` from `app.js` (inline SVG, `currentColor`, `aria-hidden`). Attribution: `dashboard/icons/SOURCES.md` + `LICENSE-tabler-icons.txt`. Do not add icon fonts or external icon CDNs.
- **Design tokens:** `dashboard/tokens.css` is the only place for raw color/font/spacing values. `styles.css` is the legacy base; `redesign.css` is the 2026 layer. **No raw hex in `dashboard/app.js`** (verified) — use the `COL` object (resolved from tokens at load) for ECharts/D3, and `var(--token)` inside HTML/CSS template strings. In CSS components, use `var(--...)`.
- **App structure (`dashboard/app.js`):** one IIFE; `DATA = window.POLICY_BRIEF_DATA`; `I18N = window.DASHBOARD_I18N` (base `i18n.js` + overrides `i18n-additions.js`); `state` holds active group/sub, pagination, sort, drawer, network keyword toggle. `GROUPS`, `ALIAS`, `SUB_CONFIG` define navigation. `renderCurrentTab()` dispatches by group/sub via double `requestAnimationFrame`; `syncTabsUI`/`syncSubUI` toggle `hidden` + `.active` + ARIA; `disposeInactive`/`resizeVisible` manage charts.
- **Charts:** use `initChart(id)` + `setOpt(chart, option)` (the wrapper adds `aria.enabled`, default textStyle 13 px, confines tooltips, disables animation under reduced motion and calls `setOption(option, true)`). ECharts uses the **SVG renderer** (crisp text) in `initChart`; keep that unless a chart becomes too large. Do **not** call `chart.setOption` directly; do not dispose/recreate on every render. Charts inside hidden panels return `null`; rendering happens after the panel is shown. The extraction donut uses `aria.decal.show = true`; D3 scatter has explicit axis labels.
- **RTL chart labels:** ECharts/D3 SVG text inherits the page `dir=rtl`, which makes right-side category-axis labels render leftwards over the bars. `redesign.css` forces `direction: ltr` on SVG text inside `.chart-box*` and `.chart-box-network`; keep that rule. When adding a chart, verify its y-axis labels in Persian mode.
- **Filters:** select option values are KPI ids (`kpi_id`, `primary_domain_id`), never full labels. Current filters: quant (`q-*`), library (`l-*`), takeaways (`t-*`), recommendations takeaways (`r-*`), forest (`f-*`). Search inputs are debounced; pagination resets on filter change. `l-status` includes `METADATA_ONLY` and `UNIQUE_ONLY`.
- **Drawer:** `#ref-drawer` is a real dialog (`role=dialog`, `aria-modal`, `hidden` toggled, focus trap, background `inert`, body scroll lock, Escape/backdrop close, focus return). Keep these behaviors.
- **Tables:** sortable `th` have `tabindex=0`, `role=button`, `aria-sort`; `syncLibrarySortSelect()` keeps the library sort dropdown in sync. CSV export exports filtered + sorted + unpaginated rows.
- **Methods tab:** `renderMethodsTab()` builds reconciliation, definitions, tier rules, data quality, institution, citation, and local downloads from DATA. If you change definitions, update this renderer and `DESIGN.md`.
- **Actions tab:** 9 recommendations render as native `<details class="action-card">` accordions inside a two-column multicolumn `.action-grid`; `#btn-toggle-all-actions` expands/collapses all. The intervention-type donut card (`#chart-rec-type`) is intentionally hidden and should not be re-enabled without a new design decision.
- **Birjand Cohort tab (`cohort`):** new 7th group (`#tab-cohort`, `#nav-cohort`, aliases `birjand`/`blas`), rendered by `renderCohortTab()` + `renderBirjandMap()`. `dashboard/birjand-geo.js` (`window.BIRJAND_GEOJSON`) is a 63-point OSM city-boundary polygon, **rewound clockwise** for D3 spherical polygons (otherwise `d3.geoArea` treats it as the complement and the map renders as a rectangular slab); map extrusion is decorative and **urban only** (10 rural sampling regions are not mapped). Facts/timeline come from the BLAS protocol (Moodi et al. 2020, DOI 10.1007/s40200-020-00504-5, PMID 32550207) and included studies; wave dates conflict across studies and are shown as reported. Do not derive retention from the 1,025/1,017 oral-health sub-study numbers. Corpus-relation charts filter unique studies by `birjand|\bBLAS\b` in title/abstract/keywords (currently 60 of 64) and label counts accordingly. The tab now starts with a county introduction (Birjand city/county, urban/rural sampling, 10 rural regions), the management/cooperation statement (Elderly Health Research Center, TUMS · Birjand University of Medical Sciences) and protocol DOI/PubMed buttons, plus the supplied South Khorasan/Birjand locator map (`dashboard/images/south-khorasan-birjand.png`), followed by a sampling mini-diagram, a vertical `ol.wave-flow` (status markers: confirmed / reported / mentioned / planned) and a 17-card assessment-forms grid (`#cohort-forms`) mapping instruments to domains and representative source article IDs. Do not imply wave-III confirmation or retention from node sizes; do not replace the flow with a true funnel (no overall Wave-II/III retention data). The publication-year chart is a flat zero-baseline time-trend line with visible points, no smoothing, and a hollow/dashed partial 2026 point.
- **Language flags:** `.lang-btn[data-set-lang]` buttons include inlined flag SVGs (Iran for FA, Union Jack for EN, `lipis/flag-icons`, MIT, `dashboard/flags/SOURCES.md`). Keep them decorative (`alt=""`, `aria-hidden`); the language name text remains.
- **Navigation aliases:** `activateTab("forest")` → evidence/forest; `activateTab("library")` → library/registry; etc. Keep `ALIAS` working for legacy buttons and deep links. Hash format: `#g=<group>&s=<subtab>`.

### Adding a new chart
1. Add the container ID in `index.html` inside the appropriate panel; keep `role`/`aria` from the renderer.
2. In the renderer, call `initChart(id)`, `setCardCopy(id, title, subtitle)` and `setOpt(chart, option)`.
3. Use `COL.*` for colors; use `fontFam()` for fonts; wrap mixed-direction values with `dir="ltr"`.
4. Add a click handler opening `openRefDrawer(title, articleIds, { quotes })`.
5. Verify in desktop 1440×900 (all sub-tabs) and check console.

### Adding a new top-level group/sub-tab
- Add to `GROUPS`, `ALIAS` (if legacy alias needed), `SUB_CONFIG` (if sub-tabs), the HTML `role=tablist`/`tab`/`tabpanel` markup with `aria-controls`, and `syncSubUI` wiring via `wireTablist`.
- Add bilingual labels in `i18n-additions.js` (`tabOverview` etc. are read via `tab${CapitalizedGroup}`).

## 6. Copy & causal-language rules

- Persian default, English toggle. All visible strings must exist in both languages in `i18n.js`/`i18n-additions.js`.
- Use “associated with / reported in / co-mentioned” — **not** “causes / drives / leads to” for observational findings. Chart subtitles for prevalence/forest and the network legend state this.
- Evidence tier must be called “heuristic / پوشش شواهد” and explicitly “not GRADE”.
- Recommendations are “proposed policy action (expert judgement) / پیشنهاد سیاستی (قضاوت کارشناسی)”.
- Do not claim “most studies are cross-sectional” (the data show 49/64 longitudinal/cohort). Do not claim a polypharmacy-specific zero dedicated study without verifying; the combined immunization/polypharmacy KPI has 2 dedicated tetanus studies. Phrase polypharmacy gap specifically.
- `radar` copy was removed; the chart is now same-unit bars. `quadrant` copy was removed; it is now a coverage table. Keep `i18n-additions.js` aligned with the actual chart.
- Persian digits: `faNum()` only for UI metrics/labels, never DOIs/URLs/English quotes. Use `fmtPctNum()` for percentages (it already includes `%`/`٪`; do not append another).
- Date: `fmtDate(iso)` renders Persian calendar for FA and English date for EN; landing/header/footer use `DATA.generated_at`.

## 7. Institution attribution (mandatory)

Exact Persian string: **مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران**.

It must appear in: landing top pill, landing “Prepared by”, header brand-org line, footer, page title/meta, Methods institution/citation cards, Excel exports (both workbooks), Markdown summary, README/DESIGN/AGENTS. Use `T("orgNameFull")` in the dashboard (English mode combines English + exact Persian), and `ORG_NAME_FA`/`ORG_NAME_EN` in `extraction/src/step3_synthesize.py`. Do not remove or abbreviate it.

## 8. Missing-fulltext workbook

`extraction/src/step3_synthesize.py → export_missing_fulltext_excel()` writes `extraction/data/analysis/articles_without_fulltext.xlsx` from records with `is_fulltext == False` (21 records: 19 ABSTRACT_ONLY + 2 METADATA_ONLY; all are unique studies). Columns include `Name (Article Title)`, `DOI`, `DOI Link`, access status, links, last-attempt summary, suggested next step; a Summary sheet states the definition: **“not retrieved by the automated pipeline” is not a claim that the article is unavailable elsewhere.** The same rows are appended as a “Missing Full Text” sheet in `policy_brief_materials.xlsx`. Do not silently drop blank names/DOIs; report them.

## 9. Verification before claiming done

1. `cd extraction; python -m src.run_pipeline --steps 3,4` (run from `extraction/`)
2. `python extraction/scripts/verify_policy_brief.py` (run from repo root)
3. `node --check dashboard/app.js` (and `i18n-additions.js`, `recommendations.js`, `i18n.js`)
4. Start a local static server (not a replacement for the DSH GUI) and check `http://127.0.0.1:8765/dashboard/index.html` in Playwright at **1440×900 desktop**:
   - landing → overview; all seven groups and every sub-tab render;
   - no console errors; every visible canvas has non-zero width/height;
   - domain filters return rows (e.g. `q-domain` choose a KPI), status filter `METADATA_ONLY` returns 2, `UNIQUE_ONLY` returns 64;
   - drawer opens, focus is trapped, Escape/backdrop closes, focus returns;
   - language switch updates `lang`/`dir`, notice/hero, charts, drawer copy; no double `%%`;
   - CSV export uses filtered rows;
   - Methods page shows 68/64 reconciliation and exact institution names.
5. Re-run the same checks after any data refresh; numbers may change — update the audited snapshot in this file, DESIGN.md and tests together.

**Do not report success without running the verification.** If a provider/network search is unavailable, say so and use direct URL fetches/GitHub API; do not fabricate research.

## 10. Known caveats / gotchas

- `styles.css` still contains legacy styles; `redesign.css` overrides them. When adding a component, prefer new classes in `redesign.css` and token variables.
- The header intentionally hides `#corpus-subtitle` on desktop to stay compact; the counts are in the hero/landing/notice. Keep the element for compatibility.
- `setOpt` is the only safe chart entry point (adds ARIA + `notMerge`). `initChart` returns `null` for hidden/zero-width containers — check before using.
- `renderCurrentTab` is async (double rAF); tests should wait ~300 ms after clicks.
- `drawer.hidden` is used in addition to `.open`; do not remove `hidden` handling or background `inert`.
- `state.showNetworkKeywords` defaults to false; the network toggle button is injected at boot if absent. Keep the toggle label updated on language switch (`networkToggleLabel()`).
- `l-sort` select has a disabled “Custom sort” option for header sorts that have no dropdown equivalent (`title`, `domain`).
- Font licensing: IRANSans is not freely redistributable without rights from FontIran; see `dashboard/vendor/fonts/SOURCES.md`.
- Graph outputs: `.codegraph/` and `graphify-out/` are local indexes (CodeGraph 246 nodes / 1,142 edges; Graphify code-only 153 nodes / 397 edges). Regenerate after structural changes if needed; they are not runtime dependencies.

## 11. Skills / expert workflow

- UI work: load `ui-ux-pro-max`, `modern-web-guidance`, `impeccable`/`design-system` as applicable; use `senior-expert-ask` for high-level design review only.
- CodeGraph: `.codegraph/` exists. Use `codegraph explore "<question>"` or MCP `codegraph_explore` before broad grep/read.
- Graphify: `graphify-out/graph.json` exists (code-only). Query with `graphify query "..."`; rebuild with `graphify . --code-only` if needed.
- Expert consultations used in this redesign (3+ calls, up to 10 allowed): architecture/data contract, UI/UX direction, complex frontend blueprint, design critique. Research sources included W3C ARIA APG tabs, Apache ECharts ARIA handbook, Plotly public-health dashboards, Decision-First dashboard governance (GitHub), digital-go-jp policy dashboard assets, WCAG 2.2 quick reference.

### December 2026 brief checks

Keep the 68-record / 64-study reconciliation above. ART-014 and its preprint ART-059 are one study. In the overview, check MMSE 789/1,353 (58.3%), type 2 diabetes 366/1,348 (27.15%, ART-011) and lack of tetanus immunity 132/186 (71%, ART-063). ART-026 periodontitis 32.84% applies to participants without diabetes. Verify both DOCX downloads after changing the synthesis or documents.

## Finding review · 26 December 2026

Of 322 extracted rows, 23 were duplicate preprint rows. AI reviewers checked the remaining 299 against the available sources, corrected 168, kept 51 unchanged and excluded 80. The 219 retained rows include 194 full-text checks and 25 abstract-only checks. The forest plot contains 104 local estimates with usable confidence limits. Rounded CI endpoints do not determine the reported P value. Seven of the 43 cached study texts are preprints. The study register links to these versions.

[Review decisions](dashboard/downloads/finding_review.csv) preserve the original finding IDs. Step 3 applies [the reviewed snapshot](extraction/finding_review.json) before aggregation and stops on extraction drift. Reconcile new source rows before updating the snapshot. Steps 3 and 4 do not regenerate Word documents. Run `python extraction/scripts/build_word_briefs.py` afterwards and inspect both documents.
