# DESIGN.md — Healthy Aging Evidence Dashboard

Institution: **مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران**  
English: **Elderly Health Research Center, Tehran University of Medical Sciences**

This document is the design contract for the interactive policy-brief dashboard in [`dashboard/`](dashboard/index.html). The source of truth for visual values is [`dashboard/tokens.css`](dashboard/tokens.css); the source of truth for numbers is [`extraction/data/analysis/policy_brief_data.json`](data/analysis/policy_brief_data.json) and its `definitions` object.

---

## 1. Product intent

**Audience:** health policymakers, center leadership, researchers, and communications staff.

**Jobs to be done, in order:**
1. In 3 seconds: see what needs attention (evidence gap, highest reported prevalence, first proposed action).
2. In 10 seconds: understand why it matters and what action is proposed.
3. In 30 seconds: reach the exact study, verbatim quote, DOI, and method behind a claim.

**Mode:** Operate + Read. This is an evidence instrument, not a marketing page. Visual ambition is expressed through editorial typography, a calm parchment/teal palette, and precise evidence cues — not decoration.

**Decision-first rules:**
- Preserve all evidence, but limit first-view exposure.
- Every headline number has a unit and denominator.
- Never invent a score, ranking, or composite index.
- Mixed-unit or non-comparable measures are not forced onto one radar/score.
- Recommendations are labelled as **proposed policy action (expert judgement)**, not measured effects.
- Observational evidence is described as association, not causation.

---

## 2. Information architecture

Seven top-level groups; legacy 8-tab names remain as aliases for deep links and reference buttons.

| Group | Label (FA / EN) | Sub-tabs | Purpose |
|---|---|---|---|
| `overview` | نمای کلی / Overview | — | Hero, three-item notice, executive digest, prevalence benchmarks, 14 KPI cards |
| `actions` | توصیه‌ها و اقدام / Actions | `roadmap`, `actions`, `takeaways` | Three-phase roadmap, 9 proposed actions, article takeaways |
| `landscape` | چشم‌انداز شواهد / Evidence Landscape | `visuals`, `epi`, `network` | Coverage table, same-unit coverage bars, tier distribution, heatmap, epidemiology charts, network & scatter |
| `evidence` | کاوش شواهد / Evidence Explorer | `forest`, `quant` | Forest plot (OR/aOR/HR/RR with 95% CI) and filterable quantitative evidence table |
| `library` | کتابخانه منابع / Source Library | `registry`, `takeaways`, `hygiene` | All 68 DOI records, extracted takeaways, data hygiene log |
| `methods` | روش‌شناسی / Methods | — | Population reconciliation, definitions, tier heuristic, limitations, institution, citation, downloads |

Legacy aliases: `kpis→overview`, `recs→actions`, `visuals/epi/network→landscape`, `forest/quant/evidence→evidence`, `library→library`, `methods→methods`.

URL hash: `#g=<group>&s=<subtab>` (optional deep link; safe on `file://`).

---

## 3. Design tokens

Source: [`dashboard/tokens.css`](dashboard/tokens.css). Components and JS chart colors must reference tokens, not raw hex.

### 3.1 Surfaces & ink

| Token | Value | Role |
|---|---|---|
| `--bg` | `#F7F3EA` | Parchment page background |
| `--surface` | `#FFFFFF` | Cards and controls |
| `--surface-tint` | `#FCF9F3` | Quiet fills, table headers, quote boxes |
| `--surface-dark` | `#14322F` | Landing, hero, drawer header |
| `--border` | `#DED5C5` | Hairline card/table borders |
| `--ink` | `#18262F` | Primary text (≈15:1 on white) |
| `--ink-secondary` | `#3E4D57` | Supporting text (≈8.7:1 on white) |
| `--ink-muted` | `#52616B` | Metadata, helper text (≈6.4:1 on white) |

### 3.2 Accents & chart roles

| Token | Value | Role |
|---|---|---|
| `--accent` | `#A63F2A` | Terracotta; selected CTA, risk, evidence gap (text-safe ≈6.2:1 on white) |
| `--teal` | `#175E52` | Evidence coverage, protective factors, primary chart series |
| `--navy` | `#1F4668` | Secondary chart series, links, focus |
| `--gold` | `#7A5608` | Caution, abstract-only, moderate/emerging evidence |
| `--plum` | `#5B3F62` | Research priorities, secondary categorical |
| `--grey` | `#5F6B76` | Non-significant / metadata |
| `--risk` / `--protective` / `--null` | accent / teal / grey | Forest-plot direction semantics |
| `--series-1…8` | navy, accent, teal, gold, plum, blue-teal, grey, wine | Categorical chart palette |
| `--heat-1…6` | parchment → deep teal | Sequential heatmap |

Evidence-strength scale (one meaning everywhere): Strong = teal, Moderate = navy, Emerging = gold, Limited = grey, Evidence Gap = accent. Always pair color with a text label.

### 3.3 Typography

- Persian UI: **IRANSans** (`IRANSansWeb*.woff2`, weights 300/400/500/700/900), self-hosted under `dashboard/vendor/fonts/`. Fallback: Tahoma, Segoe UI.
- English UI: **Plus Jakarta Sans** (body), **Fraunces** (display), **JetBrains Mono** (numbers/code), self-hosted Fontsource variable builds.
- Scale: 14 / 15 / 16 / 18 / 22 / 28 / 40 px. Body is 16 px; no body text below 14 px.
- Persian line-height: 1.85 body, 1.5 headings, no letter-spacing.
- Numbers in Persian UI use Persian digits via `faNum()`; DOIs, URLs, English quotes, and CI expressions are wrapped in `dir="ltr"`/`<bdi>` where needed.
- Source/licence note for fonts: [`dashboard/vendor/fonts/SOURCES.md`](dashboard/vendor/fonts/SOURCES.md). IRANSans requires the appropriate licence from FontIran for redistribution.

### 3.4 Spacing, shape, elevation

- 4 px base: 4 / 8 / 12 / 16 / 24 / 32 / 48 / 64.
- Radii: 6 / 8 / 12 / 18 / pill.
- Shadows: one subtle hairline shadow (`--shadow-sm`), a medium elevation for hover/overlay. Prefer 1 px borders over shadows.
- Main shell max-width: 1320 px; page padding: `clamp(16px, 3vw, 32px)`.

---

## 4. Shell & layout

### 4.1 Landing cover
- Full-screen deep teal/pine gradient with a subtle dot grid; editorial title in IRANSans Black.
- Exact institution name appears in the top pill and in the “Prepared by” block.
- Owner/publisher logos: **TUMS** and **EMRI** appear as white badges in the landing top bar between the institution pill and language switch (`dashboard/images/logos/`). Alt text switches with the UI language; the badges collapse to compact 40 px tiles on mobile. Source/provenance: `dashboard/images/logos/SOURCE.md`.
- Generation date is rendered from `data.generated_at` in the Persian calendar (FA) or English date (EN).
- Five summary cards: unique studies, full-text coverage (43/64 · 67.2%), prevalence benchmarks, 95% CI effects, evidence gaps.
- One primary CTA (“Enter interactive dashboard”) plus three shortcut ghost buttons.

### 4.2 Header
- Sticky; compact one-row brand block + one-row seven-tab pill navigation.
- Brand: eyebrow, title, institution name. The long descriptive `brand-sub` is intentionally hidden on desktop; counts are shown in the hero and landing.
- Utilities: language switch, “Cover page”, “All refs (64)”.
- Tabs: pill style, active = ink background + cream text; inactive = muted ink; 38 px min-height; keyboard roving tabindex.

### 4.3 Main content
- Cards: white surface, 1 px hairline border, 12–18 px radius, 16–26 px padding. No nested cards.
- Two-column evidence grid: equal-height cards via flex/grid; the first evidence-landscape grid (coverage table + same-unit bars) stacks full-width at 1440 px for legibility.
- Section headings use display typography; subtitles carry denominator/unit/caveat.
- Subtabs are a pill segmented control; each subpanel is a real `role="tabpanel"` with hidden state.

### 4.4 Methods page
- Seven cards: population reconciliation table (68 records vs 64 unique studies), key definitions, tier heuristic + counts, data quality/limitations, a dated round-3 missing-fulltext follow-up (21 records: 4 PMC release dates, 4 publisher-OA links, 13 closed; links to the report/CSV/audit), institution/attribution, citation + local downloads.
- Exact institution names (FA and EN) and data contract version.

### 4.5 Iranian visual identity & older-adult representation

- **Landing cover:** two-column editorial split — copy + actions on the inline-start side, supplied photo `dashboard/images/7.jpg` (older Iranian women seated around a sofreh on a Persian carpet) on the inline-end side. Photo sits in a hairline gold-framed 4:3 panel; alt text is provided for accessibility, but no visible caption or explanatory overlay is shown — the imagery is part of the Iranian visual identity. A subtle tilework ornament (image 1) sits behind the dark teal landing gradient. Under the stats, a slim four-tile decorative strip shows tile/muqarnas (1), carpet motif (5), stained glass/wood (8) and bazaar/craft (9) without visible captions. It is intentionally decorative (`aria-hidden`), not behind data.
- **Overview hero:** same dark teal gradient with a very subtle overlay of `images/1.jpg` (muqarnas/tilework); readability is preserved by the dark gradient overlay. Never place photos behind charts, tables or data labels.
- **Palette additions:** `--firoozeh #1F8A7A`, `--firoozeh-light #6FD3C7`, `--lapis #1F4668`, `--saffron #B7791F` (decorative only), `--birjand-hl #FF6F02` (sampled from the supplied county map), `--wood #5A3A22` (rare hairline). Text contrast uses the existing dark ink/teal/gold tokens, not light turquoise on parchment.
- **Older adults:** dignified imagery, no stereotyped cane/hunched icons; icon set uses one consistent outline family. Copy continues to address policymakers and older adults directly; the image is illustrative, not evidence about the cohort, and is not described with visible overlay text.
- **Iconography:** Tabler Icons (MIT) outline SVGs are vendored in `dashboard/icons/`, embedded as `window.POLICY_ICONS` in `dashboard/icons.js`, and rendered with `icon(name)` as inline SVG using `currentColor` and `aria-hidden="true"`. Use for landing stat cards, notice markers, KPI category headers, action accordion markers and other scanning aids — not for every table cell/legend/chart label. Attribution: `dashboard/icons/SOURCES.md` + `LICENSE-tabler-icons.txt`.
- **RTL chart labels:** SVG text inside chart containers is forced LTR so right-side category-axis labels extend into the reserved right margin (Persian shaping preserved). This fixes the prevalence-by-study chart and all other ECharts/D3 chart labels; verify every chart in FA mode.
- **Pattern restraint:** one motif per screen region; no carpet/tile pattern behind data text; no more than three photos per screen.

### 4.6 Birjand Cohort page & bilingual flags

- **New 7th group `cohort`** (`#tab-cohort`, nav `#nav-cohort`, aliases `birjand`, `blas`) placed between Evidence Explorer and Source Library. Header now has seven pills; verified no wrap/overflow at 1440×900. Renderer: `renderCohortTab()` in `app.js`; map renderer: `renderBirjandMap()`.
- **Hero:** dark teal/lapis band with four source-aware chips: ≥60 years, 1,420 wave-I participants, 65% response rate, ≥10-year planned follow-up (protocol).
- **County introduction & locator:** a two-column intro band explains Birjand city/county, the urban and rural sampling frame (10 rural regions), and the 2018–2019 baseline (1,420; 65% response). The supplied portrait map `dashboard/images/south-khorasan-birjand.png` shows South Khorasan Province with Birjand County highlighted and an Iran inset; it links to the full-size PNG. A three-node sampling diagram (urban → rural → total) is generated with Tabler icons and token colors.
- **Management & protocol links:** the intro includes a callout stating that the cohort is managed by the Elderly Health Research Center, Tehran University of Medical Sciences, in cooperation with Birjand University of Medical Sciences. It also links the BLAS protocol article (DOI `10.1007/s40200-020-00504-5`) and PubMed (`PMID 32550207`); the full citation remains in the limits card.
- **Wave flow (`ol.wave-flow`):** replaces the horizontal timeline with a vertical flow of four nodes (01–04) and status markers — confirmed (solid/filled, Wave I 2018–2019), reported by studies (dashed/half-filled, Wave II 2021–2022), mentioned only (dotted/hollow, Wave III; date not reported, ART-009), planned (outlined, ≥10-year follow-up). A legend carries the same shape/text cues plus an “n not reported” key; source buttons open the reference drawer. Per-node evidence strips show n = 1,420 · 65% response for Wave I, explicitly “not reported in corpus” for Wave II and Wave III, and planned ≥10-year follow-up for the last node; Wave II also shows sub-study chips (oral exams 1,025; analysed records 1,017; microbiota 293) labelled as sub-studies, not cohort retention. A persistent note states node size is not proportional to sample size. **No true funnel is used** because no overall Wave-II/Wave-III retention counts exist and a tapered shape would imply invented attrition. Dates remain reported, not reconciled.
- **3D map:** inline SVG of the Birjand urban boundary from `window.BIRJAND_GEOJSON` (`dashboard/birjand-geo.js`, OpenStreetMap Nominatim, ODbL). The polygon is rewound clockwise for D3 spherical polygons; D3 `geoMercator` + 14 stacked offset paths create a decorative 3D extrusion with turquoise/lapis gradient, saffron pin and shadow (the earlier CCW ring rendered the complement as a slab). It shows **urban boundary only**; rural sampling regions are not mapped; extrusion height encodes no data. Attribution: `Boundary © OpenStreetMap contributors (ODbL)`.
- **Facts table:** design, population, setting, urban/rural sampling, wave-I baseline and follow-up; each row carries a source badge (`Protocol` / `Protocol + studies`).
- **Assessments:** six icon cards per protocol (Moodi et al. 2020): structured interviews, anthropometry, ECG, ophthalmology, fasting blood biobank at −80°C, biochemical/haematologic markers.
- **Assessment forms & domains (`#cohort-forms`):** 17 instrument cards extracted from included-article methods — MMSE, 6-CIT, AMT, PHQ-9, MNA/MNA-SF, FFQ, PSQI, IPAQ, SF-12, Barthel ADL, Lawton IADL, Social Capital Questionnaire, Frailty Index, Fried phenotype, SPPB, TUG and DMFT/oral examination. Each card names the domain it covers and links representative source article IDs to the reference drawer. A note states the list is extracted from included articles and may not be exhaustive.
- **Corpus relation charts:** ECharts SVG time-trend line chart of publication years for the **60 of 64** unique studies mentioning Birjand/BLAS in title/abstract/keywords; flat `--firoozeh` line with visible points, zero baseline, no smoothing and click-to-source per year; the 2026 point is hollow/dashed as a partial year (2021:3, 2022:11, 2023:6, 2024:12, 2025:13, 2026:13; 2026 may be incomplete); horizontal design-distribution chart with count-in-category labels (longitudinal/cohort dominant); compact table of 10 sample related studies with click-to-source.
- **Limits & protocol citation:** sub-study numbers are not cohort retention; mention of BLAS/Birjand is not proof of BLAS data use; counts refer to this 64-study corpus, not the full BLAS bibliography. Protocol: Moodi et al., J Diabetes Metab Disord 2020;19(1):551–559, DOI 10.1007/s40200-020-00504-5, PMID 32550207, PMCID PMC7271344 — links included.
- **Language flags:** every `.lang-btn` carries the appropriate flag: Iran flag for فارسی, Union Jack for English. SVGs come from `lipis/flag-icons` (MIT; `dashboard/flags/SOURCES.md`). They are inlined as data URIs in `index.html` so offline/file:// loads do not issue an extra request; `flags/` keeps the source SVGs and licence. Flags are decorative (`alt=""`, `aria-hidden`); the button text names the language.

---

## 5. Chart & table semantics

| Surface | Type | Population / unit | Rules |
|---|---|---|---|
| Prevalence benchmarks | ECharts horizontal bars | 19 single-study local estimates (unique studies) | Sorted by value in display; title states “by study, not pooled”; subtitle says color = KPI domain, not severity; click opens source; tooltip shows article ID and evidence level. |
| Evidence coverage table (replaces scatter quadrant) | HTML table | 14 KPI pillars | Default sort: evidence tier (gaps first), then dedicated count, then prevalence. Columns: pillar, reported prevalence, dedicated studies, full-text/dedicated, citations, coverage tier. No bubble-size or cross-axis comparison. |
| Coverage of 5 core syndromes (replaces radar) | ECharts grouped bars | Counts of unique studies | Two same-unit series: dedicated studies and studies with full text. Citations in tooltip. No normalized composite or radar. |
| Tier distribution (replaces funnel) | ECharts horizontal bars | 14 KPI pillars | Count per heuristic tier; labels outside bars; click lists pillar sources. |
| KPI × design heatmap | ECharts heatmap | Dedicated unique studies | Sequential single-hue scale; count in each cell; legend states unit; top 5 designs; short design labels; click opens sources. |
| Forest plot | D3 whiskers + HTML rows | Local-cohort OR/aOR/HR/RR with valid 95% CI, unique studies | Log scale; null line at 1.0; filled = full text, hollow = abstract; color = risk/protective/non-significant; text says association, not causation. |
| Evidence table | HTML table + filters | 219 retained findings (209 local + 10 context) | Duplicate-preprint findings excluded; origin/level/metric/domain filters; source excerpt and review note; sortable headers with aria-sort. |
| Timeline | ECharts stacked bars + line | 64 unique studies | Three status stacks (full text / abstract only / metadata only) + citations line. |
| Extraction status | ECharts donut | 64 unique studies | PDF/XML vs abstract-only vs metadata-only; record-level 68 view is on Methods. |
| Tools / designs / databases / journals | ECharts bars | 64 unique studies | Direct labels; RTL-aware axis position; three status stacks for designs/journals. |
| Network | D3 force graph | KPI pillars (default) or pillars + top 12 keywords | Default KPI-only to reduce clutter; keyword toggle; edges = co-mentioned/co-studied, not causal; click opens sources. |
| Sample vs citations | D3 scatter | Unique studies with n ≥ 30 | Log sample-size axis; circle = full text, hollow diamond = abstract; click opens source. |
| Metric distribution | ECharts bars | 219 retained findings | Counts by metric type; click opens source articles. |

Removed/replaced from the original dashboard:
- Radar chart of mixed normalized axes → same-unit grouped bars.
- Scatter quadrant with overlapping labels and arbitrary thresholds → coverage table.
- Funnel with clipped small-stage labels → tier distribution bars.
- Subjective “evidence score /100” → removed; action cards show evidence tier + dedicated/full-text counts.
- Fabricated `burden_pct` values for osteoporosis (5.0) and polypharmacy (12.0) → `null`; chart only plots measured actions and states “Burden not measured”.
- Hardcoded “17 studies mention polypharmacy” kept only where verified; the action card scopes the gap to polypharmacy specifically.
- Intervention-type donut removed (low-information 9-action split); the burden chart now uses the full row.
- 9 bilingual action cards converted to compact native `<details>` accordions: summary shows current-language title, phase, evidence-tier chip and a code; rationale, both language versions, target/owner/tool/impact and source button live in the expanded body. “Expand all / Collapse all” control included.
- Methods reconciliation equations are rendered in an isolated `dir="ltr"` `.eq-block` so RTL does not reorder arithmetic.
- **Visualization upgrades (2026-12-21):** ECharts now uses the SVG renderer for crisp vector text/lines (canvas fallback available via `initChart`); default chart text is 13 px, tooltips are confined, and animation is disabled under `prefers-reduced-motion`. The extraction donut uses ECharts decal patterns for non-color discrimination. D3 scatter now labels its axes (sample size on a log scale; citations). KPI cards include a thin full-text coverage meter (`fulltext_count / unique_studies_dedicated`). Icons from Tabler (MIT) mark landing stats, notices, KPI categories and action accordions.

---

## 6. Data semantics & trust layer

Canonical definitions live in `policy_brief_data.json → definitions` and are rendered on the Methods page.

- **DOI record:** one unique valid DOI after exact-duplicate cleanup (N=68).
- **Unique study:** DOI record after merging 4 duplicate preprint/published pairs (N=64). **Default analytical population for study-level charts.**
- **Full text:** verified PDF or JATS XML extracted by the pipeline. Unique-study: 43/64 (67.2%); record-level: 47/68 (69.1%). Never mix denominators.
- **Abstract only:** 19 unique studies / 19 records (29.7% / 27.9%).
- **Metadata only:** 2 unique studies / 2 records (3.1% / 2.9%).
- **Open access:** 51/64 studies (79.7%); record-level 55/68 (80.9%).
- **PubMed:** 47/64 studies; record-level 47/68. **PMC:** 40/64; record-level 40/68.
- **Findings:** 322 extracted across all records; 23 belong to duplicate preprints and are excluded from the evidence table/forest plot; 299 candidates reviewed, 80 excluded and 219 retained (209 local cohort and 10 literature context).
- **KPI “dedicated”:** title matches a KPI regex; **“any mention”:** title or body matches. Counts overlap across KPIs and can exceed 64.
- **Evidence tier:** coverage heuristic only (rules on Methods). Not GRADE, not risk of bias, not a quality score.
- **Prevalence headline:** first curated overall local-cohort benchmark for that KPI. Single-study estimate, not pooled.
- **Recommendations:** editorial policy interpretation; burden values come from prevalence benchmarks; `null` = no measured local prevalence. No subjective evidence score.
- **“Full text not retrieved”:** automated pipeline result, not proof that the article is unavailable elsewhere.
- **Causality:** prevalence/association data are observational. Use “associated with / reported in / co-mentioned”, not “causes / drives / leads to”. The notice footer and chart subtitles state this.

---

## 7. Components & interaction

- **Buttons:** pill, 44 px min-height for primary actions; compact 38 px for utility/ref buttons; hover darkens/outlines; focus-visible 3 px navy outline with offset.
- **Badges:** pill, 12.5 px bold; semantic backgrounds from tokens; always with text.
- **Filters:** search inputs + selects, 44 px tall; accessible names set in `applyStaticI18n`; search debounced 180 ms; pagination resets on filter change; domain values are KPI IDs matching data fields (`kpi_id`/`primary_domain_id`).
- **Tables:** sticky header where scrollable; `scope` on headers; sortable headers are keyboard-operable (`Enter`/`Space`) and set `aria-sort`; CSV export exports the filtered, sorted, unpaginated set.
- **Reference drawer:** `role="dialog"`, `aria-modal="true"`, labelled by title; focus moves to close button; Tab/Shift+Tab trapped; Escape/backdrop closes; background `inert`; body scroll locked; focus returns to trigger; language switch re-renders content while open.
- **Empty states:** explicit “No items match this filter” message.
- **Tooltips:** D3 tooltip uses `--surface-dark`; ECharts tooltips use token colors and readable fonts.
- **Copy actions:** APA copy buttons and “copy citation” give brief feedback.
- **Landing shortcuts:** enter dashboard, actions, evidence landscape, forest plot.

---

## 8. Accessibility checklist

- Skip link to `#main-content`; landmarks `header`, `nav`, `main`, `footer`.
- Tabs follow WAI-ARIA APG: `tablist`/`tab`/`tabpanel`, `aria-selected`, `aria-controls`, roving `tabindex`, Arrow/Home/End keys; RTL arrows reversed.
- Subtabs use the same tablist wiring (`rec`, `lib`, `landscape`, `evidence`).
- `html[lang]` and `html[dir]` update on language switch; mixed-direction content wrapped in `dir="ltr"`/`<bdi>`.
- Focus-visible outlines; touch targets ≥ 38–44 px; no keyboard traps.
- Live region `#live-region` announces tab/language changes and filtered counts.
- ECharts `aria.enabled = true` through `setOpt`; D3 charts get `role="img"`/`aria-label`.
- Tables have headers and sortable `aria-sort`.
- `prefers-reduced-motion` disables transitions/animations.
- Color is never the sole carrier: tier labels, status badges, filled/hollow markers, and text legends accompany color.

---

## 9. Internationalization & attribution

- Default language: Persian (`fa`, RTL). Toggle to English (`en`, LTR); choice stored in `localStorage` (`pb.lang`).
- All visible copy is keyed in `i18n.js` + overrides in `i18n-additions.js`. New copy must be added to both languages.
- Institution attribution rule: the exact Persian phrase **مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران** must appear in:
  - landing top pill and “Prepared by” block,
  - header brand line,
  - footer,
  - page title/meta description,
  - Methods institution/citation cards,
  - Excel exports (summary/missing-fulltext workbook) and Markdown summary,
  - README/DESIGN/AGENTS docs.
- Implementation: `T("orgNameFull")`; in English mode it renders `Elderly Health Research Center, Tehran University of Medical Sciences · مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران` so the Persian name is never lost.
- Do not hardcode the institution string in new components; use the key or the Python constants `ORG_NAME_FA` / `ORG_NAME_EN` in `extraction/src/step3_synthesize.py`.

---

## 10. File map

| File | Responsibility |
|---|---|
| `dashboard/index.html` | Semantic shell, seven groups, sub-tabs, landing, drawer dialog, scripts |
| `dashboard/tokens.css` | Font faces + all design tokens |
| `dashboard/styles.css` | Legacy base styles (tokens removed; font names updated) |
| `dashboard/redesign.css` | 2026 design layer, layout, components, responsive/print, decision-first refinements |
| `dashboard/app.js` | Data binding, renderers, charts, state, tabs, filters, dialog, methods |
| `dashboard/i18n.js` | Base FA/EN dictionary and translations |
| `dashboard/i18n-additions.js` | Redesign overrides + new keys + corrected copy |
| `dashboard/recommendations.js` | 9 policy actions + deterministic Persian evidence/takeaway translators |
| `dashboard/data.js` | Generated embedded data (`window.POLICY_BRIEF_DATA`) |
| `dashboard/vendor/` | Self-hosted ECharts 5.5.1, D3 7.9.0, fonts |
| `extraction/src/step3_synthesize.py` | Synthesis, data contract, Excel/Markdown exports |
| `extraction/src/step4_build_dashboard.py` | Embeds JSON into `dashboard/data.js`; checks required assets |
| `extraction/scripts/verify_policy_brief.py` | Data + dashboard contract verification (see AGENTS.md) |

---

## 11. Known limitations

- Evidence tiers and KPI matching are automated heuristics; they can miss or misclassify studies.
- Prevalence benchmarks are single-study estimates from different outcomes/definitions; the dashboard explicitly avoids ranking them as burden.
- 21 of 68 records lack retrieved full text (19 abstract-only, 2 metadata-only). This is a retrieval limitation, not proof of unavailability. The round-3 legitimate-source check (2026-12-22) retrieved no new full text: 4 PMC records have 2027 release dates, 4 publisher-OA/free-to-read records were blocked by HTTP 403 here, and 13 are closed with no OA copy found. The Methods tab renders this snapshot.
- Recommendations and phasing are editorial judgement; the source studies are observational.
- `fulltext` means the pipeline retrieved and validated a PDF/XML. It is not an independent quality appraisal.
- Fonts and libraries are vendored; the dashboard has no runtime network dependency. Opening from `file://` works.

---

## 12. Verification

- `python extraction/scripts/verify_policy_brief.py` checks counts, denominators, tiers, workbook rows, missing-fulltext rows, banned copy and required institution attribution.
- Playwright desktop checks at 1440×900: all seven groups and sub-tabs render; canvases have non-zero size; no console errors; filters return rows; drawer focus trap/return; language switch updates `lang`/`dir` and chart labels; CSV exports contain filtered rows.
- Screenshots live in `screenshots/` (landing, overview, actions, landscape, evidence, library, methods, English mode).

## December 2026 policy edition

The bilingual landing page and overview link to separate Word briefs. The decorative eight-point star is an original geometric pattern inspired by [Kashan star tiles](https://www.metmuseum.org/art/collection/search/450427). Keep it outside data panels. The overview buttons expose single-study counts and open the reference drawer. The layout follows [dashboard accessibility and testing guidance](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-testing-dashboards-for-design-and-accessibility/).

Study denominators vary. For the featured benchmarks, `numerator` counts participants meeting the study definition and `denominator` counts participants analysed. Published ART-014 Table 1 confirms both counts. ART-011 uses Table 1. ART-063 reports 132 of 186 lacking immunity (71%). The ART-026 periodontitis estimate covers only the subgroup without diabetes. The Methods view explains the sample and subgroup distinction. Reviewed sample sizes override automated extraction in Step 3 and ambiguous sample totals are omitted.

## Finding review · 26 December 2026

Of 322 extracted rows, 23 were duplicate preprint rows. AI reviewers checked the remaining 299 against the available sources, corrected 168, kept 51 unchanged and excluded 80. The 219 retained rows include 194 full-text checks and 25 abstract-only checks. The forest plot contains 104 local estimates with usable confidence limits. Rounded CI endpoints do not determine the reported P value. Seven of the 43 cached study texts are preprints. The study register links to these versions.

[Review decisions](dashboard/downloads/finding_review.csv) preserve the original finding IDs. Step 3 applies [the reviewed snapshot](extraction/finding_review.json) before aggregation and stops on extraction drift. Reconcile new source rows before updating the snapshot. Steps 3 and 4 do not regenerate Word documents. Run `python extraction/scripts/build_word_briefs.py` afterwards and inspect both documents.
