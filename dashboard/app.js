/* Bilingual (FA/EN) Healthy Aging Policy Brief Dashboard — Apache ECharts 5 + D3.js v7 */
(function () {
  "use strict";

  const DATA = window.POLICY_BRIEF_DATA;
  const I18N = window.DASHBOARD_I18N;
  if (!DATA || !I18N) return;

  const S = DATA.summary;
  const SC = S.study_counts || {};
  const RC = S.record_counts || {};
  const FC = S.finding_counts || {};
  const SID = S.study_article_ids || {};
  const ARTICLE_MAP = new Map(DATA.articles.map((a) => [a.article_id, a]));
  const FINDING_MAP = new Map(DATA.quantitative_findings.map((f) => [f.finding_id, f]));
  const TAKEAWAY_MAP = new Map(DATA.policy_takeaways.map((t) => [t.takeaway_id, t]));
  const KPI_MAP = new Map(DATA.kpi_scorecard.map((k) => [k.id, k]));

  const cssVar = (name, fallback = "") => {
    try {
      return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
    } catch (e) {
      return fallback;
    }
  };
  const COL = {
    ink: cssVar("--ink"),
    inkSecondary: cssVar("--ink-secondary"),
    inkMuted: cssVar("--ink-muted"),
    bg: cssVar("--bg"),
    surface: cssVar("--surface"),
    white: cssVar("--white"),
    accent: cssVar("--accent"),
    accentStrong: cssVar("--accent-strong"),
    accentSoft: cssVar("--accent-soft"),
    accentLight: cssVar("--accent-light"),
    teal: cssVar("--teal"),
    tealStrong: cssVar("--teal-strong"),
    tealSoft: cssVar("--teal-soft"),
    tealLight: cssVar("--teal-light"),
    gold: cssVar("--gold"),
    goldSoft: cssVar("--gold-soft"),
    goldLight: cssVar("--gold-light"),
    plum: cssVar("--plum"),
    plumSoft: cssVar("--plum-soft"),
    navy: cssVar("--navy"),
    navySoft: cssVar("--navy-soft"),
    navy100: cssVar("--navy-100"),
    grey: cssVar("--grey"),
    greySoft: cssVar("--grey-soft"),
    null: cssVar("--c-null"),
    grid: cssVar("--c-grid"),
    border: cssVar("--border"),
    borderSoft: cssVar("--border-soft"),
    borderStrong: cssVar("--border-strong"),
    heat1: cssVar("--heat-1"),
    heat2: cssVar("--heat-2"),
    heat3: cssVar("--heat-3"),
    heat4: cssVar("--heat-4"),
    heat5: cssVar("--heat-5"),
    heat6: cssVar("--heat-6"),
    risk: cssVar("--risk"),
    protective: cssVar("--protective"),
    firoozeh: cssVar("--firoozeh"),
    firoozehLight: cssVar("--firoozeh-light"),
    lapis: cssVar("--lapis"),
    saffron: cssVar("--saffron"),
    wood: cssVar("--wood"),
  };

  let LANG = "fa"; // Default Persian (matching cover page)
  const PAGE_SIZE = 10;
  const GROUPS = {
    overview: [],
    actions: ["roadmap", "actions", "takeaways"],
    landscape: ["visuals", "epi", "network"],
    evidence: ["forest", "quant"],
    cohort: [],
    library: ["registry", "takeaways", "hygiene"],
    methods: [],
  };
  const ALIAS = {
    kpis: ["overview"],
    recs: ["actions"],
    visuals: ["landscape", "visuals"],
    epi: ["landscape", "epi"],
    network: ["landscape", "network"],
    forest: ["evidence", "forest"],
    quant: ["evidence", "quant"],
    evidence: ["evidence", "forest"],
    cohort: ["cohort"],
    birjand: ["cohort"],
    blas: ["cohort"],
    library: ["library", "registry"],
    methods: ["methods"],
  };
  const state = {
    group: "overview",
    sub: { actions: "roadmap", landscape: "visuals", evidence: "forest", library: "registry" },
    page: { quant: 1, library: 1, recTake: 1, libTake: 1 },
    sort: { quant: { key: "id", dir: "asc" }, library: { key: "id", dir: "asc" } },
    drawer: { ids: [], quotes: {}, title: "", lastFocus: null },
    renderSeq: 0,
    drawerCloseTimer: null,
    showNetworkKeywords: false,
  };
  let activeKpiCategory = "All";
  let activeRecPrio = "all";
  let lastFilteredQuant = [];
  let lastFilteredLib = [];
  let lastFilteredForest = [];
  let d3NetworkSim = null;
  const charts = {};

  const REF_ICON = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`;
  const PALETTE = [COL.navy, COL.accent, COL.teal, COL.gold, COL.plum, COL.grey, COL.accentStrong, COL.tealStrong, COL.navy100];
  const ICONS = window.POLICY_ICONS || {};
  const icon = (name, extraClass = "") => {
    const svg = ICONS[name];
    return svg ? `<span class="ui-icon ${extraClass}" aria-hidden="true">${svg}</span>` : "";
  };
  const KPI_ICONS = {
    sarcopenia_muscle: "dumbbell", frailty: "old", osteoporosis_bone: "bone", cognition_dementia: "brain",
    falls_mobility: "walk", depression_mental: "mood-sad", loneliness_social: "users-group",
    diabetes_metabolic: "droplet", hypertension_cvd: "heart-rate-monitor", nutrition_malnutrition: "salad",
    vitamin_d_anemia: "sun", oral_dental: "dental", ckd_pain_sleep: "stethoscope",
    immunization_polypharmacy: "vaccine",
  };
  const ACTION_ICONS = {
    rec_cognition: "brain", rec_tetanus: "vaccine", rec_sarcopenia: "dumbbell", rec_dep_malnut: "mood-sad",
    rec_ncd_oral: "heart-rate-monitor", rec_frailty_falls: "walk", rec_vitd_anemia: "sun",
    rec_osteoporosis_gap: "bone", rec_polypharmacy_gap: "pill",
  };

  const T = (key, vars = {}) => {
    let s = (I18N.ui[LANG] && I18N.ui[LANG][key]) || I18N.ui.en[key] || key;
    Object.entries(vars).forEach(([k, v]) => {
      s = s.replaceAll(`{${k}}`, v);
    });
    return s;
  };

  const kpiLabel = (k, field = "label") => {
    const id = typeof k === "string" ? k : k.id;
    const obj = I18N.kpi[id] && I18N.kpi[id][LANG];
    if (obj && obj[field]) return obj[field];
    const raw = KPI_MAP.get(id);
    if (!raw) return id;
    if (field === "focus") return raw.policy_focus;
    if (field === "cat") return raw.category;
    return raw[field] || raw.label;
  };

  const trCat = (c) => (I18N.categories[LANG] && I18N.categories[LANG][c]) || c;
  const trTier = (t) => (I18N.tiers[LANG] && I18N.tiers[LANG][t]) || t;
  const trPrev = (b) => (I18N.prevalence[LANG] && I18N.prevalence[LANG][b.id]) || b.label;
  const trDesign = (d) => (I18N.designs[LANG] && I18N.designs[LANG][d]) || d;
  const DESIGN_SHORT = {
    fa: {
      "Longitudinal / Cohort": "کوهورت", "Cross-Sectional": "مقطعی", "Observational / Other": "سایر",
      "Case-Control": "مورد-شاهدی", "Prediction / ML / Diagnostic": "ML/تشخیصی", "Study Protocol / Cohort Profile": "پروتکل",
      "Preprint (Research Square)": "پیش‌چاپ", "Randomized Trial / Intervention": "کارآزمایی",
      "Systematic Review / Meta-analysis": "مرور/فراتحلیل", "Validation / Psychometric": "اعتبارسنجی", "Qualitative / Mixed Methods": "کیفی",
    },
    en: {
      "Longitudinal / Cohort": "Cohort", "Cross-Sectional": "Cross-sectional", "Observational / Other": "Other",
      "Case-Control": "Case-control", "Prediction / ML / Diagnostic": "ML/Diagnostic", "Study Protocol / Cohort Profile": "Protocol",
      "Preprint (Research Square)": "Preprint", "Randomized Trial / Intervention": "Trial", "Systematic Review / Meta-analysis": "Review",
      "Validation / Psychometric": "Validation", "Qualitative / Mixed Methods": "Qualitative",
    },
  };
  const trDesignShort = (d) => (DESIGN_SHORT[LANG] && DESIGN_SHORT[LANG][d]) || trDesign(d);
  const trExt = (st) => (I18N.extStatus[LANG] && I18N.extStatus[LANG][st]) || st;
  const fontFam = () => cssVar("--font-sans") || (LANG === "fa" ? "IRANSans, sans-serif" : "Plus Jakarta Sans, sans-serif");
  const EXTRA = I18N.extra || {};

  // Persian numeral converter (applied ONLY to UI metrics & chart labels, never DOIs/URLs/English quotes)
  const FA_DIGITS = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
  function faNum(val) {
    const s = String(val ?? "");
    if (LANG !== "fa") return s;
    return s
      .replace(/[0-9]/g, (d) => FA_DIGITS[Number(d)])
      .replace(/\./g, "٫")
      .replace(/,/g, "٬")
      .replace(/%/g, "٪");
  }
  function fmtInt(n) {
    if (n == null || n === "" || Number.isNaN(Number(n))) return "—";
    return faNum(Number(n).toLocaleString("en-US"));
  }
  function fmtPctText(txt) {
    if (!txt) return "—";
    return faNum(txt);
  }
  function fmtYear(y) {
    if (!y) return LANG === "fa" ? "نامشخص" : "n.d.";
    return LANG === "fa" ? String(y).replace(/[0-9]/g, (d) => FA_DIGITS[Number(d)]) : String(y);
  }
  function fmtSpan(span) {
    if (!span) return "—";
    return LANG === "fa" ? String(span).replace(/[0-9]/g, (d) => FA_DIGITS[Number(d)]) : String(span);
  }
  function fmtDate(iso) {
    const d = new Date(iso || "");
    if (Number.isNaN(d.getTime())) return "";
    try {
      return new Intl.DateTimeFormat(LANG === "fa" ? "fa-IR-u-ca-persian" : "en-GB", {
        year: "numeric", month: "long", day: "numeric",
      }).format(d);
    } catch (e) {
      return d.toISOString().slice(0, 10);
    }
  }
  function fmtPctNum(n) {
    const v = Number(n);
    if (!Number.isFinite(v)) return "—";
    return faNum(`${v.toFixed(1)}%`);
  }

  function decodeEntities(str) {
    const t = document.createElement("textarea");
    t.innerHTML = String(str ?? "");
    return t.value;
  }

  function esc(str) {
    return decodeEntities(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function statusBadge(art) {
    if (art.is_fulltext) {
      return `<span class="badge badge-ft">${esc(T("badgeFT"))} · ${esc(art.extraction_status.replace("FULLTEXT_", ""))}</span>`;
    }
    if (art.extraction_status === "ABSTRACT_ONLY") {
      return `<span class="badge badge-abs">${esc(T("badgeAbs"))}</span>`;
    }
    return `<span class="badge badge-meta">${esc(T("badgeMeta"))}</span>`;
  }

  function sourceLinksHtml(art) {
    const p = [];
    if (art.cached_preprint) p.push(`<a class="link-pill" href="https://doi.org/${esc(art.cached_preprint)}" target="_blank" rel="noopener">${esc(T("cachedVersion"))} ↗</a>`);
    if (art.doi_url) p.push(`<a class="link-pill" href="${esc(art.doi_url)}" target="_blank" rel="noopener">DOI ↗</a>`);
    if (art.pubmed_url) p.push(`<a class="link-pill" href="${esc(art.pubmed_url)}" target="_blank" rel="noopener">PubMed ↗</a>`);
    if (art.pmc_url) p.push(`<a class="link-pill" href="${esc(art.pmc_url)}" target="_blank" rel="noopener">PMC ↗</a>`);
    if (art.openalex_url) p.push(`<a class="link-pill" href="${esc(art.openalex_url)}" target="_blank" rel="noopener">OpenAlex ↗</a>`);
    if (art.europepmc_url) p.push(`<a class="link-pill" href="${esc(art.europepmc_url)}" target="_blank" rel="noopener">EPMC ↗</a>`);
    return p.join("");
  }

  function downloadCsv(filename, headers, rows) {
    const cell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const csv = [headers.map(cell).join(","), ...rows.map((r) => r.map(cell).join(","))].join("\r\n");
    const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function disposeChart(id) {
    if (charts[id]) {
      charts[id].dispose();
      delete charts[id];
    }
  }

  function initChart(id) {
    const el = document.getElementById(id);
    if (!el) return null;
    if (typeof echarts === "undefined") {
      el.innerHTML = `<div class="chart-fallback">${esc(T("chartUnavailable"))}</div>`;
      return null;
    }
    if (el.closest("[hidden]") || el.clientWidth === 0) return null;
    let c = charts[id];
    if (c && (typeof c.isDisposed === "function" && c.isDisposed() || c.getDom() !== el)) {
      try { c.dispose(); } catch (e) {}
      delete charts[id];
      c = null;
    }
    if (!c) {
      el.innerHTML = "";
      c = echarts.init(el, null, { renderer: "svg" });
      charts[id] = c;
    }
    return c;
  }

  function setOpt(c, option) {
    if (!c || !option) return;
    option.aria = Object.assign({ enabled: true }, option.aria);
    option.textStyle = Object.assign({ fontFamily: fontFam(), fontSize: 13 }, option.textStyle);
    if (option.tooltip && typeof option.tooltip === "object") option.tooltip.confine = true;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) option.animation = false;
    c.setOption(option, true);
  }

  function disposeInactive() {
    Object.keys(charts).forEach((id) => {
      const el = document.getElementById(id);
      if (!el || el.closest("[hidden]")) disposeChart(id);
    });
    const net = document.getElementById("d3-network");
    if (net && net.closest("[hidden]") && d3NetworkSim) {
      d3NetworkSim.stop();
      d3NetworkSim = null;
    }
  }

  function resizeVisible() {
    Object.entries(charts).forEach(([id, c]) => {
      const el = document.getElementById(id);
      if (c && el && !el.closest("[hidden]")) {
        try { c.resize(); } catch (e) {}
      }
    });
  }

  /* ================= REFERENCE DRAWER ================= */
  const drawer = document.getElementById("ref-drawer");
  const backdrop = document.getElementById("drawer-backdrop");
  const drawerBody = document.getElementById("drawer-body");
  const drawerTitleEl = document.getElementById("drawer-title");
  const drawerSubEl = document.getElementById("drawer-sub");
  const drawerSearchEl = document.getElementById("drawer-search");
  const drawerFilterEl = document.getElementById("drawer-filter");
  const appMain = document.getElementById("main-content");
  const appHeader = document.getElementById("app-header");
  const appFooter = document.querySelector(".footer");

  function setBackgroundInert(on) {
    [appMain, appHeader, appFooter].forEach((el) => {
      if (!el) return;
      if ("inert" in el) el.inert = on;
      else if (on) el.setAttribute("aria-hidden", "true");
      else el.removeAttribute("aria-hidden");
    });
  }

  function openRefDrawer(title, articleIds, opts = {}) {
    if (drawer.hidden) state.drawer.lastFocus = document.activeElement;
    state.drawer.ids = Array.from(new Set((articleIds || []).filter((id) => ARTICLE_MAP.has(id))));
    state.drawer.quotes = opts.quotes || {};
    state.drawer.title = title;
    drawerTitleEl.textContent = title;
    drawerSearchEl.value = "";
    drawerFilterEl.value = "all";
    renderDrawerItems();
    if (state.drawerCloseTimer) { clearTimeout(state.drawerCloseTimer); state.drawerCloseTimer = null; }
    drawer.hidden = false;
    backdrop.hidden = false;
    drawer.setAttribute("aria-hidden", "false");
    document.body.classList.add("scroll-lock");
    setBackgroundInert(true);
    requestAnimationFrame(() => {
      drawer.classList.add("open");
      backdrop.classList.add("open");
    });
    setTimeout(() => {
      const closeBtn = document.getElementById("drawer-close");
      if (closeBtn) closeBtn.focus();
    }, 30);
    announce(title);
  }

  function closeRefDrawer() {
    if (drawer.hidden) return;
    backdrop.classList.remove("open");
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
    document.body.classList.remove("scroll-lock");
    setBackgroundInert(false);
    const delay = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 220;
    state.drawerCloseTimer = setTimeout(() => {
      if (!drawer.classList.contains("open")) {
        drawer.hidden = true;
        backdrop.hidden = true;
      }
    }, delay);
    const lf = state.drawer.lastFocus;
    if (lf && typeof lf.focus === "function") setTimeout(() => { try { lf.focus(); } catch (e) {} }, 20);
  }

  function getFilteredDrawerArticles() {
    const q = drawerSearchEl.value.trim().toLowerCase();
    const flt = drawerFilterEl.value;
    return state.drawer.ids
      .map((id) => ARTICLE_MAP.get(id))
      .filter((a) => {
        if (!a) return false;
        if (flt === "ft" && !a.is_fulltext) return false;
        if (flt === "abs" && a.is_fulltext) return false;
        if (!q) return true;
        return `${a.article_id} ${a.doi} ${a.title} ${a.journal} ${a.first_author} ${a.year} ${a.apa_citation}`.toLowerCase().includes(q);
      });
  }

  function renderDrawerItems() {
    const items = getFilteredDrawerArticles();
    const ftCount = items.filter((a) => a.is_fulltext).length;
    drawerSubEl.textContent = `${fmtInt(items.length)}/${fmtInt(state.drawer.ids.length)} · ${fmtInt(ftCount)} ${T("badgeFT")} · ${fmtInt(items.length - ftCount)} ${T("badgeAbs")}/${T("badgeMeta")}`;
    if (!items.length) {
      drawerBody.innerHTML = `<div class="empty-state">${esc(T("drawerEmpty"))}</div>`;
      return;
    }
    drawerBody.innerHTML = items
      .map((a) => {
        const quote = state.drawer.quotes[a.article_id];
        const reviewed = DATA.quantitative_findings.find(f => f.article_id === a.article_id && f.evidence_quote === quote);
        const quoteHtml = quote
          ? `<div class="ref-highlight-quote">
               ${reviewed ? `<p dir="ltr" lang="en">${esc(reviewed.review_note)}</p>` : ""}
               <div dir="ltr" style="text-align:left;"><strong>${esc(T("drawerVerbatim"))}</strong> ${esc(decodeEntities(quote))}</div>
             </div>`
          : "";
        const absSnippet = a.abstract ? esc(a.abstract.slice(0, 420)) + (a.abstract.length > 420 ? "…" : "") : `<em>${esc(T("drawerNoAbs"))}</em>`;
        const absFa = a.abstract && window.translateEvidenceFa ? window.translateEvidenceFa(a.abstract.slice(0, 500)) : "";
        return `
        <div class="ref-item">
          <div class="ref-item-head">
            <div style="display:flex; gap:5px; flex-wrap:wrap; align-items:center;">
              <span class="badge badge-navy mono">${esc(a.article_id)}</span>
              ${statusBadge(a)}
              ${a.is_duplicate_study ? `<span class="badge badge-dup">${esc(T("badgeDup"))} ${esc(a.duplicate_of)}</span>` : ""}
              <span class="badge badge-meta mono">${esc(a.year || "n.d.")}</span>
              <span class="badge badge-meta mono">${a.cited_by_count} cit.</span>
            </div>
            <button class="btn" style="padding:3px 9px; font-size:10.5px;" data-copy-cit="${esc(a.article_id)}">${esc(T("drawerCopySingle"))}</button>
          </div>
          <div class="ref-item-title" dir="ltr" style="text-align:left;">${esc(a.title)}</div>
          <div style="font-size:11.5px; color:var(--ink-muted); margin-bottom:4px;">
            <strong dir="ltr">${esc(a.journal)}</strong> · ${esc(trDesign(a.study_design))} · ${esc(kpiLabel(a.primary_domain_id, "short"))}
            ${a.sample_size ? ` · <span class="mono">n=${a.sample_size.toLocaleString()}</span>` : ""}
          </div>
          ${quoteHtml}
          <div class="ref-citation">${esc(a.apa_citation)}</div>
          <div style="margin-top:6px;">${sourceLinksHtml(a)}</div>
          <details style="margin-top:8px;">
            <summary style="cursor:pointer; font-size:11.5px; color:var(--navy); font-weight:600;">${esc(T("drawerShowAbs"))}</summary>
            ${absFa ? `<div class="ev-fa-box" style="margin-top:6px;"><strong>${LANG === "fa" ? "چکیده موضوعی فارسی" : "Persian topic summary"}:</strong> ${esc(absFa)}</div>` : ""}
            <div class="ref-abstract">${absSnippet}</div>
          </details>
        </div>`;
      })
      .join("");
    drawerBody.querySelectorAll("[data-copy-cit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const a = ARTICLE_MAP.get(btn.getAttribute("data-copy-cit"));
        if (!a) return;
        navigator.clipboard?.writeText(a.apa_citation);
        btn.textContent = "✓";
        setTimeout(() => (btn.textContent = T("drawerCopySingle")), 1200);
      });
    });
  }

  function resolveRefAction(action) {
    switch (action) {
      case "all": return { title: `${T("allRefsBtn")} — ${T("recordLabel")} (${RC.total})`, ids: S.all_article_ids };
      case "unique": return { title: `${T("heroStudies")} (${SC.total})`, ids: S.unique_article_ids };
      case "fulltext": return { title: `${T("heroFT")} (${SC.fulltext}/${SC.total})`, ids: SID.fulltext || [] };
      case "abstract": return { title: `${T("badgeAbs")} (${SC.abstract_only})`, ids: SID.abstract_only || [] };
      case "metadata": return { title: `${T("badgeMeta")} (${SC.metadata_only})`, ids: SID.metadata_only || [] };
      case "oa": return { title: `Open Access (${SC.oa}/${SC.total})`, ids: SID.oa || [] };
      case "pmid": return { title: `PubMed (${SC.pmid}/${SC.total})`, ids: SID.pmid || [] };
      case "pmcid": return { title: `PMC (${SC.pmc}/${SC.total})`, ids: SID.pmc || [] };
      case "cited": return { title: `${T("statCit")} (${(SID.cited || []).length})`, ids: SID.cited || [] };
      case "quant": return { title: `${T("tabEvidence")} (${S.quant_article_ids.length})`, ids: S.quant_article_ids };
      case "forest": return { title: `${T("tabForest")} (${S.forest_article_ids.length})`, ids: S.forest_article_ids };
      case "takeaways": return { title: `${T("takeawaysTitle")} (${S.takeaway_article_ids.length})`, ids: S.takeaway_article_ids };
      default: return { title: T("allRefsBtn"), ids: S.unique_article_ids };
    }
  }

  /* ================= STATIC I18N & SELECTS ================= */
  const DEFERRED_I18N = new Set([
    "brandSub", "heroDesc", "gapBody", "quadSub", "radarTitle", "radarSub",
    "tierFunnelTitle", "tierFunnelSub", "timelineSub", "extDonutTitle", "extDonutSub",
    "designsSub", "dbTitle", "journalsSub", "metricsChartTitle", "metricsChartSub",
  ]);

  function applyStaticI18n() {
    document.documentElement.lang = LANG;
    document.documentElement.dir = LANG === "fa" ? "rtl" : "ltr";
    document.title = T("pageTitle");
    const metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) metaDesc.setAttribute("content", `${T("pageTitle")} — ${T("orgNameFull")}`);

    document.querySelectorAll("[data-set-lang]").forEach((b) => {
      b.classList.toggle("active", b.dataset.setLang === LANG);
      b.setAttribute("aria-pressed", b.dataset.setLang === LANG ? "true" : "false");
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      if (DEFERRED_I18N.has(el.dataset.i18n)) return;
      el.textContent = T(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-alt]").forEach((el) => {
      el.setAttribute("alt", T(el.dataset.i18nAlt));
    });

    document.getElementById("corpus-subtitle").textContent = T("brandSub", {
      unique: fmtInt(SC.total),
      total: fmtInt(RC.total),
      dups: fmtInt(S.preprint_dup_count),
      ft: fmtInt(SC.fulltext),
      ftpct: faNum(String(S.study_fulltext_pct)),
      prev: fmtInt(DATA.prevalence_benchmarks.length),
      ci: fmtInt(S.forest_plot_count),
    });
    document.getElementById("hdr-ref-count").textContent = fmtInt(SC.total);

    const dateText = fmtDate(DATA.generated_at);
    const landingDate = document.getElementById("landing-date");
    if (landingDate) landingDate.textContent = LANG === "fa" ? `تولید: ${dateText}` : `Generated ${dateText}`;
    const footerRight = document.getElementById("footer-right");
    if (footerRight) footerRight.textContent = `${T("orgNameFull")} · ${dateText}`;

    // Placeholders and accessible names
    const setPlaceholder = (id, key) => { const el = document.getElementById(id); if (el) el.placeholder = T(key); };
    const setAria = (id, key) => { const el = document.getElementById(id); if (el) el.setAttribute("aria-label", T(key)); };
    setPlaceholder("drawer-search", "drawerFilterPh");
    setPlaceholder("q-search", "searchQuantPh");
    setPlaceholder("t-search", "searchTakeawayPh");
    setPlaceholder("l-search", "searchLibPh");
    setPlaceholder("r-search", "searchTakeawayPh");
    setAria("drawer-search", "searchLabel");
    setAria("q-search", "searchLabel");
    setAria("t-search", "searchLabel");
    setAria("l-search", "searchLabel");
    setAria("r-search", "searchLabel");
    setAria("f-kpi", "filterKpi");
    setAria("f-metric", "filterMetric");
    setAria("f-level", "filterLevel");
    setAria("f-limit", "filterLimit");
    setAria("q-domain", "filterKpi");
    setAria("q-metric", "filterMetric");
    setAria("q-origin", "filterOrigin");
    setAria("q-level", "filterLevel");
    setAria("t-domain", "filterKpi");
    setAria("t-level", "filterLevel");
    setAria("r-domain", "filterKpi");
    setAria("r-level", "filterLevel");
    setAria("l-domain", "filterKpi");
    setAria("l-status", "filterStatus");
    setAria("l-sort", "sortBy");
    setAria("drawer-filter", "filterStatus");
    setAria("drawer-close", "closeDialog");
    const copyApa = document.getElementById("drawer-copy-apa");
    if (copyApa) copyApa.textContent = T("drawerCopyApa");

    // Bilingual sub-tab labels
    const isFa = LANG === "fa";
    const subLabels = {
      "st-rec-roadmap": isFa ? "نقشه راه و نمودارها" : "Roadmap & Charts",
      "st-rec-actions": isFa ? "۹ اقدام اولویت‌دار (دو زبانه)" : "9 Priority Actions (Bilingual)",
      "st-rec-takeaways": isFa ? "توصیه‌های مستخرج از مقالات" : "Article Takeaways",
      "st-lib-registry": isFa ? "فهرست کامل مقالات" : "Articles Registry",
      "st-lib-takeaways": isFa ? "توصیه‌های مستخرج از مقالات" : "Article Takeaways",
      "st-lib-hygiene": isFa ? "گزارش پالایش داده و تکراری‌ها" : "Data Hygiene Log",
    };
    Object.entries(subLabels).forEach(([id, txt]) => {
      const el = document.getElementById(id);
      if (el) el.textContent = txt;
    });

    // Populate filter selects preserving values
    const fillSelect = (id, opts) => {
      const el = document.getElementById(id);
      if (!el) return;
      const prev = el.value;
      el.innerHTML = opts.map(([v, lbl]) => `<option value="${esc(v)}">${esc(lbl)}</option>`).join("");
      if (opts.some(([v]) => v === prev)) el.value = prev;
    };

    fillSelect("drawer-filter", [["all", T("drawerAll")], ["ft", T("ftOnly")], ["abs", T("absOnly")]]);
    const kpiOpts = [["", T("allKpis")], ...DATA.kpi_scorecard.filter((k) => k.evidence_tier !== "Evidence Gap").map((k) => [k.id, kpiLabel(k.id, "short")])];

    fillSelect("f-kpi", kpiOpts);
    const metricShort = {
      "Adjusted OR (aOR)": "aOR", "Hazard Ratio (HR/aHR)": "HR / aHR", "Odds Ratio (OR)": "OR",
      "Risk/Rate Ratio (RR/PR)": "RR / PR",
    };
    const forestMetrics = Array.from(new Set(DATA.forest_plot_data.map((f) => f.metric_type)));
    fillSelect("f-metric", [["", T("allMetrics")], ...forestMetrics.map((m) => [m, metricShort[m] || m])]);
    fillSelect("f-level", [["", T("allLevels")], ["FULL_TEXT", T("ftOnly")], ["ABSTRACT", T("absOnly")]]);
    fillSelect("f-limit", [["22", T("top22")], ["40", T("top40")], [String(DATA.forest_plot_data.length), T("showAll")]]);

    fillSelect("q-domain", kpiOpts);
    fillSelect("q-metric", [["", T("allMetrics")], ...DATA.metric_stats.map((m) => [m.metric_type, `${m.metric_type} (${fmtInt(m.findings_count)})`])]);
    fillSelect("q-origin", [["", T("allOrigins")], ["LOCAL_COHORT", T("localOnly")], ["LITERATURE_CONTEXT", T("ctxOnly")]]);
    fillSelect("q-level", [["", T("allLevels")], ["FULL_TEXT", T("ftOnly")], ["ABSTRACT", T("absOnly")]]);

    fillSelect("t-domain", kpiOpts);
    fillSelect("t-level", [["", T("allLevels")], ["FULL_TEXT", T("ftOnly")], ["ABSTRACT", T("absOnly")]]);
    fillSelect("r-domain", kpiOpts);
    fillSelect("r-level", [["", T("allLevels")], ["FULL_TEXT", T("ftOnly")], ["ABSTRACT", T("absOnly")]]);

    fillSelect("l-domain", kpiOpts);
    fillSelect("l-status", [["", T("allStatuses")], ["FULLTEXT", T("ftOnly")], ["ABSTRACT_ONLY", T("absOnly")], ["METADATA_ONLY", trExt("METADATA_ONLY")], ["UNIQUE_ONLY", T("uniqueOnly")]]);
    fillSelect("l-sort", [["id", T("sortId")], ["citations", T("sortCit")], ["year_desc", T("sortYear")], ["findings", T("sortFindings")], ["sample", T("sortSample")]]);
  }

  /* ================= LANDING COVER ================= */
  function renderLandingStats() {
    const stats = [
      { num: fmtInt(SC.total), lbl: T("landingStatStudies"), icon: "users-group" },
      { num: `${fmtInt(SC.fulltext)} / ${fmtInt(SC.total)}`, lbl: `${T("landingStatFT")} · ${fmtPctNum(S.study_fulltext_pct)}`, icon: "file-text" },
      { num: fmtInt(DATA.prevalence_benchmarks.length), lbl: T("landingStatPrev"), icon: "chart-bar" },
      { num: fmtInt(S.forest_plot_count), lbl: T("landingStatCI"), icon: "presentation-analytics" },
      { num: fmtInt(FC.reviewed), lbl: T("statReviewed"), icon: "clipboard-list" },
    ];
    document.getElementById("landing-stats").innerHTML = stats
      .map((x) => `<div class="lstat-card"><div class="lstat-icon">${icon(x.icon)}</div><div class="lstat-num" dir="ltr">${esc(x.num)}</div><div class="lstat-lbl">${esc(x.lbl)}</div></div>`)
      .join("");
  }

  /* ================= TAB 1: ELDERLY KPI SCORECARD ================= */
  function renderExecutiveBrief() {
    const bh = EXTRA.briefHeading && EXTRA.briefHeading[LANG];
    if (bh) {
      document.getElementById("brief-heading-title").textContent = bh.title;
      document.getElementById("brief-heading-sub").textContent = bh.sub;
    }
    const cards = (EXTRA.executiveCards && EXTRA.executiveCards[LANG]) || [];
    const el = document.getElementById("exec-brief-grid");
    el.innerHTML = cards
      .map(
        (c, idx) => `
        <div class="brief-card" style="--bc:${esc(c.color)};">
          <div class="brief-head">
            <span class="brief-stat-chip">${esc(c.stat)}</span>
            <button class="ref-btn" data-brief-idx="${idx}">${REF_ICON} ${esc(T("refsBtn"))} (${fmtInt(c.ids.length)})</button>
          </div>
          <h3 class="brief-title">${esc(c.title)}</h3>
          <p class="brief-meaning">${esc(c.meaning)}</p>
          <div class="brief-action-row">
            <span><strong>${LANG === "fa" ? "پیشنهاد اجرایی:" : "Recommended Action:"}</strong> ${esc(c.action)}</span>
          </div>
        </div>`
      )
      .join("");
    el.querySelectorAll("[data-brief-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const c = cards[Number(btn.dataset.briefIdx)];
        if (c) openRefDrawer(`${c.title}`, c.ids);
      });
    });
  }

  function renderNotice() {
    const el = document.getElementById("notice-list");
    if (!el) return;
    const isFa = LANG === "fa";
    const gap = DATA.kpi_scorecard.find((k) => k.evidence_tier === "Evidence Gap") || DATA.kpi_scorecard.find((k) => k.evidence_tier === "Limited");
    const topPrev = DATA.prevalence_benchmarks[0];
    const imm = (window.POLICY_RECOMMENDATIONS || []).filter((r) => r.priority === "immediate");
    const items = [];
    if (gap) items.push({
      title: T("noticeGapTitle", { kpi: kpiLabel(gap.id, "short") }),
      body: T("noticeGapBody", { n: fmtInt(gap.unique_studies_dedicated) }),
      btn: T("noticeGapBtn"),
      act: () => activateTab("landscape", "visuals"),
    });
    if (topPrev) items.push({
      title: T("noticePrevTitle", { label: trPrev(topPrev), value: fmtPctText(topPrev.value_text) }),
      body: T("noticePrevBody", { id: topPrev.article_id }),
      btn: T("noticePrevBtn"),
      act: () => openRefDrawer(`${trPrev(topPrev)}: ${fmtPctText(topPrev.value_text)}`, [topPrev.article_id], { quotes: { [topPrev.article_id]: topPrev.evidence_quote } }),
    });
    if (imm.length) items.push({
      title: T("noticeActionTitle", { n: fmtInt(imm.length) }),
      body: T("noticeActionBody"),
      btn: T("noticeActionBtn"),
      act: () => activateTab("actions", "roadmap"),
    });
    const noticeIcons = ["alert-triangle", "activity", "heart-handshake"];
    el.innerHTML = items.map((it, i) => `<li class="notice-item"><div class="notice-mark"><span class="notice-icon">${icon(noticeIcons[i] || "sparkles")}</span><span class="notice-num">${esc(isFa ? faNum(String(i + 1).padStart(2, "0")) : String(i + 1).padStart(2, "0"))}</span></div><div class="notice-content"><h3>${esc(it.title)}</h3><p>${esc(it.body)}</p><button class="btn-link notice-btn" type="button" data-notice="${i}">${esc(it.btn)} →</button></div></li>`).join("");
    el.querySelectorAll("[data-notice]").forEach((b) => b.addEventListener("click", () => {
      const it = items[Number(b.dataset.notice)];
      if (it && it.act) it.act();
    }));
  }

  const topics = [
    { key: "focusMind", icon: "brain", measures: ["cognitive_impairment_mmse", "cognitive_impairment_6cit"] },
    { key: "focusDm", icon: "droplet", measures: ["t2dm_wave1"] },
    { key: "focusTd", icon: "vaccine", measures: ["tetanus_nonimmune"] },
  ];
  let selectedTopic = topics[0];

  function renderStudyFocus() {
    const controls = document.getElementById("brief-sources");
    const detail = document.getElementById("focus-detail");
    function show(topic) {
      selectedTopic = topic;
      Array.from(controls.children).forEach((button, i) => button.setAttribute("aria-pressed", topics[i] === topic));
      const measures = topic.measures.map(id => DATA.prevalence_benchmarks.find(b => b.id === id));
      const first = measures[0];
      const article = ARTICLE_MAP.get(first.article_id);
      const title = T(topic.key + "Title");
      detail.innerHTML = `
        <div class="study-reading">
          <h3>${esc(title)}</h3>
          <p>${esc(T(topic.key + "Note"))}</p>
          <button class="source-anchor" type="button">${icon("book-2")}${esc(T("focusRef"))}
            <bdi dir="ltr">${esc(first.article_id)}</bdi> · ${esc(T(first.source_level === "FULL_TEXT" ? "badgeFT" : "sourceAbstract"))}
          </button>
        </div>
        <div class="study-plot">
          ${measures.map(b => `
            <div class="measure">
              <div class="measure-caption"><span>${esc(trPrev(b))}</span>
                <bdi dir="ltr">${fmtInt(b.numerator)} / ${fmtInt(b.denominator)}</bdi>
                <strong dir="ltr">${faNum(b.value_pct + "%")}</strong>
              </div>
              <div class="measure-track" aria-hidden="true"><div style="width:${b.value_pct}%"></div></div>
            </div>`).join("")}
          <div class="measure-axis" aria-hidden="true"><span>${faNum("0%")}</span><span>${faNum("50%")}</span><span>${faNum("100%")}</span></div>
          <div class="measure-credit"><bdi dir="ltr">${esc(article.first_author)} · ${esc(article.year)}</bdi>
            <a dir="ltr" href="${esc(article.doi_url)}" target="_blank" rel="noopener">${esc(article.doi)} ↗</a></div>
        </div>`;
      detail.querySelector("button").onclick = () => openRefDrawer(title, [first.article_id], {
        quotes: { [first.article_id]: first.evidence_quote },
      });
    }
    controls.replaceChildren();
    for (const topic of topics) {
      const button = document.createElement("button");
      button.type = "button";
      button.setAttribute("aria-controls", "focus-detail");
      button.innerHTML = icon(topic.icon) + esc(T(topic.key));
      button.onclick = () => show(topic);
      controls.append(button);
    }
    show(selectedTopic);
  }

  function renderKpisTab() {
    document.getElementById("hero-headline").textContent = T("heroTitle");
    document.getElementById("hero-description").innerHTML = T("heroDesc", {
      unique: `<strong>${fmtInt(SC.total)}</strong>`,
      total: `<strong>${fmtInt(RC.total)}</strong>`,
      span: fmtSpan(S.year_span),
      ft: `<strong>${fmtInt(SC.fulltext)}</strong>`,
      ftpct: `<strong>${fmtPctNum(S.study_fulltext_pct)}</strong>`,
      abs: `<strong>${fmtInt(SC.abstract_only)}</strong>`,
      meta: `<strong>${fmtInt(SC.metadata_only)}</strong>`,
    });

    renderStudyFocus();

    const hStats = [
      { num: fmtInt(SC.total), lbl: `${T("heroStudies")} · ${fmtInt(RC.total)} ${T("recordLabel")}`, act: "unique" },
      { num: `${fmtInt(SC.fulltext)} / ${fmtInt(SC.total)}`, lbl: `${fmtPctNum(S.study_fulltext_pct)} ${T("heroFT")}`, act: "fulltext" },
      { num: fmtInt(DATA.prevalence_benchmarks.length), lbl: T("heroPrev"), act: "prev" },
      { num: fmtInt(S.forest_plot_count), lbl: T("heroCI"), act: "forest" },
    ];
    const hEl = document.getElementById("hero-highlights");
    hEl.innerHTML = hStats
      .map((x) => `<button type="button" class="hero-stat" data-hact="${x.act}"><div class="hero-stat-num" dir="ltr">${esc(x.num)}</div><div class="hero-stat-lbl">${esc(x.lbl)}</div></button>`)
      .join("");
    hEl.querySelectorAll("[data-hact]").forEach((el) => {
      el.addEventListener("click", () => {
        const act = el.dataset.hact;
        if (act === "prev") {
          const ids = Array.from(new Set(DATA.prevalence_benchmarks.map((b) => b.article_id)));
          const q = {};
          DATA.prevalence_benchmarks.forEach((b) => { if (!q[b.article_id]) q[b.article_id] = b.evidence_quote; });
          openRefDrawer(T("prevChartTitle"), ids, { quotes: q });
        } else {
          const r = resolveRefAction(act);
          openRefDrawer(r.title, r.ids);
        }
      });
    });

    renderNotice();
    renderExecutiveBrief();

    // Prevalence Bar Chart (with Persian digits in fa mode!)
    const sources = document.getElementById("estimate-sources");
    sources.replaceChildren(...DATA.prevalence_benchmarks.map((b) => {
      const button = document.createElement("button");
      button.type = "button";
      button.innerHTML = `<span>${esc(trPrev(b))}</span><strong>${esc(fmtPctText(b.value_text))}</strong><bdi dir="ltr">${esc(b.article_id)}</bdi>`;
      button.onclick = () => openRefDrawer(trPrev(b), [b.article_id], { quotes: { [b.article_id]: b.evidence_quote } });
      return button;
    }));
    const c = initChart("chart-prevalence");
    const items = [...DATA.prevalence_benchmarks].reverse();
    if (c) {
      setOpt(c, {
        textStyle: { fontFamily: fontFam() },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow" },
          formatter: (params) => {
            const b = items[params[0].dataIndex];
            return `<b>${esc(trPrev(b))}</b><br/><b>${esc(fmtPctText(b.value_text))}</b> · <span dir="ltr">${esc(b.article_id)}</span> (${b.source_level === "FULL_TEXT" ? T("badgeFT") : T("badgeAbs")})`;
          },
        },
        grid: { left: LANG === "fa" ? 105 : 225, right: LANG === "fa" ? 238 : 115, top: 14, bottom: 32 },
        xAxis: { type: "value", max: 100, inverse: LANG === "fa", axisLabel: { formatter: (v) => faNum(`${v}%`), fontFamily: LANG === "fa" ? "IRANSans" : "JetBrains Mono", fontSize: 11 }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: items.map((b) => trPrev(b)), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: COL.ink, fontSize: 11.5, fontWeight: 600 } },
        series: [{
          type: "bar",
          barWidth: 16,
          data: items.map((b) => ({ value: b.value_pct, itemStyle: { color: b.color, borderRadius: LANG === "fa" ? [6, 0, 0, 6] : [0, 6, 6, 0], opacity: b.source_level === "FULL_TEXT" ? 0.94 : 0.72 } })),
          label: { show: true, position: LANG === "fa" ? "left" : "right", formatter: (p) => `${fmtPctText(items[p.dataIndex].value_text)}  [${items[p.dataIndex].article_id}]`, fontSize: 10.5, fontFamily: LANG === "fa" ? "IRANSans" : "JetBrains Mono", color: COL.inkSecondary },
        }],
      });
      c.on("click", (p) => {
        const b = items[p.dataIndex];
        if (b) openRefDrawer(`${trPrev(b)}: ${fmtPctText(b.value_text)}`, [b.article_id], { quotes: { [b.article_id]: b.evidence_quote } });
      });
    }

    // Category Pills & Cards
    const cats = ["All", ...Array.from(new Set(DATA.kpi_scorecard.map((k) => k.category)))];
    const bar = document.getElementById("kpi-cat-pills");
    bar.innerHTML = cats.map((cat) => `<button class="cat-pill ${cat === activeKpiCategory ? "active" : ""}" data-cat="${esc(cat)}">${esc(trCat(cat))}</button>`).join("");
    bar.querySelectorAll(".cat-pill").forEach((b) => b.addEventListener("click", () => { activeKpiCategory = b.dataset.cat; renderKpisTab(); }));

    const list = DATA.kpi_scorecard.filter((k) => activeKpiCategory === "All" || k.category === activeKpiCategory);
    const grid = document.getElementById("geriatric-kpi-grid");
    const meaningLbl = (EXTRA.meaningLabel && EXTRA.meaningLabel[LANG]) || "What this means:";
    const sugLbl = (EXTRA.articleSugLabel && EXTRA.articleSugLabel[LANG]) || "Suggestion from articles:";

    grid.innerHTML = list.map((k) => {
      const tierCls = `tier-${k.evidence_tier.replace(/\s+/g, "-")}`;
      const hp = k.headline_prevalence;
      const eff = k.top_effect_sizes && k.top_effect_sizes[0];
      const meanTxt = (EXTRA.kpiMeaning && EXTRA.kpiMeaning[k.id] && EXTRA.kpiMeaning[k.id][LANG]) || "";
      const prevHtml = hp
        ? `<div class="prev-meter"><div class="prev-meter-top"><span class="prev-lbl">${esc(trPrev(hp))}</span><span class="prev-val">${esc(fmtPctText(hp.value_text))}</span></div><div class="prev-track"><div class="prev-fill" style="width:${Math.min(100, hp.value_pct)}%;"></div></div></div>`
        : `<div class="prev-meter" style="background:transparent; border-style:dashed;"><div class="prev-meter-top" style="margin:0;"><span class="prev-lbl">${esc(k.evidence_tier === "Evidence Gap" ? T("noLocalPrev") : T("checkFullFindings"))}</span><span>—</span></div></div>`;
      const effHtml = eff
        ? `<div class="effect-chip" dir="ltr"><span>${esc(eff.metric_type.replace("Adjusted OR (aOR)", "aOR").replace("Odds Ratio (OR)", "OR").replace("Hazard Ratio (HR/aHR)", "HR").replace("Prevalence / Rate (%)", "Prev"))} = <b>${esc(eff.value)}</b>${eff.ci_95 ? ` (${esc(eff.ci_95)})` : ""}</span><span style="opacity:.8;">${esc(eff.article_id)}</span></div>`
        : "";
      const meanHtml = meanTxt ? `<div class="gkpi-meaning"><strong>${esc(meaningLbl)}</strong> ${esc(meanTxt)}</div>` : "";
      const sugHtml = `<div class="gkpi-suggestion"><strong>${esc(sugLbl)}</strong> ${esc(kpiLabel(k.id, "focus"))}${k.sample_takeaway ? `<div class="gkpi-suggestion-en">"${esc(k.sample_takeaway)}" (${esc(k.sample_takeaway_article_id)})</div>` : ""}</div>`;
      const toolsHtml = (k.screening_tools_found || []).length ? `<div class="tool-tags" dir="ltr">${k.screening_tools_found.slice(0, 5).map((t) => `<span class="tool-tag">${esc(t)}</span>`).join("")}</div>` : "";
      const refIds = k.dedicated_article_ids.length ? k.dedicated_article_ids : k.all_article_ids;
      return `
      <div class="gkpi-card ${k.evidence_tier === "Evidence Gap" ? "is-gap" : ""}" style="--gk-color:${esc(k.color)};">
        <div class="gkpi-head">
          <div class="gkpi-heading"><span class="gkpi-icon">${icon(KPI_ICONS[k.id] || "activity")}</span><div><div class="gkpi-cat">${esc(trCat(k.category))}</div><h3 class="gkpi-title">${esc(kpiLabel(k.id, "label"))}</h3></div></div>
          <span class="tier-badge ${tierCls}">${esc(trTier(k.evidence_tier))}</span>
        </div>
        ${prevHtml}${effHtml}${meanHtml}
        <div class="gkpi-metrics">
          <div><div class="gm-val">${fmtInt(k.unique_studies_dedicated)}</div><div class="gm-lbl">${esc(T("statDedicated"))}</div></div>
          <div><div class="gm-val">${fmtInt(k.fulltext_count)}${k.unique_studies_dedicated ? ` / ${fmtInt(k.unique_studies_dedicated)}` : ""}</div><div class="gm-lbl">${esc(T("statFT"))}</div></div>
          <div><div class="gm-val">${fmtInt(k.total_citations)}</div><div class="gm-lbl">${esc(T("statCit"))}</div></div>
          <div><div class="gm-val">${k.median_sample_size ? fmtInt(k.median_sample_size) : "—"}</div><div class="gm-lbl">${esc(T("statMedN"))}</div></div>
        </div>
        ${k.unique_studies_dedicated ? `<div class="kpi-ft-meter" title="${esc(LANG === "fa" ? "سهم مطالعات اختصاصی دارای متن کامل" : "Share of dedicated studies with full text")}"><div class="kpi-ft-track"><span style="width:${Math.round((k.fulltext_count / k.unique_studies_dedicated) * 100)}%;"></span></div><span class="kpi-ft-label">${fmtInt(k.fulltext_count)} ${LANG === "fa" ? "از" : "of"} ${fmtInt(k.unique_studies_dedicated)} ${esc(T("statDedicated"))} · ${esc(T("statFT"))}</span></div>` : ""}
        ${sugHtml}
        ${toolsHtml}
        <div class="gkpi-foot">
          ${eff && eff.ci_low != null ? `<button class="btn" style="padding:4px 9px; font-size:11px;" data-jf="${esc(k.id)}">${esc(T("forestPlotJump"))}</button>` : `<span style="font-size:11px; color:var(--ink-muted);">${fmtInt(k.unique_studies_any)} ${esc(T("totalMentions"))}</span>`}
          <button class="ref-btn" data-kr="${esc(k.id)}" ${refIds.length === 0 ? "disabled" : ""}>${REF_ICON} ${esc(T("refsBtn"))} (${fmtInt(refIds.length)})</button>
        </div>
      </div>`;
    }).join("");

    grid.querySelectorAll("[data-kr]").forEach((btn) => btn.addEventListener("click", () => {
      const k = KPI_MAP.get(btn.dataset.kr);
      if (!k) return;
      const ids = k.dedicated_article_ids.length ? k.dedicated_article_ids : k.all_article_ids;
      const q = {};
      if (k.headline_prevalence) q[k.headline_prevalence.article_id] = k.headline_prevalence.evidence_quote;
      (k.top_effect_sizes || []).forEach((e) => { if (!q[e.article_id]) q[e.article_id] = e.evidence_quote; });
      openRefDrawer(`${kpiLabel(k.id, "short")} (${ids.length})`, ids, { quotes: q });
    }));
    grid.querySelectorAll("[data-jf]").forEach((btn) => btn.addEventListener("click", () => {
      activateTab("forest");
      document.getElementById("f-kpi").value = btn.dataset.jf;
      renderForestTab();
    }));
  }

  /* ================= TAB 2: BOLD STRUCTURED RECOMMENDATIONS & ROADMAP ================= */

  function renderPager(elId, page, totalPages, totalItems, onPage) {
    const el = document.getElementById(elId);
    if (!el) return;
    const isFa = LANG === "fa";
    const start = totalItems === 0 ? 0 : (page - 1) * PAGE_SIZE + 1;
    const end = Math.min(totalItems, page * PAGE_SIZE);
    const info = isFa
      ? `نمایش ${fmtInt(start)}–${fmtInt(end)} از ${fmtInt(totalItems)} رکورد (${esc(T("pageOf", { p: fmtInt(page), t: fmtInt(totalPages) }))})`
      : `Showing ${start}–${end} of ${totalItems} (${T("pageOf", { p: page, t: totalPages })})`;

    const nums = [];
    const maxButtons = 7;
    let from = Math.max(1, page - 3);
    let to = Math.min(totalPages, from + maxButtons - 1);
    if (to - from < maxButtons - 1) from = Math.max(1, to - maxButtons + 1);
    for (let i = from; i <= to; i++) nums.push(i);

    el.innerHTML = `
      <span>${info}</span>
      <div class="pager-btns">
        <button class="btn" data-pg="${page - 1}" ${page <= 1 ? "disabled" : ""}>${esc(T("prevPage"))}</button>
        ${nums.map((n) => `<button class="pager-num ${n === page ? "active" : ""}" data-pg="${n}">${fmtInt(n)}</button>`).join("")}
        <button class="btn" data-pg="${page + 1}" ${page >= totalPages ? "disabled" : ""}>${esc(T("nextPage"))}</button>
      </div>`;
    el.querySelectorAll("[data-pg]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = Number(btn.dataset.pg);
        if (next >= 1 && next <= totalPages && next !== page) onPage(next);
      });
    });
  }

  function updateSortHeaders(selector, sortState) {
    document.querySelectorAll(selector).forEach((th) => {
      const key = th.dataset.qsort || th.dataset.lsort;
      const active = key === sortState.key;
      th.classList.toggle("sort-active", active);
      const ind = th.querySelector(".sort-ind");
      if (ind) ind.textContent = active ? (sortState.dir === "asc" ? "▲" : "▼") : "⇅";
      th.setAttribute("aria-sort", active ? (sortState.dir === "asc" ? "ascending" : "descending") : "none");
    });
  }

  function syncLibrarySortSelect() {
    const el = document.getElementById("l-sort");
    if (!el) return;
    const s = state.sort.library;
    let v = "custom";
    if (s.key === "id" && s.dir === "asc") v = "id";
    else if (s.key === "citations" && s.dir === "desc") v = "citations";
    else if (s.key === "year" && s.dir === "desc") v = "year_desc";
    else if (s.key === "findings" && s.dir === "desc") v = "findings";
    else if (s.key === "sample" && s.dir === "desc") v = "sample";
    if (v === "custom" && !el.querySelector('option[value="custom"]')) {
      const o = document.createElement("option");
      o.value = "custom";
      o.textContent = LANG === "fa" ? "مرتب‌سازی سفارشی" : "Custom sort";
      o.disabled = true;
      el.appendChild(o);
    }
    el.value = v;
  }

  function renderRecTakeaways() {
    const q = (document.getElementById("r-search").value || "").trim().toLowerCase();
    const dom = document.getElementById("r-domain").value;
    const lvl = document.getElementById("r-level").value;
    const list = DATA.policy_takeaways.filter((t) => {
      if (dom && t.kpi_id !== dom) return false;
      if (lvl && t.source_level !== lvl) return false;
      if (!q) return true;
      const faSum = (window.translateTakeawayFa ? window.translateTakeawayFa(t) : "").toLowerCase();
      return `${t.statement} ${t.domain} ${t.article_id} ${(t.signals || []).join(" ")} ${faSum}`.toLowerCase().includes(q);
    });
    const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
    if (state.page.recTake > totalPages) state.page.recTake = totalPages;
    const slice = list.slice((state.page.recTake - 1) * PAGE_SIZE, state.page.recTake * PAGE_SIZE);

    document.getElementById("rec-takeaways-sub").textContent =
      LANG === "fa"
        ? `مجموع ${fmtInt(list.length)} توصیه مستخرج از مقالات (${fmtInt(PAGE_SIZE)} رکورد در هر صفحه) — خلاصه فارسی و متن اصلی انگلیسی هم‌زمان`
        : `${list.length} article-extracted takeaways (${PAGE_SIZE} per page) — Persian framing & verbatim English shown simultaneously`;

    const grid = document.getElementById("rec-takeaways-grid");
    grid.innerHTML = slice.length
      ? slice.map((t) => {
          const faText = window.translateTakeawayFa ? window.translateTakeawayFa(t) : "";
          return `
          <div class="takeaway-card">
            <div style="display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; align-items:center;">
              <span class="badge badge-navy">${esc(kpiLabel(t.kpi_id, "short"))}</span>
              <span class="badge ${t.source_level === "FULL_TEXT" ? "badge-ft" : "badge-abs"}">${esc(t.source_level === "FULL_TEXT" ? T("badgeFT") : T("badgeAbs"))}</span>
            </div>
            <div class="takeaway-bilingual-fa">${esc(faText)}</div>
            <div class="takeaway-bilingual-en">"${esc(t.statement)}"</div>
            <div class="takeaway-meta">
              <div>${(t.signals || []).slice(0, 4).map((sg) => `<span class="signal-tag" dir="ltr">${esc(sg)}</span>`).join("")}</div>
              <button class="ref-btn" data-rtref="${esc(t.takeaway_id)}">${REF_ICON} ${esc(t.article_id)}</button>
            </div>
          </div>`;
        }).join("")
      : `<div class="empty-state" style="grid-column:1/-1;">${esc(T("noData"))}</div>`;

    grid.querySelectorAll("[data-rtref]").forEach((btn) => btn.addEventListener("click", () => {
      const t = TAKEAWAY_MAP.get(btn.dataset.rtref);
      if (t) openRefDrawer(`${t.takeaway_id}`, [t.article_id], { quotes: { [t.article_id]: t.statement } });
    }));

    renderPager("rec-takeaways-pager", state.page.recTake, totalPages, list.length, (p) => { state.page.recTake = p; renderRecTakeaways(); });
  }

  function renderRecsTab() {
    const RECS = window.POLICY_RECOMMENDATIONS || [];
    const imm = RECS.filter((r) => r.priority === "immediate");
    const high = RECS.filter((r) => r.priority === "high");
    const gaps = RECS.filter((r) => r.priority === "gap");

    // Translate section headings smoothly
    const isFa = LANG === "fa";
    document.getElementById("roadmap-heading").textContent = isFa ? "نقشه راه سه‌فازی اجرا — چه باید کرد؟" : "3-Phase Implementation Roadmap — What Must Be Done?";
    document.getElementById("roadmap-sub").textContent = (isFa ? "اولویت‌بندی اقدامات بر اساس شدت بار بیماری (٪) و قوت شواهد علمی موجود در مقالات. " : "Actions phased by disease burden (%) and strength of local evidence. ") + T("editorialNote");
    document.getElementById("rec-chart-impact-title").textContent = isFa ? "رتبه‌بندی اقدامات بر اساس بار بیماری هدف (٪)" : "Action Priority Ranking by Target Burden (%)";
    document.getElementById("rec-chart-impact-sub").textContent = isFa ? "فقط اقدامات دارای برآورد شیوع محلی نمایش داده می‌شوند؛ روی هر میله کلیک کنید تا مقالات مرجع باز شوند" : "Only actions with a local prevalence estimate are plotted; click any bar to open supporting papers";
    document.getElementById("rec-chart-type-title").textContent = isFa ? `توزیع ${fmtInt(RECS.length)} اقدام کلیدی بر اساس نوع مداخله` : `Distribution of ${RECS.length} Core Actions by Intervention Type`;
    document.getElementById("rec-chart-type-sub").textContent = isFa ? "غربالگری، پیشگیری و واکسن، مراقبت یکپارچه، پژوهش" : "Screening, prevention, integrated care & research gaps";
    document.getElementById("action-cards-heading").textContent = isFa ? `${fmtInt(RECS.length)} اقدام اولویت‌دار سیاستی (فارسی و انگلیسی هم‌زمان)` : `${RECS.length} Priority Policy Actions (Simultaneous Persian & English)`;
    document.getElementById("action-cards-sub").textContent = isFa ? "هر کارت شامل عدد شاخص، گروه هدف، مجری پیشنهادی، ابزار غربالگری و دکمه ارجاع دقیق به مقالات است. فازبندی و اولویت‌ها تفسیر سیاستی تحریریه است." : "Each card pairs Persian & English directives with target group, owner, tool & source refs. Phasing and priorities are editorial policy interpretation.";
    document.getElementById("rec-takeaways-title").textContent = isFa ? "توصیه‌ها و نتیجه‌گیری‌های استخراج‌شده از مقالات (فارسی + انگلیسی هم‌زمان)" : "Article-Extracted Takeaways (Persian Summary + Verbatim English)";

    // 1. Summary Strip
    document.getElementById("rec-summary-strip").innerHTML = `
      <div class="rec-sum-card" style="--rc:var(--accent);">
        <div><div class="rec-sum-num">${fmtInt(imm.length)}</div><div class="rec-sum-lbl">${isFa ? "اقدام فوری (۰–۶ ماه)" : "Immediate (0–6 mo)"}</div><div class="rec-sum-sub">${isFa ? "شناخت، کزاز، سارکوپنی، روان/تغذیه" : "Cognition, Tetanus, Sarcopenia, PHQ-9/MNA"}</div></div>
      </div>
      <div class="rec-sum-card" style="--rc:var(--gold);">
        <div><div class="rec-sum-num">${fmtInt(high.length)}</div><div class="rec-sum-lbl">${isFa ? "اقدام کوتاه‌مدت (۶–۱۸ ماه)" : "Short-Term (6–18 mo)"}</div><div class="rec-sum-sub">${isFa ? "دیابت/فشار/دهان، ضعف/سقوط، ویتامین D" : "NCD/Oral, Frailty/Falls, Vit D/Anemia"}</div></div>
      </div>
      <div class="rec-sum-card" style="--rc:var(--plum);">
        <div><div class="rec-sum-num">${fmtInt(gaps.length)}</div><div class="rec-sum-lbl">${isFa ? "شکاف پژوهشی اولویت‌دار" : "Research Priorities"}</div><div class="rec-sum-sub">${isFa ? "پوکی استخوان (DXA) و چنددارویی" : "Osteoporosis (DXA) & Polypharmacy"}</div></div>
      </div>
      <div class="rec-sum-card" style="--rc:var(--teal);">
        <div><div class="rec-sum-num">${fmtInt(DATA.policy_takeaways.length)}</div><div class="rec-sum-lbl">${isFa ? "توصیه مستخرج از مقالات" : "Article Takeaways"}</div><div class="rec-sum-sub">${isFa ? "متن اصلی انگلیسی + جمع‌بندی فارسی" : "Verbatim English + Persian framing"}</div></div>
      </div>`;

    // 2. 3-Phase Visual Roadmap
    const phases = [
      { p: 1, color: COL.accent, num: isFa ? "فاز ۱" : "Phase 1", time: isFa ? "۰ تا ۶ ماه" : "0–6 months", title: isFa ? "بردهای سریع و غربالگری پایه" : "Quick Wins & Core Screening", items: imm },
      { p: 2, color: COL.gold, num: isFa ? "فاز ۲" : "Phase 2", time: isFa ? "۶ تا ۱۸ ماه" : "6–18 months", title: isFa ? "ادغام در شبکه مراقبت و پیشگیری" : "Integrated Care & Prevention", items: high },
      { p: 3, color: COL.plum, num: isFa ? "فاز ۳" : "Phase 3", time: isFa ? "۱۲ تا ۳۶ ماه" : "12–36 months", title: isFa ? "پر کردن شکاف‌های شواهد و ایمنی دارو" : "Close Evidence Gaps & Drug Safety", items: gaps },
    ];
    document.getElementById("roadmap-wrap").innerHTML = phases
      .map(
        (ph) => `
        <div class="roadmap-phase" style="--pc:${ph.color};">
          <div class="phase-head"><span class="phase-num">${ph.num}</span><span class="phase-time">${ph.time}</span></div>
          <h3 class="phase-title">${ph.title}</h3>
          <ul class="phase-list">
            ${ph.items.map((r) => `<li><span><b>${isFa ? faNum(r.code) : r.code}.</b> ${esc(isFa ? r.title_fa : r.title_en)}</span><span class="mono" style="font-size:10.5px; color:${r.color}; font-weight:700; white-space:nowrap;">${esc(isFa ? r.stat_val_fa.split(" ")[0] : r.stat_val_en.split(" ")[0])}</span></li>`).join("")}
          </ul>
        </div>`
      )
      .join("");

    // 3. Chart: Priority actions with a measured local burden only.
    const cImp = initChart("chart-rec-impact");
    if (cImp) {
      const sorted = RECS.filter((r) => Number.isFinite(r.burden_pct)).sort((a, b) => a.burden_pct - b.burden_pct);
      const unmeasured = RECS.length - sorted.length;
      if (unmeasured > 0) {
        document.getElementById("rec-chart-impact-sub").textContent += isFa
          ? ` · ${fmtInt(unmeasured)} اقدام فاقد برآورد شیوع محلی: ${T("burdenNotMeasured")}`
          : ` · ${unmeasured} action(s) have no local prevalence estimate: ${T("burdenNotMeasured")}`;
      }
      if (sorted.length) {
        const prioColor = { immediate: COL.accent, high: COL.gold, gap: COL.plum };
        setOpt(cImp, {
          textStyle: { fontFamily: fontFam() },
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "shadow" },
            formatter: (params) => {
              const r = sorted[params[0].dataIndex];
              const k = KPI_MAP.get(r.kpi_id);
              const ev = k ? `${trTier(k.evidence_tier)} · ${fmtInt(k.unique_studies_dedicated)} ${T("statDedicated")}` : "—";
              return `<b>${esc(isFa ? r.title_fa : r.title_en)}</b><br/>${isFa ? "بار هدف:" : "Target Burden:"} <b>${faNum(r.burden_pct + "%")}</b><br/>${isFa ? "پوشش شواهد:" : "Evidence coverage:"} <b>${esc(ev)}</b>`;
            },
          },
          grid: { left: isFa ? 54 : 230, right: isFa ? 230 : 54, top: 14, bottom: 24 },
          xAxis: { type: "value", max: 100, inverse: isFa, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
          yAxis: { type: "category", position: isFa ? "right" : "left", data: sorted.map((r) => `${isFa ? faNum(r.code) : r.code}. ${kpiLabel(r.kpi_id, "short")}`), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11, fontWeight: 600, color: COL.ink } },
          series: [{
            name: isFa ? "بار بیماری هدف (٪)" : "Target Burden (%)",
            type: "bar", barMaxWidth: 16,
            data: sorted.map((r) => ({ value: r.burden_pct, itemStyle: { color: prioColor[r.priority] || COL.accent, borderRadius: 5 } })),
            label: { show: true, position: isFa ? "left" : "right", formatter: (p) => fmtPctNum(p.value), fontSize: 11, color: COL.inkSecondary, fontFamily: fontFam() },
          }],
        });
        cImp.on("click", (p) => { const r = sorted[p.dataIndex]; if (r) openRefDrawer(isFa ? r.title_fa : r.title_en, r.article_ids); });
      } else {
        disposeChart("chart-rec-impact");
        document.getElementById("chart-rec-impact").innerHTML = `<div class="chart-fallback">${esc(T("burdenNotMeasured"))}</div>`;
      }
    }

    // 4. Chart: Distribution by Intervention Type
    const cType = initChart("chart-rec-type");
    if (cType) {
      const grp = {};
      RECS.forEach((r) => {
        const k = isFa ? r.type_fa : r.type_en;
        grp[k] = (grp[k] || 0) + 1;
      });
      const tData = Object.entries(grp).map(([name, value], i) => ({ name, value, itemStyle: { color: PALETTE[i % PALETTE.length] } }));
      setOpt(cType, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "item", formatter: (p) => `${p.name}: <b>${fmtInt(p.value)}</b> (${faNum(p.percent + "%")})` },
        legend: { bottom: 0, textStyle: { fontSize: 10.5 } },
        series: [{
          type: "pie", radius: ["40%", "70%"], center: ["50%", "42%"],
          itemStyle: { borderRadius: 6, borderColor: COL.white, borderWidth: 2 },
          label: { formatter: (p) => `${fmtInt(p.value)}`, fontSize: 12, fontWeight: 700, color: COL.white, position: "inside" },
          data: tData,
        }],
      });
    }

    // 5. Filter pills & Bold Bilingual Action Cards
    const pBar = document.getElementById("rec-prio-pills");
    const prioOpts = [
      ["all", isFa ? `همه اقدامات (${fmtInt(RECS.length)})` : `All Actions (${RECS.length})`],
      ["immediate", isFa ? `فوری · ۰–۶ ماه (${fmtInt(imm.length)})` : `Immediate · 0–6 mo (${imm.length})`],
      ["high", isFa ? `کوتاه‌مدت · ۶–۱۸ ماه (${fmtInt(high.length)})` : `Short-Term · 6–18 mo (${high.length})`],
      ["gap", isFa ? `شکاف پژوهشی (${fmtInt(gaps.length)})` : `Research Gap (${gaps.length})`],
    ];
    pBar.innerHTML = prioOpts.map(([k, lbl]) => `<button class="cat-pill ${activeRecPrio === k ? "active" : ""}" data-rp="${k}">${esc(lbl)}</button>`).join("");
    pBar.querySelectorAll("[data-rp]").forEach((b) => b.addEventListener("click", () => { activeRecPrio = b.dataset.rp; renderRecsTab(); }));

    const shown = RECS.filter((r) => activeRecPrio === "all" || r.priority === activeRecPrio);
    const aGrid = document.getElementById("action-cards-grid");
    aGrid.innerHTML = shown.map((r) => {
      const prioLabel = r.priority === "immediate" ? (isFa ? "فوری · ۰–۶ ماه" : "Immediate · 0–6m") : (r.priority === "high" ? (isFa ? "بالا · ۶–۱۸ ماه" : "High · 6–18m") : (isFa ? "شکاف پژوهشی" : "Research Gap"));
      const k = KPI_MAP.get(r.kpi_id);
      const coverage = r.priority === "gap"
        ? (isFa ? "شکاف پژوهشی · ۰ مطالعه اختصاصی در این حوزه" : "Research gap · 0 dedicated studies in this area")
        : (k ? `${trTier(k.evidence_tier)} · ${fmtInt(k.unique_studies_dedicated)} ${T("statDedicated")}${k.unique_studies_dedicated ? ` · ${fmtInt(k.fulltext_count)} ${T("statFT")}` : ""}` : "—");
      const tierChip = r.priority === "gap" ? (isFa ? "شکاف پژوهشی" : "Research gap") : (k ? trTier(k.evidence_tier) : "—");
      const hasRefs = Array.isArray(r.article_ids) && r.article_ids.length > 0;
      const currentTitle = isFa ? r.title_fa : r.title_en;
      return `
      <details class="action-card" style="--ac:${r.color};" data-action-id="${esc(r.id)}">
        <summary class="action-summary">
          <span class="action-code">${isFa ? "اقدام " + faNum(r.code) : "ACTION " + r.code}</span>
          <span class="action-summary-icon">${icon(ACTION_ICONS[r.id] || "clipboard-list")}</span>
          <span class="action-summary-title">${esc(currentTitle)}</span>
          <span class="priority-pill prio-${r.priority}">${esc(prioLabel)}</span>
          <span class="badge badge-navy">${esc(tierChip)}</span>
          <span class="summary-chevron" aria-hidden="true">▾</span>
        </summary>
        <div class="action-body">
          <div class="action-top">
            <div class="action-id-group">
              <span class="badge badge-navy">${esc(isFa ? r.type_fa : r.type_en)}</span>
              <span class="badge badge-meta">${esc(T("statDedicated"))}: ${fmtInt(k ? k.unique_studies_dedicated : 0)}</span>
            </div>
            <div class="action-hero-stat">
              <div class="action-stat-val">${esc(isFa ? r.stat_val_fa : r.stat_val_en)}</div>
              <div class="action-stat-lbl">${esc(isFa ? r.stat_lbl_fa : r.stat_lbl_en)}</div>
            </div>
          </div>

          <div class="action-titles">
            <h3>${esc(r.title_fa)}</h3>
            <p class="action-title-en">${esc(r.title_en)}</p>
          </div>

          <div class="bilingual-rec-box">
            <div class="rec-lang-fa" dir="rtl">
              <span class="rec-lang-tag">${isFa ? "پیشنهاد سیاستی (قضاوت کارشناسی) · فارسی" : "Proposed policy action (expert judgement) · Persian"}</span><br/>
              ${esc(r.rec_fa)}
            </div>
            <div class="rec-lang-en" dir="ltr">
              <span class="rec-lang-tag">${isFa ? "پیشنهاد سیاستی (قضاوت کارشناسی) · انگلیسی" : "Proposed policy action (expert judgement) · English"}</span><br/>
              ${esc(r.rec_en)}
            </div>
          </div>

          <div class="action-meta-grid">
            <div class="ameta-cell"><span class="ameta-lbl">${isFa ? "گروه هدف" : "Target Group"}</span>${esc(isFa ? r.target_fa : r.target_en)}</div>
            <div class="ameta-cell"><span class="ameta-lbl">${isFa ? "مجری پیشنهادی" : "Lead Owner"}</span>${esc(isFa ? r.owner_fa : r.owner_en)}</div>
            <div class="ameta-cell"><span class="ameta-lbl">${isFa ? "ابزار استاندارد" : "Screening Tool"}</span><span dir="ltr" class="mono">${esc(r.tool)}</span></div>
            <div class="ameta-cell"><span class="ameta-lbl">${isFa ? "اثر مورد انتظار" : "Expected Impact"}</span>${esc(isFa ? r.impact_fa : r.impact_en)}</div>
          </div>

          <div class="action-foot">
            <span style="font-size:12.5px; color:var(--ink-muted);">${esc(coverage)}</span>
            <button class="ref-btn" data-rec-ref="${esc(r.id)}" ${hasRefs ? "" : "disabled"}>${REF_ICON} ${esc(T("refsBtn"))} (${fmtInt((r.article_ids || []).length)})</button>
          </div>
        </div>
      </details>`;
    }).join("");

    // Expand/collapse all control for the compact action accordions.
    const oldToggle = document.getElementById("btn-toggle-all-actions");
    if (oldToggle) oldToggle.remove();
    const toggleAll = document.createElement("button");
    toggleAll.className = "btn";
    toggleAll.id = "btn-toggle-all-actions";
    toggleAll.type = "button";
    toggleAll.style.marginInlineStart = "auto";
    toggleAll.textContent = isFa ? "بازکردن همه" : "Expand all";
    pBar.appendChild(toggleAll);
    toggleAll.addEventListener("click", () => {
      const cards = Array.from(aGrid.querySelectorAll("details.action-card"));
      const allOpen = cards.length > 0 && cards.every((d) => d.open);
      cards.forEach((d) => { d.open = !allOpen; });
      toggleAll.textContent = allOpen ? (isFa ? "بازکردن همه" : "Expand all") : (isFa ? "بستن همه" : "Collapse all");
    });

    aGrid.querySelectorAll("[data-rec-ref]").forEach((btn) => btn.addEventListener("click", () => {
      const r = RECS.find((x) => x.id === btn.dataset.recRef);
      if (r && r.article_ids && r.article_ids.length) openRefDrawer(`${isFa ? r.title_fa : r.title_en} (${r.article_ids.length})`, r.article_ids);
    }));

    // 6. Simultaneous Bilingual Article Takeaways
    renderRecTakeaways();
  }

  /* ================= TAB 3: AT-A-GLANCE VISUAL MATRIX (4 NEW CHARTS!) ================= */
  function renderGuideBox(elId, items) {
    const el = document.getElementById(elId);
    if (!el) return;
    el.innerHTML = (items || [])
      .map((g) => `<div class="guide-item"><strong>${esc(g.title)}</strong>${esc(g.body)}</div>`)
      .join("");
  }

  function setCardCopy(chartId, title, sub) {
    const el = document.getElementById(chartId);
    const card = el && el.closest(".card");
    if (!card) return;
    if (title) { const t = card.querySelector(".card-title"); if (t) t.textContent = title; }
    if (sub) { const s = card.querySelector(".card-subtitle"); if (s) s.textContent = sub; }
  }

  function median(nums) {
    const arr = nums.filter((n) => Number.isFinite(n)).sort((a, b) => a - b);
    if (!arr.length) return 0;
    const m = Math.floor(arr.length / 2);
    return arr.length % 2 ? arr[m] : (arr[m - 1] + arr[m]) / 2;
  }

  function renderVisualsTab() {
    const isFa = LANG === "fa";
    renderGuideBox("matrix-guide-box", EXTRA.matrixGuide && EXTRA.matrixGuide[LANG]);
    // 1. Evidence coverage table (replaces the overlapping scatter plot).
    const quadEl = document.getElementById("chart-quadrant");
    if (quadEl) {
      disposeChart("chart-quadrant");
      const quadRef = quadEl.closest(".card") && quadEl.closest(".card").querySelector(".card-head .ref-btn");
      if (quadRef) quadRef.remove();
      const allK = DATA.kpi_scorecard;
      const withPrev = allK.filter((k) => k.headline_prevalence && Number.isFinite(Number(k.headline_prevalence.value_pct)));
      setCardCopy("chart-quadrant", T("quadTitle"), T("quadSub", { plotted: fmtInt(withPrev.length), total: fmtInt(allK.length) }));
      const tierRank = { "Evidence Gap": 0, "Limited": 1, "Emerging": 2, "Moderate": 3, "Strong": 4 };
      const rows = [...allK].sort((a, b) => {
        const tr = (tierRank[a.evidence_tier] ?? 9) - (tierRank[b.evidence_tier] ?? 9);
        if (tr) return tr;
        const ad = a.unique_studies_dedicated, bd = b.unique_studies_dedicated;
        if (ad !== bd) return ad - bd;
        const av = a.headline_prevalence ? Number(a.headline_prevalence.value_pct) : -1;
        const bv = b.headline_prevalence ? Number(b.headline_prevalence.value_pct) : -1;
        return bv - av;
      });
      quadEl.innerHTML = `<div class="coverage-table-wrap"><table class="method-table coverage-table">
        <thead><tr><th>${esc(isFa ? "محور" : "Pillar")}</th><th>${esc(T("radarPrev"))}</th><th>${esc(T("statDedicated"))}</th><th>${esc(T("statFT"))}</th><th>${esc(T("statCit"))}</th><th>${esc(isFa ? "پوشش" : "Coverage")}</th></tr></thead>
        <tbody>${rows.map((k) => {
          const hp = k.headline_prevalence;
          return `<tr data-kpi-row="${esc(k.id)}">
            <td><button class="btn-link" type="button" data-kpi-ref="${esc(k.id)}">${esc(kpiLabel(k.id, "short"))}</button></td>
            <td class="mono">${hp ? esc(fmtPctText(hp.value_text)) : "—"}</td>
            <td class="mono">${fmtInt(k.unique_studies_dedicated)}</td>
            <td class="mono">${fmtInt(k.fulltext_count)} / ${fmtInt(k.unique_studies_dedicated)}</td>
            <td class="mono">${fmtInt(k.total_citations)}</td>
            <td><span class="tier-badge tier-${k.evidence_tier.replace(/\s+/g, "-")}">${esc(trTier(k.evidence_tier))}</span></td>
          </tr>`;
        }).join("")}</tbody>
      </table></div>`;
      quadEl.querySelectorAll("[data-kpi-ref]").forEach((btn) => btn.addEventListener("click", () => {
        const k = KPI_MAP.get(btn.dataset.kpiRef);
        if (!k) return;
        const ids = k.dedicated_article_ids.length ? k.dedicated_article_ids : k.all_article_ids;
        const q = {};
        if (k.headline_prevalence) q[k.headline_prevalence.article_id] = k.headline_prevalence.evidence_quote;
        (k.top_effect_sizes || []).forEach((e) => { if (!q[e.article_id]) q[e.article_id] = e.evidence_quote; });
        openRefDrawer(`${kpiLabel(k.id, "short")} (${ids.length})`, ids, { quotes: q });
      }));
    }

    // 2. Evidence coverage of 5 core syndromes — two same-unit series (counts of unique studies).
    const cRad = initChart("chart-radar");
    if (cRad) {
      const topIds = ["sarcopenia_muscle", "frailty", "cognition_dementia", "depression_mental", "diabetes_metabolic"];
      const sel = topIds.map((id) => KPI_MAP.get(id)).filter(Boolean);
      setCardCopy("chart-radar", T("radarTitle", { n: fmtInt(sel.length) }), T("radarSub"));
      const ordered = [...sel].reverse();
      setOpt(cRad, {
        textStyle: { fontFamily: fontFam() },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow" },
          formatter: (params) => {
            const k = ordered[params[0].dataIndex];
            return `<b>${esc(kpiLabel(k.id, "label"))}</b><br/>${T("statDedicated")}: <b>${fmtInt(k.unique_studies_dedicated)}</b><br/>${T("statFT")}: <b>${fmtInt(k.fulltext_count)}</b><br/>${T("statCit")}: <b>${fmtInt(k.total_citations)}</b><br/>${esc(trTier(k.evidence_tier))}`;
          },
        },
        legend: { bottom: 0, textStyle: { fontSize: 11 } },
        grid: { left: LANG === "fa" ? 40 : 170, right: LANG === "fa" ? 170 : 40, top: 18, bottom: 44 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: ordered.map((k) => kpiLabel(k.id, "short")), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11.5, fontWeight: 600, color: COL.ink } },
        series: [
          { name: T("statDedicated"), type: "bar", barMaxWidth: 13, itemStyle: { color: COL.navy, borderRadius: 4 }, data: ordered.map((k) => k.unique_studies_dedicated), label: { show: true, position: isFa ? "left" : "right", formatter: (p) => fmtInt(p.value), fontSize: 10.5, color: COL.inkSecondary, fontFamily: fontFam() } },
          { name: T("statFT"), type: "bar", barMaxWidth: 13, itemStyle: { color: COL.teal, borderRadius: 4 }, data: ordered.map((k) => k.fulltext_count), label: { show: true, position: isFa ? "left" : "right", formatter: (p) => fmtInt(p.value), fontSize: 10.5, color: COL.inkSecondary, fontFamily: fontFam() } },
        ],
      });
      cRad.on("click", (p) => {
        const k = ordered[p.dataIndex];
        if (k) {
          const ids = k.dedicated_article_ids.length ? k.dedicated_article_ids : k.all_article_ids;
          openRefDrawer(`${kpiLabel(k.id, "short")} (${ids.length})`, ids);
        }
      });
    }

    // 3. Evidence-coverage tier distribution (bar chart; readable for small tiers).
    const cFun = initChart("chart-funnel");
    if (cFun) {
      const tiers = ["Strong", "Moderate", "Emerging", "Limited", "Evidence Gap"];
      setCardCopy("chart-funnel", T("tierFunnelTitle", { n: fmtInt(DATA.kpi_scorecard.length) }), T("tierFunnelSub"));
      const tierColors = { Strong: COL.teal, Moderate: COL.navy, Emerging: COL.gold, Limited: COL.grey, "Evidence Gap": COL.accent };
      const fData = tiers.map((t) => {
        const ks = DATA.kpi_scorecard.filter((k) => k.evidence_tier === t);
        return { name: trTier(t), rawTier: t, kpis: ks, value: ks.length, itemStyle: { color: tierColors[t] } };
      }).filter((x) => x.value > 0);
      setOpt(cFun, {
        textStyle: { fontFamily: fontFam() },
        tooltip: {
          trigger: "item",
          formatter: (p) => `<b>${esc(p.data.name)}</b>: ${fmtInt(p.value)}<br/>${p.data.kpis.map((k) => "• " + esc(kpiLabel(k.id, "short"))).join("<br/>")}`,
        },
        grid: { left: isFa ? 30 : 130, right: isFa ? 130 : 30, top: 14, bottom: 26 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: isFa ? "right" : "left", data: fData.map((d) => d.name), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 12, fontWeight: 600, color: COL.ink } },
        series: [{
          type: "bar", barMaxWidth: 22,
          data: fData.map((d) => ({ value: d.value, itemStyle: { color: d.itemStyle.color, borderRadius: isFa ? [6, 0, 0, 6] : [0, 6, 6, 0] } })),
          label: { show: true, position: isFa ? "left" : "right", formatter: (p) => fmtInt(p.value), color: COL.ink, fontSize: 12, fontWeight: 700 },
        }],
      });
      cFun.on("click", (p) => {
        const d = fData[p.dataIndex];
        if (!d) return;
        const ids = Array.from(new Set(d.kpis.flatMap((k) => k.dedicated_article_ids)));
        if (ids.length) openRefDrawer(`${d.name} (${ids.length})`, ids);
      });
    }

    // 4. Heatmap: KPI × Study Design
    const cHeat = initChart("chart-heatmap");
    if (cHeat) {
      setCardCopy("chart-heatmap", T("heatmapTitle"), T("heatmapSub"));
      const topDesigns = DATA.design_stats.slice(0, 5).map((d) => d.design);
      const yKpis = [...DATA.kpi_scorecard].reverse();
      const heatData = [];
      let maxV = 1;
      const cellRefs = {};
      yKpis.forEach((k, yi) => {
        const dedSet = new Set(k.dedicated_article_ids);
        topDesigns.forEach((des, xi) => {
          const matched = DATA.articles.filter((a) => !a.is_duplicate_study && dedSet.has(a.article_id) && a.study_design === des);
          const v = matched.length;
          if (v > maxV) maxV = v;
          heatData.push([xi, yi, v]);
          cellRefs[`${xi}_${yi}`] = matched.map((a) => a.article_id);
        });
      });
      setOpt(cHeat, {
        textStyle: { fontFamily: fontFam() },
        tooltip: {
          position: "top",
          formatter: (p) => {
            const k = yKpis[p.value[1]];
            return `<b>${esc(kpiLabel(k.id, "short"))}</b> × <b>${esc(trDesign(topDesigns[p.value[0]]))}</b><br/>${p.value[2]} studies`;
          },
        },
        grid: { left: isFa ? 20 : 130, right: isFa ? 130 : 20, top: 14, bottom: 70 },
        xAxis: { type: "category", data: topDesigns.map((d) => trDesignShort(d)), axisLabel: { rotate: 25, interval: 0, fontSize: 10, color: COL.ink }, splitArea: { show: true } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: yKpis.map((k) => kpiLabel(k.id, "short")), axisLabel: { fontSize: 10.5, color: COL.ink }, splitArea: { show: true } },
        visualMap: { min: 0, max: maxV, calculable: false, orient: "horizontal", left: "center", bottom: 2, itemWidth: 12, itemHeight: 110, inRange: { color: [COL.bg, COL.heat2, COL.heat3, COL.teal, COL.heat6] }, textStyle: { fontSize: 10 } },
        series: [{
          type: "heatmap",
          data: heatData,
          label: { show: true, formatter: (p) => (p.value[2] > 0 ? fmtInt(p.value[2]) : ""), fontSize: 10.5, fontFamily: LANG === "fa" ? "IRANSans" : "JetBrains Mono", color: COL.ink },
        }],
      });
      cHeat.on("click", (p) => {
        const ids = cellRefs[`${p.value[0]}_${p.value[1]}`] || [];
        if (ids.length) {
          const k = yKpis[p.value[1]];
          openRefDrawer(`${kpiLabel(k.id, "short")} · ${trDesign(topDesigns[p.value[0]])}`, ids);
        }
      });
    }
  }

  /* ================= TAB 3: FOREST PLOT ================= */
  function renderForestTab() {
    const container = document.getElementById("d3-forest");
    const kid = document.getElementById("f-kpi").value;
    const metric = document.getElementById("f-metric").value;
    const lvl = document.getElementById("f-level").value;
    const limit = parseInt(document.getElementById("f-limit").value, 10) || 22;

    const allFiltered = DATA.forest_plot_data.filter((f) => {
      if (kid && f.kpi_id !== kid) return false;
      if (metric && f.metric_type !== metric) return false;
      if (lvl && f.source_level !== lvl) return false;
      return true;
    });
    lastFilteredForest = allFiltered;

    const riskN = allFiltered.filter((d) => d.ci_low > 1.0).length;
    const protN = allFiltered.filter((d) => d.ci_high < 1.0).length;
    const nullN = allFiltered.length - riskN - protN;

    document.getElementById("forest-dir-strip").innerHTML = `
      <div class="dir-pill-card" style="border-inline-start:4px solid var(--accent);"><span class="dir-lbl">${esc(T("riskLabel"))}</span><span class="dir-num" style="color:var(--accent);">${fmtInt(riskN)}</span></div>
      <div class="dir-pill-card" style="border-inline-start:4px solid var(--teal);"><span class="dir-lbl">${esc(T("protLabel"))}</span><span class="dir-num" style="color:var(--teal);">${fmtInt(protN)}</span></div>
      <div class="dir-pill-card" style="border-inline-start:4px solid var(--c-null);"><span class="dir-lbl">${esc(T("nullLabel"))}</span><span class="dir-num" style="color:var(--c-null);">${fmtInt(nullN)}</span></div>`;

    renderGuideBox("forest-guide-box", EXTRA.forestGuide && EXTRA.forestGuide[LANG]);

    const cDist = initChart("chart-forest-dist");
    if (cDist) {
      setOpt(cDist, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "item", formatter: (p) => `${p.name}: <b>${fmtInt(p.value)}</b> (${faNum(p.percent + "%")})` },
        legend: { bottom: 0 },
        series: [{
          type: "pie", radius: ["44%", "74%"], center: ["50%", "44%"],
          itemStyle: { borderRadius: 5, borderColor: COL.white, borderWidth: 2 },
          label: { formatter: (p) => `${p.name}: ${fmtInt(p.value)} (${faNum(p.percent + "%")})`, fontSize: 11.5 },
          data: [
            { name: T("riskLabel"), value: riskN, itemStyle: { color: COL.accent } },
            { name: T("protLabel"), value: protN, itemStyle: { color: COL.teal } },
            { name: T("nullLabel"), value: nullN, itemStyle: { color: COL.grey } },
          ],
        }],
      });
    }

    const rows = allFiltered.slice(0, limit);
    document.getElementById("forest-count-badge").textContent = `${fmtInt(rows.length)} / ${fmtInt(allFiltered.length)} ${T("estimates")}`;
    container.innerHTML = "";
    if (typeof d3 === "undefined" || !rows.length) {
      container.innerHTML = `<div class="empty-state">${esc(T("noData"))}</div>`;
      return;
    }

    const isFa = LANG === "fa";
    const minX = Math.max(0.04, Math.min(0.6, d3.min(rows, (d) => d.ci_low) * 0.85));
    const maxX = Math.min(28, Math.max(1.8, d3.max(rows, (d) => d.ci_high) * 1.15));
    const svgW = 340;
    const padX = 12;
    const x = d3.scaleLog().domain([minX, maxX]).range([padX, svgW - padX]).clamp(true);
    const tickVals = [0.1, 0.25, 0.5, 1, 2, 4, 8, 16].filter((v) => v >= minX * 0.99 && v <= maxX * 1.01);
    const tooltip = document.getElementById("d3-tooltip");

    // 1. Crisp Header Row (real HTML — never overflows!)
    const header = document.createElement("div");
    header.className = "fp-header";
    header.innerHTML = `
      <div>${isFa ? "مطالعه، شاخص آماری و توضیح یافته" : "Study, Metric & Finding"}</div>
      <div class="fp-header-center">
        <div>${isFa ? "اندازه اثر با فاصله اطمینان ۹۵٪ (مقیاس لگاریتمی)" : "Effect Size & 95% CI (Log Scale)"}</div>
        <div class="fp-header-sub">
          <span style="color:var(--teal-light);">${isFa ? "← نسبت کمتر از یک" : "← Ratio below 1"}</span>
          <span style="color:var(--accent-light);">${isFa ? "نسبت بیشتر از یک →" : "Ratio above 1 →"}</span>
        </div>
      </div>
      <div>${isFa ? "مقدار [CI 95%] · منبع" : "Estimate [95% CI] · Source"}</div>`;
    container.appendChild(header);

    // 2. Crisp HTML Rows + Dedicated D3.js SVG Whisker Track per Row
    rows.forEach((d) => {
      const isRisk = d.ci_low > 1.0;
      const isProt = d.ci_high < 1.0;
      const color = isRisk ? COL.accent : (isProt ? COL.teal : COL.null);
      const badgeBg = isRisk ? COL.accentSoft : (isProt ? COL.tealSoft : COL.greySoft);
      const shortM = d.metric_type
        .replace("Adjusted OR (aOR)", "aOR")
        .replace("Odds Ratio (OR)", "OR")
        .replace("Hazard Ratio (HR/aHR)", "HR")
        .replace("Risk/Rate Ratio (RR/PR)", "RR");
      const kpiShort = kpiLabel(d.kpi_id, "short");
      const isFT = d.source_level === "FULL_TEXT";
      const statText = isFa
        ? `${faNum(d.numeric_value.toFixed(2))} [${faNum(d.ci_low.toFixed(2))}–${faNum(d.ci_high.toFixed(2))}]`
        : `${d.numeric_value.toFixed(2)} [${d.ci_low.toFixed(2)}–${d.ci_high.toFixed(2)}]`;
      const excerpt = decodeEntities(d.evidence_quote).replace(/\s+/g, " ").trim();
      const reviewNote = d.review_note;

      const row = document.createElement("div");
      row.className = "fp-row";
      row.innerHTML = `
        <div class="fp-row-label">
          <div class="fp-meta-line">
            <span class="badge badge-navy mono" dir="ltr">${esc(d.article_id)}</span>
            <span class="badge mono" dir="ltr" style="background:${badgeBg}; color:${color};">${esc(shortM)}</span>
            <span style="font-size:11px; font-weight:700; color:var(--navy);">${esc(kpiShort)}</span>
            <span style="font-size:10.5px; color:var(--ink-muted);">${esc(fmtYear(d.year))}</span>
          </div>
          ${reviewNote ? `<div class="fp-excerpt" lang="en" dir="ltr">${esc(reviewNote)}</div>` : ""}
          <div class="fp-excerpt">${esc(excerpt)}</div>
        </div>
        <div class="fp-track"></div>
        <div class="fp-stats">
          <div class="fp-est" style="color:${color};" dir="ltr">${esc(statText)}</div>
          <div class="fp-est-meta">
            <span class="badge ${isFT ? "badge-ft" : "badge-abs"}">${isFT ? (isFa ? "متن کامل" : "Full Text") : (isFa ? "چکیده" : "Abstract")}</span>
            ${d.p_value ? `<span class="mono" dir="ltr" style="font-size:10px; color:var(--ink-muted);">${esc(d.p_value)}</span>` : ""}
          </div>
        </div>`;

      // Dedicated D3.js SVG whisker track (strictly graphics — zero text collision!)
      const trackSvg = d3
        .select(row.querySelector(".fp-track"))
        .append("svg")
        .attr("viewBox", `0 0 ${svgW} 36`)
        .attr("preserveAspectRatio", "xMidYMid meet");

      // Subtle left/right protective & risk zone tint
      if (minX < 1 && maxX > 1) {
        trackSvg.append("rect").attr("x", padX).attr("y", 0).attr("width", Math.max(0, x(1) - padX)).attr("height", 36).attr("fill", COL.teal).attr("fill-opacity", 0.06);
        trackSvg.append("rect").attr("x", x(1)).attr("y", 0).attr("width", Math.max(0, svgW - padX - x(1))).attr("height", 36).attr("fill", COL.accent).attr("fill-opacity", 0.06);
      }

      // Grid & dashed null line at 1.0
      tickVals.forEach((tv) => {
        trackSvg.append("line")
          .attr("x1", x(tv)).attr("x2", x(tv)).attr("y1", 0).attr("y2", 36)
          .attr("stroke", tv === 1 ? COL.ink : COL.border)
          .attr("stroke-width", tv === 1 ? 1.9 : 1)
          .attr("stroke-dasharray", tv === 1 ? "4,3" : "2,2");
      });

      // Whisker line + caps + point estimate dot
      trackSvg.append("line")
        .attr("x1", x(d.ci_low)).attr("x2", x(d.ci_high)).attr("y1", 18).attr("y2", 18)
        .attr("stroke", color).attr("stroke-width", 2.8).attr("stroke-linecap", "round");
      [d.ci_low, d.ci_high].forEach((cap) => {
        trackSvg.append("line")
          .attr("x1", x(cap)).attr("x2", x(cap)).attr("y1", 11).attr("y2", 25)
          .attr("stroke", color).attr("stroke-width", 2.2).attr("stroke-linecap", "round");
      });
      trackSvg.append("circle")
        .attr("cx", x(d.numeric_value)).attr("cy", 18).attr("r", 6.2)
        .attr("fill", isFT ? color : COL.white)
        .attr("stroke", color).attr("stroke-width", 2.5);

      // Tooltip + click to open full reference drawer
      row.addEventListener("mouseenter", (e) => {
        tooltip.style.display = "block";
        const dirTxt = T(isRisk ? "riskLabel" : isProt ? "protLabel" : "nullLabel");
        tooltip.innerHTML = `<div style="text-align:${isFa ? "right" : "left"}; direction:${isFa ? "rtl" : "ltr"};">
          <div style="font-weight:800; color:var(--gold-light); margin-bottom:3px;">${esc(kpiShort)} · ${esc(dirTxt)}</div>
          ${reviewNote ? `<div style="background:rgba(255,255,255,0.10); border-radius:5px; padding:5px 7px; margin:4px 0; line-height:1.5;">${esc(reviewNote)}</div>` : ""}
          <div dir="ltr" style="font-family:JetBrains Mono,monospace; font-size:11px;"><b>${esc(d.article_id)}</b> | ${esc(shortM)} = ${d.numeric_value} (95% CI: ${d.ci_low}–${d.ci_high})${d.p_value ? ` | ${esc(d.p_value)}` : ""}</div>
          <div dir="ltr" style="margin-top:5px; font-style:italic; opacity:.95; line-height:1.45;">${esc(excerpt)}</div>
        </div>`;
      });
      row.addEventListener("mousemove", (e) => {
        const left = Math.min(window.innerWidth - 335, e.clientX + 16);
        const top = Math.min(window.innerHeight - 190, e.clientY + 14);
        tooltip.style.left = `${Math.max(12, left)}px`;
        tooltip.style.top = `${Math.max(12, top)}px`;
      });
      row.addEventListener("mouseleave", () => { tooltip.style.display = "none"; });
      row.addEventListener("click", () => {
        openRefDrawer(`${d.finding_id} — ${shortM}: ${d.numeric_value}`, [d.article_id], { quotes: { [d.article_id]: d.evidence_quote } });
      });

      container.appendChild(row);
    });

    // 3. Shared Bottom Log Scale Axis Row
    const axisRow = document.createElement("div");
    axisRow.className = "fp-axis-row";
    axisRow.innerHTML = `
      <div style="font-size:11px; color:var(--ink-muted); font-weight:600;">${isFa ? `مجموع ${fmtInt(rows.length)} برآورد نمایش داده شده (روی هر ردیف کلیک کنید)` : `${rows.length} estimates shown (click any row for full reference)`}</div>
      <div class="fp-axis-svg"></div>
      <div style="font-size:10.5px; color:var(--ink-muted); text-align:${isFa ? "left" : "right"};">${isFa ? "مقیاس لگاریتمی · خط‌چین = ۱" : "Log scale · Dashed = 1.0"}</div>`;
    container.appendChild(axisRow);

    const axisSvg = d3
      .select(axisRow.querySelector(".fp-axis-svg"))
      .append("svg")
      .attr("viewBox", `0 0 ${svgW} 38`)
      .attr("preserveAspectRatio", "xMidYMid meet");
    axisSvg.append("line").attr("x1", padX).attr("x2", svgW - padX).attr("y1", 6).attr("y2", 6).attr("stroke", COL.ink).attr("stroke-width", 1.5);
    tickVals.forEach((tv) => {
      axisSvg.append("line").attr("x1", x(tv)).attr("x2", x(tv)).attr("y1", 6).attr("y2", 12).attr("stroke", COL.ink);
      axisSvg.append("text")
        .attr("x", x(tv)).attr("y", 27)
        .attr("text-anchor", "middle")
        .attr("font-family", isFa ? "IRANSans, sans-serif" : "JetBrains Mono, monospace")
        .attr("font-size", 11).attr("font-weight", tv === 1 ? 800 : 600)
        .attr("fill", tv === 1 ? COL.ink : COL.inkMuted)
        .text(isFa ? faNum(tv) : tv);
    });
  }

  /* ================= TAB 4: EPIDEMIOLOGY & TOOLS ================= */
  function renderEpiTab() {
    const wordsK = Math.round(Number(SC.words_extracted || S.unique_words_extracted || 0) / 1000);
    const kpis = [
      { label: T("heroStudies"), value: fmtInt(SC.total), sub: `${fmtInt(RC.total)} ${T("recordLabel")} · ${fmtInt(S.preprint_dup_count)} ${LANG === "fa" ? "پیش‌چاپ تکراری ادغام‌شده" : "duplicate preprints merged"}`, color: COL.ink, action: "unique", count: SC.total },
      { label: T("heroFT"), value: `${fmtInt(SC.fulltext)} / ${fmtInt(SC.total)}`, sub: `${fmtPctNum(S.study_fulltext_pct)} · ${fmtInt(wordsK)}k ${LANG === "fa" ? "کلمه" : "words"}`, color: COL.teal, action: "fulltext", count: SC.fulltext },
      { label: "Open Access", value: fmtPctNum(S.study_oa_pct), sub: `${fmtInt(SC.oa)} / ${fmtInt(SC.total)} OA · ${fmtInt(SC.pmc)} PMC`, color: COL.navy, action: "oa", count: SC.oa },
      { label: "PubMed", value: fmtInt(SC.pmid), sub: `${fmtPctNum(S.study_pmid_pct)} · ${fmtInt(SC.total)} ${LANG === "fa" ? "مطالعه" : "studies"}`, color: COL.gold, action: "pmid", count: SC.pmid },
      { label: T("statCit"), value: fmtInt(S.total_citations), sub: `${LANG === "fa" ? "میانه" : "Med"} ${fmtInt(S.median_citations)} · ${LANG === "fa" ? "بیشینه" : "Max"} ${fmtInt(S.max_citations)} · ${fmtInt(SC.total)} ${LANG === "fa" ? "مطالعه" : "studies"}`, color: COL.accent, action: "cited", count: (SID.cited || []).length },
      { label: T("statMedN"), value: fmtInt(S.median_cohort_n), sub: `${LANG === "fa" ? "بیشینه" : "Max"} ${fmtInt(S.max_cohort_n)} · ${LANG === "fa" ? "n استخراج‌شده" : "extracted n"}`, color: COL.plum, action: "unique", count: SC.total },
    ];
    const kg = document.getElementById("epi-kpi-grid");
    kg.innerHTML = kpis.map((k) => `<div class="kpi-card" style="--kpi-accent:${k.color};"><div class="kpi-label">${esc(k.label)}</div><div class="kpi-value">${esc(k.value)}</div><div class="kpi-footer"><span class="kpi-sub">${esc(k.sub)}</span><button class="ref-btn" data-ek="${k.action}" aria-label="${esc(k.label)} — ${esc(T("refsBtn"))}">${REF_ICON} ${fmtInt(k.count)}</button></div></div>`).join("");
    kg.querySelectorAll("[data-ek]").forEach((b) => b.addEventListener("click", () => { const r = resolveRefAction(b.dataset.ek); openRefDrawer(r.title, r.ids); }));

    const statusCount = (year, status) => (year.article_ids || []).filter((id) => { const a = ARTICLE_MAP.get(id); return a && a.extraction_status === status; }).length;

    const cTime = initChart("chart-timeline");
    if (cTime) {
      const ys = DATA.year_stats;
      setCardCopy("chart-timeline", T("timelineTitle"), T("timelineSub", { total: fmtInt(SC.total) }));
      setOpt(cTime, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        legend: { bottom: 0, type: "scroll", textStyle: { fontSize: 11 } },
        grid: { left: 44, right: 48, top: 20, bottom: 52 },
        xAxis: { type: "category", data: ys.map((y) => fmtYear(y.year)) },
        yAxis: [{ type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } }, { type: "value", axisLabel: { formatter: (v) => faNum(v) }, splitLine: { show: false } }],
        series: [
          { name: T("badgeFT"), type: "bar", stack: "a", itemStyle: { color: COL.teal }, data: ys.map((y) => y.fulltext_count) },
          { name: T("badgeAbs"), type: "bar", stack: "a", itemStyle: { color: COL.gold }, data: ys.map((y) => statusCount(y, "ABSTRACT_ONLY")) },
          { name: T("badgeMeta"), type: "bar", stack: "a", itemStyle: { color: COL.grey, borderRadius: [4, 4, 0, 0] }, data: ys.map((y) => statusCount(y, "METADATA_ONLY")) },
          { name: T("statCit"), type: "line", yAxisIndex: 1, smooth: true, lineStyle: { color: COL.accent, width: 2.5 }, itemStyle: { color: COL.accent }, data: ys.map((y) => y.citations) },
        ],
      });
      cTime.on("click", (p) => { const y = ys[p.dataIndex]; if (y) openRefDrawer(`${fmtYear(y.year)} (${fmtInt(y.count)})`, y.article_ids); });
    }

    const cExt = initChart("chart-extraction");
    if (cExt) {
      const cm = { FULLTEXT_XML: COL.tealStrong, FULLTEXT_PDF: COL.teal, ABSTRACT_ONLY: COL.gold, METADATA_ONLY: COL.grey };
      const extStats = DATA.study_extraction_stats || DATA.extraction_stats;
      const items = extStats.map((e) => ({ name: trExt(e.status), raw: e, value: e.count, itemStyle: { color: cm[e.status] || COL.grey } }));
      setCardCopy("chart-extraction", T("extDonutTitle", { total: fmtInt(SC.total) }), T("extDonutSub"));
      setOpt(cExt, {
        aria: { enabled: true, decal: { show: true } },
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "item", formatter: (p) => `${p.name}: <b>${fmtInt(p.value)}</b> (${faNum(p.percent + "%")})` },
        legend: { bottom: 0, type: "scroll", textStyle: { fontSize: 11 } },
        series: [{ type: "pie", radius: ["44%", "72%"], center: ["50%", "44%"], itemStyle: { borderRadius: 5, borderColor: COL.white, borderWidth: 2 }, label: { formatter: (p) => `${p.name}\n${fmtInt(p.value)}`, fontSize: 11 }, data: items }],
      });
      cExt.on("click", (p) => { const r = p.data.raw; if (r) openRefDrawer(trExt(r.status), r.article_ids); });
    }

    const cTools = initChart("chart-tools");
    if (cTools) {
      const ts = [...DATA.screening_tools_stats].slice(0, 14).reverse();
      setCardCopy("chart-tools", T("toolsTitle"), T("toolsSub"));
      setOpt(cTools, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        grid: { left: LANG === "fa" ? 36 : 140, right: LANG === "fa" ? 140 : 36, top: 14, bottom: 26 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: ts.map((t) => t.tool), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11.5, fontWeight: 600 } },
        series: [{ type: "bar", barWidth: 18, data: ts.map((t, i) => ({ value: t.count, itemStyle: { color: PALETTE[i % PALETTE.length], borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] } })), label: { show: true, position: LANG === "fa" ? "left" : "right", formatter: (p) => fmtInt(p.value), fontFamily: fontFam(), fontSize: 11 } }],
      });
      cTools.on("click", (p) => { const t = ts[p.dataIndex]; if (t) openRefDrawer(`${t.tool} (${fmtInt(t.count)})`, t.article_ids); });
    }

    const cDes = initChart("chart-designs");
    if (cDes) {
      const ds = [...DATA.design_stats].reverse();
      setCardCopy("chart-designs", T("designsTitle"), T("designsSub", { total: fmtInt(SC.total) }));
      const countStatus = (d, status) => (d.article_ids || []).filter((id) => { const a = ARTICLE_MAP.get(id); return a && a.extraction_status === status; }).length;
      setOpt(cDes, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        legend: { bottom: 0, type: "scroll", textStyle: { fontSize: 11 } },
        grid: { left: LANG === "fa" ? 36 : 190, right: LANG === "fa" ? 190 : 36, top: 14, bottom: 46 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: ds.map((d) => trDesign(d.design)), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11 } },
        series: [
          { name: T("badgeFT"), type: "bar", stack: "s", barWidth: 18, itemStyle: { color: COL.navy }, data: ds.map((d) => d.fulltext_count) },
          { name: T("badgeAbs"), type: "bar", stack: "s", barWidth: 18, itemStyle: { color: COL.navy100 }, data: ds.map((d) => countStatus(d, "ABSTRACT_ONLY")) },
          { name: T("badgeMeta"), type: "bar", stack: "s", barWidth: 18, itemStyle: { color: COL.grey, borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] }, data: ds.map((d) => countStatus(d, "METADATA_ONLY")) },
        ],
      });
      cDes.on("click", (p) => { const d = ds[p.dataIndex]; if (d) openRefDrawer(trDesign(d.design), d.article_ids); });
    }

    const cDb = initChart("chart-databases");
    if (cDb) {
      const dbs = [...(DATA.study_db_coverage || DATA.db_coverage)].reverse();
      setCardCopy("chart-databases", T("dbTitle", { total: fmtInt(SC.total) }), T("dbSub"));
      setOpt(cDb, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        grid: { left: LANG === "fa" ? 40 : 130, right: LANG === "fa" ? 130 : 40, top: 14, bottom: 26 },
        xAxis: { type: "value", max: SC.total, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: dbs.map((d) => d.database), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontWeight: 600 } },
        series: [{ type: "bar", barWidth: 20, data: dbs.map((d, i) => ({ value: d.count, itemStyle: { color: PALETTE[i % PALETTE.length], borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] } })), label: { show: true, position: LANG === "fa" ? "left" : "right", formatter: (p) => `${fmtInt(p.value)}/${fmtInt(SC.total)}`, fontFamily: fontFam(), fontSize: 10.5 } }],
      });
      cDb.on("click", (p) => { const d = dbs[p.dataIndex]; if (d) openRefDrawer(d.database, d.article_ids); });
    }

    const cJ = initChart("chart-journals");
    if (cJ) {
      const js = DATA.journal_stats.slice(0, 10).reverse();
      setCardCopy("chart-journals", T("journalsTitle"), T("journalsSub", { total: fmtInt(SC.total) }));
      const countStatus = (j, status) => (j.article_ids || []).filter((id) => { const a = ARTICLE_MAP.get(id); return a && a.extraction_status === status; }).length;
      setOpt(cJ, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        legend: { bottom: 0, type: "scroll", textStyle: { fontSize: 11 } },
        grid: { left: LANG === "fa" ? 30 : 205, right: LANG === "fa" ? 205 : 30, top: 14, bottom: 46 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: js.map((j) => (j.journal.length > 30 ? j.journal.slice(0, 28) + "…" : j.journal)), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 10.5 } },
        series: [
          { name: T("badgeFT"), type: "bar", stack: "j", barWidth: 16, itemStyle: { color: COL.teal }, data: js.map((j) => j.fulltext_count) },
          { name: T("badgeAbs"), type: "bar", stack: "j", barWidth: 16, itemStyle: { color: COL.gold }, data: js.map((j) => countStatus(j, "ABSTRACT_ONLY")) },
          { name: T("badgeMeta"), type: "bar", stack: "j", barWidth: 16, itemStyle: { color: COL.grey, borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] }, data: js.map((j) => countStatus(j, "METADATA_ONLY")) },
        ],
      });
      cJ.on("click", (p) => { const j = js[p.dataIndex]; if (j) openRefDrawer(j.journal, j.article_ids); });
    }
  }

  /* ================= TAB 5: D3 NETWORK & SCATTER ================= */
  function renderNetworkTab() {
    renderD3Network();
    renderD3Scatter();
  }

  function networkToggleLabel() {
    const on = state.showNetworkKeywords;
    if (LANG === "fa") return on ? "پنهان کردن کلیدواژه‌ها" : "نمایش کلیدواژه‌ها";
    return on ? "Hide keywords" : "Show keywords";
  }

  function renderD3Network() {
    const container = document.getElementById("d3-network");
    container.innerHTML = "";
    if (typeof d3 === "undefined") return;
    if (d3NetworkSim) { d3NetworkSim.stop(); d3NetworkSim = null; }
    const width = container.clientWidth || 960;
    const height = container.clientHeight || 500;
    const allNodes = DATA.network.nodes;
    const allLinks = DATA.network.links;
    const kpiNodes = allNodes.filter((n) => n.group === "kpi");
    let nodes, links;
    if (state.showNetworkKeywords) {
      const kwNodes = allNodes.filter((n) => n.group === "keyword").sort((a, b) => b.count - a.count).slice(0, 12);
      const keep = new Set([...kpiNodes, ...kwNodes].map((n) => n.id));
      nodes = [...kpiNodes, ...kwNodes].map((d) => ({ ...d, displayLabel: d.group === "kpi" ? kpiLabel(d.id.replace("kpi:", ""), "short") : d.label }));
      links = allLinks.filter((l) => keep.has(l.source) && keep.has(l.target)).map((l) => ({ ...l }));
    } else {
      nodes = kpiNodes.map((d) => ({ ...d, displayLabel: kpiLabel(d.id.replace("kpi:", ""), "short") }));
      links = allLinks.filter((l) => l.kind === "kpi-kpi").map((l) => ({ ...l }));
    }
    if (!nodes.length) {
      container.innerHTML = `<div class="empty-state">${esc(T("noData"))}</div>`;
      return;
    }
    container.setAttribute("role", "img");
    container.setAttribute("aria-label", `${T("netTitle")} — ${state.showNetworkKeywords ? (LANG === "fa" ? "شامل کلیدواژه‌ها" : "including keywords") : (LANG === "fa" ? "فقط محورهای سالمندی" : "KPI pillars only")}`);

    const svg = d3.select(container).append("svg").attr("dir", "ltr").attr("viewBox", [0, 0, width, height]).style("width", "100%").style("height", "100%");
    const g = svg.append("g");
    svg.call(d3.zoom().scaleExtent([0.45, 3]).on("zoom", (e) => g.attr("transform", e.transform)));
    const tooltip = document.getElementById("d3-tooltip");

    const link = g.append("g").selectAll("line").data(links).join("line")
      .attr("stroke", (d) => (d.kind === "kpi-kpi" ? COL.accent : COL.borderStrong))
      .attr("stroke-opacity", (d) => (d.kind === "kpi-kpi" ? 0.42 : 0.22))
      .attr("stroke-width", (d) => Math.max(1, Math.min(5, d.weight * 0.7)));
    const rScale = d3.scaleSqrt().domain([1, d3.max(nodes, (d) => d.count) || 10]).range(state.showNetworkKeywords ? [7, 24] : [12, 32]);
    const adj = new Set();
    links.forEach((l) => { adj.add(`${l.source}|${l.target}`); adj.add(`${l.target}|${l.source}`); });

    const node = g.append("g").selectAll("g").data(nodes).join("g").style("cursor", "pointer")
      .call(d3.drag()
        .on("start", (e, d) => { if (!e.active) sim.alphaTarget(0.25).restart(); d.fx = d.x; d.fy = d.y; })
        .on("drag", (e, d) => { d.fx = e.x; d.fy = e.y; })
        .on("end", (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }));
    node.append("circle").attr("r", (d) => (d.group === "kpi" ? rScale(d.count) + (state.showNetworkKeywords ? 5 : 0) : Math.max(6, rScale(d.count) * 0.6))).attr("fill", (d) => d.color).attr("stroke", COL.white).attr("stroke-width", (d) => (d.group === "kpi" ? 2.5 : 1.5));
    node.append("text").text((d) => d.displayLabel).attr("dy", (d) => (d.group === "kpi" ? rScale(d.count) + (state.showNetworkKeywords ? 18 : 22) : rScale(d.count) * 0.6 + 12)).attr("text-anchor", "middle").attr("font-size", (d) => (d.group === "kpi" ? "12px" : "9.5px")).attr("font-weight", (d) => (d.group === "kpi" ? "700" : "500")).attr("fill", COL.ink).attr("stroke", COL.white).attr("stroke-width", 3).attr("paint-order", "stroke").attr("stroke-linejoin", "round").style("pointer-events", "none");

    node.on("mouseenter", (e, d) => {
      tooltip.style.display = "block";
      const unit = d.group === "kpi" ? (LANG === "fa" ? "مطالعه اختصاصی" : "dedicated studies") : (LANG === "fa" ? "مقاله" : "papers");
      tooltip.innerHTML = `<strong>${esc(d.displayLabel)}</strong><br/><b>${fmtInt(d.count)}</b> ${esc(unit)}`;
      link.attr("stroke-opacity", (l) => (l.source.id === d.id || l.target.id === d.id ? 0.94 : 0.08));
      node.attr("opacity", (n) => (n.id === d.id || adj.has(`${d.id}|${n.id}`) ? 1 : 0.24));
    }).on("mousemove", (e) => { tooltip.style.left = `${e.clientX + 14}px`; tooltip.style.top = `${e.clientY + 14}px`; })
      .on("mouseleave", () => { tooltip.style.display = "none"; link.attr("stroke-opacity", (l) => (l.kind === "kpi-kpi" ? 0.42 : 0.22)); node.attr("opacity", 1); })
      .on("click", (e, d) => { e.stopPropagation(); openRefDrawer(`${d.displayLabel} (${d.article_ids.length})`, d.article_ids); });

    const sim = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id((d) => d.id).distance((d) => (d.kind === "kpi-kpi" ? (state.showNetworkKeywords ? 145 : 175) : 82)).strength((d) => (d.kind === "kpi-kpi" ? 0.22 : 0.32)))
      .force("charge", d3.forceManyBody().strength((d) => (d.group === "kpi" ? (state.showNetworkKeywords ? -480 : -760) : -130)))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("x", d3.forceX(width / 2).strength(0.04))
      .force("y", d3.forceY(height / 2).strength(0.04))
      .force("collide", d3.forceCollide().radius((d) => (d.group === "kpi" ? rScale(d.count) + (state.showNetworkKeywords ? 30 : 44) : 22)));
    sim.on("tick", () => {
      link.attr("x1", (d) => d.source.x).attr("y1", (d) => d.source.y).attr("x2", (d) => d.target.x).attr("y2", (d) => d.target.y);
      node.attr("transform", (d) => `translate(${Math.max(50, Math.min(width - 50, d.x))},${Math.max(36, Math.min(height - 36, d.y))})`);
    });
    d3NetworkSim = sim;
    const toggle = document.getElementById("btn-toggle-network-keywords");
    if (toggle) { toggle.setAttribute("aria-pressed", state.showNetworkKeywords ? "true" : "false"); toggle.textContent = networkToggleLabel(); }
  }

  function renderD3Scatter() {
    const el = document.getElementById("d3-scatter");
    el.innerHTML = "";
    if (typeof d3 === "undefined") return;
    const pts = DATA.articles.filter((a) => !a.is_duplicate_study && a.sample_size && a.sample_size >= 30);
    const width = el.clientWidth || 960;
    const height = el.clientHeight || 410;
    const margin = { top: 28, right: 34, bottom: 52, left: 60 };
    const iw = width - margin.left - margin.right;
    const ih = height - margin.top - margin.bottom;
    const svg = d3.select(el).append("svg").attr("dir", "ltr").attr("viewBox", [0, 0, width, height]).style("width", "100%").style("height", "100%");
    const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
    const x = d3.scaleLog().domain([Math.max(25, d3.min(pts, (d) => d.sample_size) * 0.8), d3.max(pts, (d) => d.sample_size) * 1.25]).range([0, iw]).nice();
    const y = d3.scaleLinear().domain([0, (d3.max(pts, (d) => d.cited_by_count) || 5) + 3]).range([ih, 0]).nice();
    g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6, ",.0f"));
    g.append("g").call(d3.axisLeft(y).ticks(6));
    g.append("g").attr("stroke", COL.borderSoft).attr("stroke-dasharray", "3,3").call(d3.axisLeft(y).tickSize(-iw).tickFormat("")).select(".domain").remove();
    g.append("text").attr("x", iw / 2).attr("y", ih + 43).attr("text-anchor", "middle").attr("font-size", 12).attr("fill", COL.inkMuted).text(LANG === "fa" ? "حجم نمونه (n، مقیاس لگاریتمی)" : "Sample size (n, log scale)");
    g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -43).attr("text-anchor", "middle").attr("font-size", 12).attr("fill", COL.inkMuted).text(LANG === "fa" ? "تعداد استنادات" : "Citations");
    const tooltip = document.getElementById("d3-tooltip");
    g.selectAll(".sp").data(pts).join("path")
      .attr("transform", (d) => `translate(${x(d.sample_size)},${y(d.cited_by_count)})`)
      .attr("d", (d) => d3.symbol().type(d.is_fulltext ? d3.symbolCircle : d3.symbolDiamond).size(135)())
      .attr("fill", (d) => (d.is_fulltext ? d.primary_domain_color : COL.white))
      .attr("stroke", (d) => d.primary_domain_color).attr("stroke-width", 2).attr("fill-opacity", 0.86).style("cursor", "pointer")
      .on("mouseenter", (e, d) => {
        tooltip.style.display = "block";
        tooltip.innerHTML = `<div dir="ltr"><strong>${esc(d.article_id)} (${esc(d.year || "")})</strong><br/>${esc(d.title.slice(0, 90))}<br/>n=<b>${d.sample_size.toLocaleString()}</b> · cit=<b>${d.cited_by_count}</b></div>`;
      })
      .on("mousemove", (e) => { tooltip.style.left = `${e.clientX + 14}px`; tooltip.style.top = `${e.clientY + 14}px`; })
      .on("mouseleave", () => (tooltip.style.display = "none"))
      .on("click", (e, d) => openRefDrawer(`${d.article_id}`, [d.article_id], { quotes: d.sample_size_quote ? { [d.article_id]: d.sample_size_quote } : {} }));
  }

  /* ================= TAB 6: EVIDENCE TABLE ================= */
  function renderEvidenceTab() {
    const cMet = initChart("chart-metrics");
    if (cMet) {
      const ms = [...DATA.metric_stats].reverse();
      setCardCopy("chart-metrics", T("metricsChartTitle", { n: fmtInt(FC.unique_study_findings) }), T("metricsChartSub", { local: fmtInt(FC.local_cohort), context: fmtInt(FC.literature_context), dups: fmtInt(FC.duplicate_preprint_findings) }));
      setOpt(cMet, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        grid: { left: LANG === "fa" ? 36 : 170, right: LANG === "fa" ? 170 : 36, top: 14, bottom: 26 },
        xAxis: { type: "value", axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: ms.map((m) => m.metric_type), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11 } },
        series: [{ type: "bar", barWidth: 19, data: ms.map((m, i) => ({ value: m.findings_count, itemStyle: { color: PALETTE[i % PALETTE.length], borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] } })), label: { show: true, position: LANG === "fa" ? "left" : "right", formatter: (p) => fmtInt(p.value), fontFamily: fontFam(), fontSize: 11 } }],
      });
      cMet.on("click", (p) => { const m = ms[p.dataIndex]; if (m) openRefDrawer(m.metric_type, m.article_ids); });
    }
    document.getElementById("quant-summary-pills").innerHTML = `
      <span class="badge badge-navy">${esc(T("uniqueFindings"))}: ${fmtInt(FC.unique_study_findings)}</span>
      <span class="badge badge-local">${esc(T("badgeLocal"))}: ${fmtInt(FC.local_cohort)}</span>
      <span class="badge badge-ctx">${esc(T("badgeCtx"))}: ${fmtInt(FC.literature_context)}</span>
      <span class="badge badge-ft">Forest CI: ${fmtInt(S.forest_plot_count)}</span>
      <span class="badge badge-meta">${LANG === "fa" ? "کنارگذاشته از پیش‌چاپ تکراری" : "Excluded duplicate-preprint findings"}: ${fmtInt(FC.duplicate_preprint_findings)}</span>`;
    renderQuantTable();
  }

  function renderQuantTable() {
    const q = document.getElementById("q-search").value.trim().toLowerCase();
    const dom = document.getElementById("q-domain").value;
    const met = document.getElementById("q-metric").value;
    const origin = document.getElementById("q-origin").value;
    const lvl = document.getElementById("q-level").value;
    const filtered = DATA.quantitative_findings.filter((f) => {
      if (f.is_duplicate_study) return false;
      if (dom && f.kpi_id !== dom) return false;
      if (met && f.metric_type !== met) return false;
      if (origin && f.origin !== origin) return false;
      if (lvl && f.source_level !== lvl) return false;
      if (!q) return true;
      return `${f.finding_id} ${f.article_id} ${f.doi} ${f.domain} ${f.review_note} ${f.metric_type} ${f.value} ${f.evidence_quote}`.toLowerCase().includes(q);
    });
    const mult = state.sort.quant.dir === "asc" ? 1 : -1;
    filtered.sort((a, b) => {
      if (state.sort.quant.key === "value") return ((a.numeric_value ?? -1e9) - (b.numeric_value ?? -1e9)) * mult;
      if (state.sort.quant.key === "year") return ((a.year || 0) - (b.year || 0)) * mult;
      if (state.sort.quant.key === "domain") return kpiLabel(a.kpi_id, "short").localeCompare(kpiLabel(b.kpi_id, "short")) * mult;
      return a.finding_id.localeCompare(b.finding_id) * mult;
    });
    updateSortHeaders("[data-qsort]", state.sort.quant);

    lastFilteredQuant = filtered;
    document.getElementById("quant-count-label").textContent = `${fmtInt(filtered.length)} ${T("estimates")} · ${fmtInt(new Set(filtered.map((x) => x.article_id)).size)} ${T("heroStudies")} · ${fmtInt(FC.unique_study_findings)} ${LANG === "fa" ? "یافته یکتا در کل" : "unique-study findings overall"}`;
    const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
    if (state.page.quant > totalPages) state.page.quant = totalPages;
    const slice = filtered.slice((state.page.quant - 1) * PAGE_SIZE, state.page.quant * PAGE_SIZE);
    const tbody = document.getElementById("quant-tbody");
    tbody.innerHTML = slice.length
      ? slice.map((f) => `
        <tr>
          <td class="mono" style="white-space:nowrap;">${esc(f.finding_id)}<br/><span style="font-size:10px; color:var(--ink-muted);">${esc(f.article_id)} · ${esc(f.year || "")}</span></td>
          <td style="white-space:nowrap;"><span class="badge badge-navy" dir="ltr">${esc(f.metric_type)}</span><div class="mono" style="font-size:14px; font-weight:700; margin-top:4px;" dir="ltr">${esc(f.value)}</div></td>
          <td class="mono" style="font-size:11px; white-space:nowrap;" dir="ltr">${f.ci_95 ? `CI: ${esc(f.ci_95)}<br/>` : ""}${f.p_value ? esc(f.p_value) : "—"}</td>
          <td><div style="font-size:11.5px; font-weight:600;">${esc(kpiLabel(f.kpi_id, "short"))}</div><div style="margin-top:4px; display:flex; gap:4px; flex-wrap:wrap;"><span class="badge ${f.origin === "LOCAL_COHORT" ? "badge-local" : "badge-ctx"}">${esc(f.origin === "LOCAL_COHORT" ? T("badgeLocal") : T("badgeCtx"))}</span><span class="badge ${f.source_level === "FULL_TEXT" ? "badge-ft" : "badge-abs"}">${esc(f.source_level === "FULL_TEXT" ? T("badgeFT") : T("badgeAbs"))}</span></div></td>
          <td class="quote-cell">
            <div class="ev-en-orig" lang="en" dir="ltr"><strong>${esc(f.review_note)}</strong></div>
            <div class="ev-en-orig">${esc(decodeEntities(f.evidence_quote))}</div>
          </td>
          <td><button class="ref-btn" data-fref="${esc(f.finding_id)}">${REF_ICON} ${esc(T("colRef"))}</button></td>
        </tr>`).join("")
      : `<tr><td colspan="6" class="empty-state">${esc(T("noData"))}</td></tr>`;
    tbody.querySelectorAll("[data-fref]").forEach((btn) => btn.addEventListener("click", () => {
      const f = FINDING_MAP.get(btn.dataset.fref);
      if (f) openRefDrawer(`${f.finding_id} — ${f.value}`, [f.article_id], { quotes: { [f.article_id]: f.evidence_quote } });
    }));
    renderPager("quant-pager", state.page.quant, totalPages, filtered.length, (p) => { state.page.quant = p; renderQuantTable(); });
  }

  /* ================= TAB 7: TAKEAWAYS & LIBRARY ================= */
  function renderLibraryTab() {
    renderTakeawaysList();
    renderLibraryTable();
    const issues = [];
    (DATA.duplicates || []).forEach((d) => issues.push({ type: "DOI Duplicate", val: d.doi, loc: d.duplicate_at, detail: d.first_seen }));
    (DATA.preprint_duplicates || []).forEach((p) => issues.push({ type: "Preprint Pair", val: `${p.duplicate_article_id} → ${p.primary_article_id}`, loc: p.duplicate_doi, detail: p.title }));
    (DATA.invalid_rows || []).forEach((i) => issues.push({ type: "Invalid DOI", val: i.raw_value, loc: `${i.source_file}:R${i.row}`, detail: i.reason }));
    document.getElementById("issues-list").innerHTML = issues.map((x) => `<div class="issue-item"><div class="badge badge-accent" style="margin-bottom:4px;">${esc(x.type)}</div><div class="mono" style="font-size:11.5px; font-weight:700;" dir="ltr">${esc(x.val)}</div><div style="font-size:11px; color:var(--ink-muted); margin-top:3px;" dir="ltr">${esc(x.loc)} · ${esc(x.detail)}</div></div>`).join("");
  }

  function renderTakeawaysList() {
    const q = document.getElementById("t-search").value.trim().toLowerCase();
    const dom = document.getElementById("t-domain").value;
    const lvl = document.getElementById("t-level").value;
    const list = DATA.policy_takeaways.filter((t) => {
      if (dom && t.kpi_id !== dom) return false;
      if (lvl && t.source_level !== lvl) return false;
      if (!q) return true;
      const faSum = (window.translateTakeawayFa ? window.translateTakeawayFa(t) : "").toLowerCase();
      return `${t.statement} ${t.domain} ${t.article_id} ${(t.signals || []).join(" ")} ${faSum}`.toLowerCase().includes(q);
    });
    const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
    if (state.page.libTake > totalPages) state.page.libTake = totalPages;
    const slice = list.slice((state.page.libTake - 1) * PAGE_SIZE, state.page.libTake * PAGE_SIZE);

    document.getElementById("takeaway-count-label").textContent = `${fmtInt(list.length)} (${fmtInt(PAGE_SIZE)} / ${LANG === "fa" ? "صفحه" : "page"})`;
    const grid = document.getElementById("takeaways-grid");
    grid.innerHTML = slice.length
      ? slice.map((t) => {
          const faText = window.translateTakeawayFa ? window.translateTakeawayFa(t) : "";
          return `
          <div class="takeaway-card">
            <div style="display:flex; justify-content:space-between; gap:8px; flex-wrap:wrap; align-items:center;">
              <span class="badge badge-navy">${esc(kpiLabel(t.kpi_id, "short"))}</span>
              <span class="badge ${t.source_level === "FULL_TEXT" ? "badge-ft" : "badge-abs"}">${esc(t.source_level === "FULL_TEXT" ? T("badgeFT") : T("badgeAbs"))}</span>
            </div>
            <div class="takeaway-bilingual-fa">${esc(faText)}</div>
            <div class="takeaway-bilingual-en">"${esc(t.statement)}"</div>
            <div class="takeaway-meta">
              <div>${(t.signals || []).slice(0, 4).map((sg) => `<span class="signal-tag" dir="ltr">${esc(sg)}</span>`).join("")}</div>
              <button class="ref-btn" data-tref="${esc(t.takeaway_id)}">${REF_ICON} ${esc(t.article_id)}</button>
            </div>
          </div>`;
        }).join("")
      : `<div class="empty-state" style="grid-column:1/-1;">${esc(T("noData"))}</div>`;
    grid.querySelectorAll("[data-tref]").forEach((btn) => btn.addEventListener("click", () => {
      const t = TAKEAWAY_MAP.get(btn.dataset.tref);
      if (t) openRefDrawer(`${t.takeaway_id}`, [t.article_id], { quotes: { [t.article_id]: t.statement } });
    }));
    renderPager("takeaways-pager", state.page.libTake, totalPages, list.length, (p) => { state.page.libTake = p; renderTakeawaysList(); });
  }

  function renderLibraryTable() {
    const q = document.getElementById("l-search").value.trim().toLowerCase();
    const dom = document.getElementById("l-domain").value;
    const st = document.getElementById("l-status").value;
    let list = DATA.articles.filter((a) => {
      if (dom && a.primary_domain_id !== dom) return false;
      if (st === "FULLTEXT" && !a.is_fulltext) return false;
      if (st === "ABSTRACT_ONLY" && a.extraction_status !== "ABSTRACT_ONLY") return false;
      if (st === "METADATA_ONLY" && a.extraction_status !== "METADATA_ONLY") return false;
      if (st === "UNIQUE_ONLY" && a.is_duplicate_study) return false;
      if (!q) return true;
      return `${a.article_id} ${a.doi} ${a.title} ${(a.authors || []).join(" ")} ${a.journal} ${a.primary_domain_label} ${(a.screening_tools || []).join(" ")}`.toLowerCase().includes(q);
    });
    const mult = state.sort.library.dir === "asc" ? 1 : -1;
    list = [...list].sort((a, b) => {
      if (state.sort.library.key === "citations") return (a.cited_by_count - b.cited_by_count) * mult;
      if (state.sort.library.key === "year") return ((a.year || 0) - (b.year || 0)) * mult;
      if (state.sort.library.key === "sample") return ((a.sample_size || 0) - (b.sample_size || 0)) * mult;
      if (state.sort.library.key === "findings") return (a.quant_findings_count - b.quant_findings_count) * mult;
      if (state.sort.library.key === "title") return (a.title || "").localeCompare(b.title || "") * mult;
      if (state.sort.library.key === "domain") return kpiLabel(a.primary_domain_id, "short").localeCompare(kpiLabel(b.primary_domain_id, "short")) * mult;
      return a.article_id.localeCompare(b.article_id) * mult;
    });
    updateSortHeaders("[data-lsort]", state.sort.library);
    syncLibrarySortSelect();

    lastFilteredLib = list;
    const totalPages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
    if (state.page.library > totalPages) state.page.library = totalPages;
    const slice = list.slice((state.page.library - 1) * PAGE_SIZE, state.page.library * PAGE_SIZE);

    document.getElementById("lib-count-label").textContent = `${fmtInt(list.length)}/${fmtInt(DATA.articles.length)} ${LANG === "fa" ? "رکورد" : "records"} (${fmtInt(SC.total)} ${T("heroStudies")})`;
    document.getElementById("lib-tbody").innerHTML = slice.length
      ? slice.map((a) => `
        <tr>
          <td class="mono" style="white-space:nowrap; font-weight:700;">${esc(a.article_id)}${a.is_duplicate_study ? `<br/><span class="badge badge-dup">${esc(T("badgeDup"))} ${esc(a.duplicate_of)}</span>` : ""}</td>
          <td dir="ltr" style="text-align:left;">
            <div style="font-weight:600; color:var(--ink);">${esc(a.title)}</div>
            ${window.translateEvidenceFa ? `<div style="direction:rtl; text-align:right; font-family:IRANSans,sans-serif; font-size:11px; color:var(--teal); margin:2px 0;">${esc(window.translateEvidenceFa(a.title, { isTitle: true }))}</div>` : ""}
            <div style="font-size:11px; color:var(--ink-muted);">${esc(a.first_author)} · <span class="mono">${esc(a.doi)}</span></div>
          </td>
          <td style="white-space:nowrap;"><div class="mono" style="font-weight:600;">${esc(fmtYear(a.year))}</div><div style="font-size:11px; color:var(--ink-muted); max-width:170px; white-space:normal;" dir="ltr">${esc(a.journal)}</div></td>
          <td><span class="badge badge-navy">${esc(kpiLabel(a.primary_domain_id, "short"))}</span><div style="font-size:11px; color:var(--ink-muted); margin-top:4px;">${esc(trDesign(a.study_design))}</div></td>
          <td style="white-space:nowrap;">${statusBadge(a)}<div class="mono" style="font-size:11px; color:var(--ink-muted); margin-top:4px;">${a.sample_size ? `n=${fmtInt(a.sample_size)}` : "n=—"}</div></td>
          <td class="mono" style="font-weight:700;">${fmtInt(a.cited_by_count)}</td>
          <td><div style="margin-bottom:4px;"><button class="ref-btn" data-lref="${esc(a.article_id)}">${REF_ICON} ${esc(T("colRef"))}</button></div><div dir="ltr">${sourceLinksHtml(a)}</div></td>
        </tr>`).join("")
      : `<tr><td colspan="7" class="empty-state">${esc(T("noData"))}</td></tr>`;
    document.querySelectorAll("#lib-tbody [data-lref]").forEach((btn) => btn.addEventListener("click", () => openRefDrawer(btn.dataset.lref, [btn.dataset.lref])));
    renderPager("lib-pager", state.page.library, totalPages, list.length, (p) => { state.page.library = p; renderLibraryTable(); });
  }

  /* ================= METHODS & DEFINITIONS ================= */
  function renderMethodsTab() {
    const grid = document.getElementById("methods-grid");
    if (!grid) return;
    const isFa = LANG === "fa";
    const date = fmtDate(DATA.generated_at);
    const pct = (num, den) => (den ? `${fmtInt(num)} / ${fmtInt(den)} · ${fmtPctNum((num / den) * 100)}` : "—");
    const statuses = [
      ["fulltext", T("badgeFT")],
      ["abstract_only", T("badgeAbs")],
      ["metadata_only", T("badgeMeta")],
    ];
    const accessRows = statuses.map(([key, label]) => `<tr><td>${esc(label)}</td><td>${esc(pct(RC[key], RC.total))}</td><td>${esc(pct(SC[key], SC.total))}</td></tr>`).join("");
    const tierCounts = ["Strong", "Moderate", "Emerging", "Limited", "Evidence Gap"].map((t) => `${trTier(t)}: ${fmtInt(DATA.kpi_scorecard.filter((k) => k.evidence_tier === t).length)}`).join(" · ");
    const defs = isFa
      ? [
          ["مطالعه یکتا", "رکورد DOI پس از ادغام پیش‌چاپ‌های تکراری (جمعیت پیش‌فرض تحلیل سطح مطالعه؛ N=64)."],
          ["رکورد DOI", "هر DOI معتبر یکتا در فایل ورودی (N=68)."],
          ["مطالعه اختصاصی", "عنوان مقاله با الگوی KPI تطبیق دارد؛ شمارش‌ها میان محورها هم‌پوشانی دارند."],
          ["اشاره به محور", "عنوان یا متن مقاله با الگوی KPI تطبیق دارد."],
          ["شیوع سرصفحه", "هر برآورد مربوط به یک نمونه یا زیرگروه مشخص است. جدول ۱ مقاله ART-014 تعداد افراد در هر دو آزمون شناختی را تأیید می‌کند. نتایج تجمیع نشده‌اند."],
          ["یافته کوهورت محلی", "یافته مربوط به نمونه همان مطالعه، نه نقل از ادبیات دیگر."],
          ["زمینه ادبیات", "یافته نقل‌شده از مطالعات دیگر؛ در جدول شواهد از کوهورت محلی تفکیک شده است."],
          ["متن کامل به‌دست‌نیامده", "خط لوله خودکار متن کامل را دریافت نکرده است؛ نه اینکه مقاله در جای دیگری موجود نیست."],
        ]
      : [
          ["Unique study", "DOI record after merging duplicate preprints (default study-level population; N=64)."],
          ["DOI record", "One unique valid DOI in the input workbook (N=68)."],
          ["Dedicated study", "The title matches a KPI pattern; counts overlap across KPIs."],
          ["Any mention", "The title or body matches a KPI pattern."],
          ["Headline prevalence", "Each estimate covers one sample or named subgroup. ART-014 Table 1 confirms the cognitive screening counts. No pooling."],
          ["Local-cohort finding", "A finding about the study's own sample, not a quote from external literature."],
          ["Literature context", "A finding quoted from other studies; separated from local cohort in the evidence table."],
          ["Full text not retrieved", "The automated pipeline did not retrieve the full text; this does not mean it is unavailable elsewhere."],
        ];
    const defRows = defs.map(([k, v]) => `<tr><td><strong>${esc(k)}</strong></td><td>${esc(v)}</td></tr>`).join("");
    const rules = isFa
      ? [
          "۰ مطالعه اختصاصی ← شکاف شواهد",
          "≥۶ مطالعه اختصاصی و ≥۳ متن کامل ← قوی",
          "≥۴ مطالعه اختصاصی یا (≥۲ مطالعه با طراحی طولی/مروری و ≥۱ متن کامل) ← متوسط",
          "≥۲ مطالعه اختصاصی ← نوظهور",
          "در غیر این صورت (۱ مطالعه) ← محدود",
        ]
      : [
          "0 dedicated studies → Evidence Gap",
          "≥6 dedicated studies and ≥3 full text → Strong",
          "≥4 dedicated studies OR (≥2 dedicated with longitudinal/review design and ≥1 full text) → Moderate",
          "≥2 dedicated studies → Emerging",
          "Otherwise (1 study) → Limited",
        ];
    const rulesHtml = rules.map((r) => `<li>${esc(r)}</li>`).join("");
    const qualityRows = isFa
      ? [
          ["ردیف تکراری DOI در ورودی", fmtInt(S.duplicate_doi_rows)],
          ["ردیف DOI نامعتبر در ورودی", fmtInt(S.invalid_doi_rows)],
          ["جفت پیش‌چاپ تکراری ادغام‌شده", fmtInt(S.preprint_dup_count)],
          ["یافته‌های کنارگذاشته‌شده از پیش‌چاپ تکراری", fmtInt(FC.duplicate_preprint_findings)],
          ["رکوردهای بدون متن کامل به‌دست‌آمده", `${fmtInt(RC.total - RC.fulltext)} / ${fmtInt(RC.total)}`],
          ["رکوردهای فقط فراداده", `${fmtInt(RC.metadata_only)} / ${fmtInt(RC.total)}`],
        ]
      : [
          ["Duplicate DOI rows in input", fmtInt(S.duplicate_doi_rows)],
          ["Invalid DOI rows in input", fmtInt(S.invalid_doi_rows)],
          ["Duplicate preprint pairs merged", fmtInt(S.preprint_dup_count)],
          ["Findings excluded from duplicate preprints", fmtInt(FC.duplicate_preprint_findings)],
          ["Records without retrieved full text", `${fmtInt(RC.total - RC.fulltext)} / ${fmtInt(RC.total)}`],
          ["Metadata-only records", `${fmtInt(RC.metadata_only)} / ${fmtInt(RC.total)}`],
        ];
    const qualityHtml = qualityRows.map(([k, v]) => `<tr><td>${esc(k)}</td><td class="mono">${esc(v)}</td></tr>`).join("");
    const R3 = DATA.retrieval_round3 || null;
    const r3Records = R3 ? Object.values(R3.records || {}) : [];
    const r3Pmc = r3Records.filter((r) => r.route === "pmc_green_embargo");
    const r3Oa = r3Records.filter((r) => r.route === "publisher_oa_blocked");
    const r3Closed = r3Records.filter((r) => r.route === "closed_no_oa");
    const r3PmcHtml = r3Pmc.map((r) => `<li><span class="mono" dir="ltr">${esc(r.article_id)}</span> — <a href="https://pmc.ncbi.nlm.nih.gov/articles/${esc(r.pmcid)}/" target="_blank" rel="noopener" dir="ltr">${esc(r.pmcid)}</a> — ${esc(fmtDate(r.pmc_release))}</li>`).join("");
    const r3OaHtml = r3Oa.map((r) => {
      const href = r.oa_url || `https://doi.org/${r.doi}`;
      return `<li><span class="mono" dir="ltr">${esc(r.article_id)}</span> <span class="badge badge-navy">${esc(r.oa_status)}</span> — <a href="${esc(href)}" target="_blank" rel="noopener">${esc(T("methodsRetrievalOpen"))}</a></li>`;
    }).join("");
    const r3ClosedHtml = r3Closed.map((r) => `<span class="mono" dir="ltr">${esc(r.article_id)}</span>`).join(", ");
    const r3Card = R3 ? `
      <article class="method-card method-wide" id="methods-retrieval">
        <h3>${esc(T("methodsRetrievalTitle", { date: fmtDate(R3.checked_on) }))}</h3>
        <p>${esc(T("methodsRetrievalNote", { date: fmtDate(R3.checked_on), total: fmtInt(r3Records.length), pmc: fmtInt(r3Pmc.length), oa: fmtInt(r3Oa.length), closed: fmtInt(r3Closed.length) }))}</p>
        <ul>
          <li><strong>${esc(T("methodsRetrievalPmc"))}:</strong><ul>${r3PmcHtml}</ul></li>
          <li><strong>${esc(T("methodsRetrievalOa"))}:</strong><ul>${r3OaHtml}</ul></li>
          <li><strong>${esc(T("methodsRetrievalClosed"))}:</strong> ${r3ClosedHtml}</li>
        </ul>
        <div class="method-badges">
          <a class="btn" href="downloads/retrieval_round3_report.md" download>${esc(T("methodsRetrievalReport"))}</a>
          <a class="btn" href="downloads/retrieval_round3_status.csv" download>${esc(T("methodsRetrievalStatus"))}</a>
          <a class="btn" href="downloads/accuracy_audit_2026-12-22.md" download>${esc(T("methodsRetrievalAudit"))}</a>
        </div>
      </article>` : "";
    const citeText = T("methodsCiteText", { date });
    const orgFa = "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران";
    const orgEn = "Elderly Health Research Center, Tehran University of Medical Sciences";
    grid.innerHTML = `
      <article class="method-card method-wide">
        <h3>${esc(T("methodsPopTitle"))}</h3>
        <p>${esc(T("methodsPopNote"))}</p>
        <table class="method-table">
          <thead><tr><th>${esc(T("methodsMetric"))}</th><th>${esc(isFa ? "رکورد DOI (N=68)" : "DOI records (N=68)")}</th><th>${esc(isFa ? "مطالعه یکتا (N=64)" : "Unique studies (N=64)")}</th></tr></thead>
          <tbody>${accessRows}</tbody>
        </table>
        <div class="method-note">
          <p style="margin:0 0 4px;">${esc(isFa ? "تطبیق جمعیت‌ها (اعداد داخل کادر از چپ به راست خوانده می‌شوند):" : "Population reconciliation (numbers inside the box read left-to-right):")}</p>
          <pre class="eq-block" dir="ltr">${RC.fulltext} + ${RC.abstract_only} + ${RC.metadata_only} = ${RC.total} DOI records
${SC.fulltext} + ${SC.abstract_only} + ${SC.metadata_only} = ${SC.total} unique studies
${FC.all_record_findings} raw findings - ${FC.duplicate_preprint_findings} duplicate-preprint findings = ${FC.reviewed} reviewed
${FC.reviewed} reviewed - ${FC.excluded} excluded = ${FC.unique_study_findings} retained
${FC.local_cohort} local cohort + ${FC.literature_context} literature context = ${FC.unique_study_findings}</pre>
          <p>${esc(T("reviewSummary", { corrected:fmtInt(FC.corrected), kept:fmtInt(FC.unchanged), excluded:fmtInt(FC.excluded), ft:fmtInt(FC.fulltext_evidence), abs:fmtInt(FC.abstract_evidence) }))}</p>
          <p>${esc(T("cachedVersion"))} · <bdi dir="ltr">${S.cached_preprint_ids.map(esc).join(", ")}</bdi></p>
          <a class="btn" href="downloads/finding_review.csv" download>${esc(T("reviewDownload"))}</a>
        </div>
      </article>
      <article class="method-card">
        <h3>${esc(T("methodsDefTitle"))}</h3>
        <table class="method-table"><tbody>${defRows}</tbody></table>
        <p class="method-note">${esc(T("methodsDefNote"))}</p>
      </article>
      <article class="method-card">
        <h3>${esc(T("methodsTierTitle"))}</h3>
        <p>${esc(tierCounts)}</p>
        <ul>${rulesHtml}</ul>
        <p class="method-note">${esc(T("methodsTierNote"))}</p>
      </article>
      <article class="method-card">
        <h3>${esc(T("methodsQualityTitle"))}</h3>
        <table class="method-table"><tbody>${qualityHtml}</tbody></table>
        <p class="method-note">${esc(T("methodsQualityNote"))}</p>
        <div class="method-badges">
          <button class="btn" type="button" data-method-goto="library">${esc(isFa ? "مشاهده گزارش پالایش داده" : "Open data hygiene log")}</button>
          <a class="btn" href="downloads/articles_without_fulltext.xlsx" download>${esc(isFa ? "دریافت فهرست مقالات بدون متن کامل (Excel)" : "Missing-fulltext list (Excel)")}</a>
          <a class="btn" href="downloads/policy_brief_materials.xlsx" download>${esc(isFa ? "دریافت کارپوشه شواهد (Excel)" : "Evidence workbook (Excel)")}</a>
          <a class="btn" href="downloads/policy_brief_summary.md" download>${esc(isFa ? "خلاصه سیاستی (Markdown)" : "Policy brief summary (Markdown)")}</a>
        </div>
      </article>
      ${r3Card}
      <article class="method-card method-wide">
        <h3>${esc(T("methodsOrgTitle"))}</h3>
        <p class="method-org" dir="rtl">${esc(orgFa)}</p>
        <p class="method-org" dir="ltr" style="text-align:left;">${esc(orgEn)}</p>
        <p>${esc(T("methodsOrgNote"))}</p>
        <div class="method-badges">
          <span class="badge badge-navy">${esc(isFa ? "نسخه قرارداد داده" : "Data contract version")}: ${esc(DATA.schema_version || "2.0")}</span>
          <span class="badge badge-ft">${esc(isFa ? "تاریخ تولید" : "Generated")}: ${esc(date)}</span>
          <span class="badge badge-meta">${esc(isFa ? "منابع داده" : "Sources")}: OpenAlex · PubMed · Europe PMC · Crossref · Unpaywall · Semantic Scholar</span>
        </div>
      </article>
      <article class="method-card method-wide">
        <h3>${esc(T("methodsCiteTitle"))}</h3>
        <p>${esc(T("methodsCiteNote"))}</p>
        <div class="method-cite" dir="${isFa ? "rtl" : "ltr"}">${esc(citeText)}</div>
        <div class="method-badges">
          <button class="btn btn-primary" type="button" id="method-copy-cite">${esc(isFa ? "کپی متن استناد" : "Copy citation")}</button>
        </div>
      </article>`;
    grid.querySelectorAll("[data-method-goto]").forEach((b) => b.addEventListener("click", () => activateTab(b.dataset.methodGoto)));
    const copyBtn = document.getElementById("method-copy-cite");
    if (copyBtn) copyBtn.addEventListener("click", () => {
      navigator.clipboard?.writeText(citeText);
      copyBtn.textContent = isFa ? "کپی شد ✓" : "Copied ✓";
      setTimeout(() => { copyBtn.textContent = isFa ? "کپی متن استناد" : "Copy citation"; }, 1500);
    });
  }

  /* ================= BIRJAND COHORT PAGE ================= */
  function renderBirjandMap() {
    const el = document.getElementById("birjand-map");
    if (!el) return;
    el.innerHTML = "";
    const geo = window.BIRJAND_GEOJSON;
    if (!geo || typeof d3 === "undefined") {
      el.innerHTML = `<div class="empty-state">${esc(LANG === "fa" ? "مرز شهری بیرجند بارگذاری نشد." : "Birjand boundary data did not load.")}</div>`;
      return;
    }
    const w = el.clientWidth || 520;
    const h = el.clientHeight || 400;
    if (!w || !h) return;
    const isFa = LANG === "fa";
    const svg = d3.select(el).append("svg")
      .attr("viewBox", [0, 0, w, h])
      .attr("role", "img")
      .attr("aria-label", isFa ? "شکل سه‌بعدی تزئینی مرز شهری بیرجند" : "Decorative 3D extrusion of the Birjand urban boundary")
      .style("width", "100%").style("height", "100%");
    const defs = svg.append("defs");
    const grad = defs.append("linearGradient").attr("id", "birjand-top-grad").attr("x1", "0%").attr("y1", "0%").attr("x2", "100%").attr("y2", "100%");
    grad.append("stop").attr("offset", "0%").attr("stop-color", COL.firoozehLight || COL.firoozeh);
    grad.append("stop").attr("offset", "55%").attr("stop-color", COL.firoozeh);
    grad.append("stop").attr("offset", "100%").attr("stop-color", COL.lapis);
    const filter = defs.append("filter").attr("id", "birjand-shadow").attr("x", "-20%").attr("y", "-20%").attr("width", "140%").attr("height", "140%");
    filter.append("feDropShadow").attr("dx", 0).attr("dy", 10).attr("stdDeviation", 8).attr("flood-color", COL.ink).attr("flood-opacity", 0.18);

    const projection = d3.geoMercator().fitExtent([[66, 48], [w - 66, h - 82]], geo);
    const path = d3.geoPath(projection);
    const topPath = path(geo);
    const tilt = `translate(${w / 2} ${h / 2 + 4}) rotate(-17) scale(1 0.72) translate(${-w / 2} ${-h / 2})`;
    const g = svg.append("g").attr("transform", tilt);
    svg.append("ellipse").attr("cx", w / 2).attr("cy", h - 54).attr("rx", w * 0.25).attr("ry", 16).attr("fill", COL.ink).attr("opacity", 0.10);
    const layers = 14;
    for (let i = layers; i >= 1; i -= 1) {
      g.append("path").attr("d", topPath)
        .attr("transform", `translate(0 ${i * 2.25})`)
        .attr("fill", i > 8 ? COL.lapis : COL.teal)
        .attr("stroke", COL.lapis).attr("stroke-width", 0.5).attr("opacity", 0.96);
    }
    g.append("path").attr("d", topPath).attr("fill", "url(#birjand-top-grad)").attr("stroke", COL.goldLight).attr("stroke-width", 1.6).attr("stroke-linejoin", "round").attr("filter", "url(#birjand-shadow)");
    g.append("path").attr("d", topPath).attr("fill", "none").attr("stroke", COL.white).attr("stroke-opacity", 0.32).attr("stroke-width", 0.8);

    const center = (geo.properties && geo.properties.center) || [59.2214201, 32.8657752];
    const cp = projection(center);
    if (cp && Number.isFinite(cp[0])) {
      const pin = g.append("g").attr("transform", `translate(${cp[0]} ${cp[1]}) rotate(17) scale(1 1.22)`);
      pin.append("path").attr("d", "M0 0 C-7 -12 -12 -17 -12 -24 A12 12 0 1 1 12 -24 C12 -17 7 -12 0 0 Z").attr("fill", COL.saffron).attr("stroke", COL.white).attr("stroke-width", 1.2);
      pin.append("circle").attr("cx", 0).attr("cy", -24).attr("r", 4).attr("fill", COL.white);
    }
    const label = svg.append("g").attr("transform", `translate(18 ${h - 26})`).attr("direction", "ltr");
    label.append("text").attr("x", 0).attr("y", 0).attr("fill", COL.ink).attr("font-size", 15).attr("font-weight", 700).attr("font-family", fontFam()).text(isFa ? "بیرجند · خراسان جنوبی" : "Birjand · South Khorasan");
    label.append("text").attr("x", 0).attr("y", 17).attr("fill", COL.inkMuted).attr("font-size", 11.5).attr("font-family", fontFam()).text(isFa ? "مرز شهری · نقشه تزئینی" : "Urban boundary · decorative map");
  }

  function renderCohortTab() {
    const isFa = LANG === "fa";
    const related = DATA.articles.filter((a) => !a.is_duplicate_study && /birjand|\bBLAS\b/i.test(`${a.title || ""} ${a.abstract || ""} ${(a.keywords || []).join(" ")}`));
    const heroStats = [
      { icon: "old", value: isFa ? "۶۰+" : "60+", label: isFa ? "سال و بالاتر" : "years and older" },
      { icon: "users-group", value: fmtInt(1420), label: isFa ? "شرکت‌کننده در موج اول" : "Wave I participants" },
      { icon: "heart-handshake", value: fmtPctNum(65), label: isFa ? "نرخ پاسخ" : "response rate" },
      { icon: "calendar-time", value: isFa ? "≥۱۰ سال" : "≥10 years", label: isFa ? "پیگیری برنامه‌ریزی‌شده" : "planned follow-up" },
    ];
    const hs = document.getElementById("cohort-hero-stats");
    if (hs) hs.innerHTML = heroStats.map((x) => `<div class="cohort-stat"><span class="cohort-stat-icon">${icon(x.icon)}</span><div class="cohort-stat-val">${esc(x.value)}</div><div class="cohort-stat-lbl">${esc(x.label)}</div></div>`).join("");
    const sampling = document.getElementById("cohort-sampling");
    if (sampling) {
      sampling.setAttribute("role", "group");
      sampling.setAttribute("aria-label", T("cohortSamplingTitle"));
      const sampleNodes = [
        { icon: "building-community", title: T("cohortSampleUrbanTitle"), desc: T("cohortSampleUrbanDesc"), total: false },
        { icon: "walk", title: T("cohortSampleRuralTitle"), desc: T("cohortSampleRuralDesc"), total: false },
        { icon: "users-group", value: fmtInt(1420), desc: T("cohortSampleTotalDesc"), total: true },
      ];
      sampling.innerHTML = `<p class="cohort-sampling-title">${esc(T("cohortSamplingTitle"))}</p>` + sampleNodes.map((n) => `<div class="cohort-sample-node${n.total ? " cohort-sample-node-total" : ""}"><span class="cohort-sample-icon">${icon(n.icon)}</span><div>${n.total ? `<strong class="cohort-sample-value">${esc(n.value)}</strong>` : `<strong>${esc(n.title)}</strong>`}<span>${esc(n.desc)}</span></div></div>`).join("");
    }


    const facts = isFa ? [
      ["طراحی", "کوهورت آینده‌نگر مبتنی بر جامعه", "پروتکل"],
      ["جمعیت", "سالمندان ۶۰ سال و بالاتر ساکن شهر و شهرستان بیرجند", "پروتکل"],
      ["مکان", "بیرجند، مرکز خراسان جنوبی، شرق ایران", "پروتکل"],
      ["نمونه‌گیری شهری", "تصادفی طبقه‌ای چندمرحله‌ای وزن‌دار با گروه سنی", "پروتکل"],
      ["نمونه‌گیری روستایی", "تصادفی ساده از ۱۰ منطقه روستایی (فهرست مراکز بهداشت روستایی)", "پروتکل"],
      ["موج اول (خط پایه)", "۱٬۴۲۰ شرکت‌کننده؛ نرخ پاسخ ۶۵٪؛ داده‌ها ۲۰۱۸–۲۰۱۹", "پروتکل + مطالعات"],
      ["پیگیری", "برنامه‌ریزی‌شده برای دست‌کم ۱۰ سال؛ موج دوم گزارش‌شده ۲۰۲۱–۲۰۲۲", "پروتکل + مطالعات"],
    ] : [
      ["Design", "Community-based prospective cohort", "Protocol"],
      ["Population", "Community-dwelling adults aged 60 years and older in Birjand city and county", "Protocol"],
      ["Setting", "Birjand, capital of South Khorasan, eastern Iran", "Protocol"],
      ["Urban sampling", "Age-group-weighted multistage stratified random sample", "Protocol"],
      ["Rural sampling", "Simple random sample from 10 rural regions (rural health-centre lists)", "Protocol"],
      ["Wave I (baseline)", "1,420 participants; 65% response rate; data collected 2018–2019", "Protocol + studies"],
      ["Follow-up", "Planned for at least 10 years; wave II reported as 2021–2022", "Protocol + studies"],
    ];
    const factsEl = document.getElementById("cohort-facts");
    if (factsEl) factsEl.innerHTML = `<table class="method-table cohort-facts-table"><tbody>${facts.map(([k, v, src]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td><td><span class="source-badge">${esc(src)}</span></td></tr>`).join("")}</tbody></table>`;

    const waves = [
      { cls: "phase1", status: "confirmed", year: isFa ? "۲۰۱۸–۲۰۱۹" : "2018–2019", title: isFa ? "موج اول — خط پایه" : "Wave I — Baseline", body: isFa ? "گردآوری داده‌ها از سپتامبر/اکتبر ۲۰۱۸ تا آوریل ۲۰۱۹؛ ۱٬۴۲۰ شرکت‌کننده؛ نرخ پاسخ ۶۵٪؛ نمونه شهری و روستایی." : "Data collected September/October 2018 to April 2019; 1,420 participants; 65% response rate; urban and rural sample.", nLine: T("cohortWaveIN", { n: fmtInt(1420), pct: fmtPctNum(65) }), nUnknown: false, note: isFa ? "پروتکل + مطالعات همراه" : "Protocol + included studies", ids: ["ART-001", "ART-011", "ART-014", "ART-041"] },
      { cls: "phase2", status: "reported", year: isFa ? "۲۰۲۱–۲۰۲۲" : "2021–2022", title: isFa ? "موج دوم — پیگیری" : "Wave II — Follow-up", body: isFa ? "بر اساس مطالعات همراه، ۲۰۲۱–۲۰۲۲ (برخی زیرمطالعات نوامبر ۲۰۲۱–مه ۲۰۲۲). ارزیابی مجدد در بیمارستان‌های وابسته؛ نمونه: معاینه دهان و دندان ۱٬۰۲۵ نفر / ۱٬۰۱۷ رکورد تحلیل‌شده؛ زیرمطالعه میکروبیوتا ۲۹۳ نفر. یک پیش‌چاپ از بازفراخوانی موج دوم در ۲۰۲۳ گزارش می‌دهد." : "Reported by included studies as 2021–2022 (some sub-studies November 2021–May 2022). Re-assessment at affiliated hospitals; examples: 1,025 oral-health examinations / 1,017 records analysed; gut-microbiota sub-study n=293. One preprint reports second-wave recruitment in 2023.", nLine: T("cohortWaveCohortNNotReported"), nUnknown: true, subLabel: T("cohortWaveSubLabel"), subs: [{ label: T("cohortWaveSubOralExams", { n: fmtInt(1025) }), id: "ART-025" }, { label: T("cohortWaveSubOralRecords", { n: fmtInt(1017) }), id: "ART-025" }, { label: T("cohortWaveSubMicrobiota", { n: fmtInt(293) }), id: "ART-048" }], note: isFa ? "گزارش مطالعات همراه؛ تاریخ‌ها یکسان نیستند" : "Reported by corpus studies; dates differ", ids: ["ART-025", "ART-026", "ART-049", "ART-048"] },
      { cls: "phase3 unclear", status: "mentioned", year: isFa ? "بدون تاریخ مشخص" : "Date not reported", title: isFa ? "موج سوم — فقط اشاره‌شده" : "Wave III — Mentioned only", body: isFa ? "یک مطالعه همراه به Wave 3 اشاره دارد (استاتین و LDL؛ ART-009)؛ تاریخ و نمونه آن در این مخزن گزارش نشده است." : "One included study refers to Wave 3 (statin/LDL; ART-009); its dates and sample are not reported in this corpus.", nLine: T("cohortWaveNNotReported"), nUnknown: true, note: isFa ? "نامطمئن / بدون جزئیات" : "Uncertain / undocumented", ids: ["ART-009"] },
      { cls: "ongoing", status: "planned", year: isFa ? "≥ ۱۰ سال" : "≥ 10 years", title: isFa ? "پیگیری مستمر" : "Ongoing follow-up", body: isFa ? "پروتکل، پیگیری دست‌کم ۱۰ ساله را برنامه‌ریزی کرده است؛ بعضی تحلیل‌ها پیگیری ۵ ساله را گزارش می‌کنند." : "The protocol plans at least 10 years of follow-up; some analyses report 5-year follow-up data.", nLine: T("cohortWavePlannedNote"), nUnknown: false, note: isFa ? "پروتکل" : "Protocol", ids: ["ART-004"] },
    ];
    const statusKey = (status) => "cohortStatus" + status.charAt(0).toUpperCase() + status.slice(1);
    const legendEl = document.getElementById("cohort-wave-legend");
    if (legendEl) legendEl.innerHTML = ["confirmed", "reported", "mentioned", "planned"].map((status) => `<span class="wave-legend-item wave-legend-${status}"><i aria-hidden="true"></i>${esc(T("cohortWaveLegend" + status.charAt(0).toUpperCase() + status.slice(1)))}</span>`).join("") + `<span class="wave-legend-item wave-legend-unknown"><i aria-hidden="true"></i>${esc(T("cohortWaveLegendUnknown"))}</span>`;
    const tl = document.getElementById("cohort-timeline");
    if (tl) tl.innerHTML = waves.map((w, i) => `<li class="wave-item wave-${w.status}" data-status="${w.status}"><div class="wave-node" aria-hidden="true"><span>${esc(isFa ? faNum(String(i + 1).padStart(2, "0")) : String(i + 1).padStart(2, "0"))}</span></div><div class="wave-card"><div class="wave-top"><span class="wave-year">${esc(w.year)}</span><span class="wave-status wave-status-${w.status}">${esc(T(statusKey(w.status)))}</span></div><h3>${esc(w.title)}</h3><p>${esc(w.body)}</p><p class="wave-n${w.nUnknown ? " wave-n-unknown" : ""}">${esc(w.nLine)}</p>${w.subs ? `<div class="wave-subs"><span class="wave-subs-label">${esc(w.subLabel)}</span>${w.subs.map((sub) => `<button class="wave-chip" type="button" data-cohort-sub="${esc(sub.id)}">${esc(sub.label)}</button>`).join("")}</div>` : ""}<div class="wave-foot"><span class="source-badge">${esc(w.note)}</span><button class="btn-link" type="button" data-cohort-wave="${i}">${esc(isFa ? "منابع" : "Sources")} (${fmtInt(w.ids.length)}) →</button></div></div></li>`).join("");
    if (tl) tl.querySelectorAll("[data-cohort-wave]").forEach((b) => b.addEventListener("click", () => { const w = waves[Number(b.dataset.cohortWave)]; if (w && w.ids.length) openRefDrawer(`${w.title} (${w.ids.length})`, w.ids); }));
    if (tl) tl.querySelectorAll("[data-cohort-sub]").forEach((b) => b.addEventListener("click", () => { const a = ARTICLE_MAP.get(b.dataset.cohortSub); if (a) openRefDrawer(`${a.article_id} — ${a.title}`, [a.article_id]); }));

    const assess = isFa ? [
      { icon: "message-circle", title: "مصاحبه‌های ساختاریافته", body: "اجتماعی-جمعیتی، سابقه پزشکی، سبک زندگی، خواب، فعالیت‌های روزانه، عملکرد شناختی، کیفیت زندگی و سرمایه اجتماعی — با مشارکت‌کننده و یکی از همراهان." },
      { icon: "scale", title: "اندازه‌های آنتروپومتریک", body: "قد، وزن، دور کمر/باسن و شاخص‌های ترکیب بدن توسط کارشناسان." },
      { icon: "heart-rate-monitor", title: "الکتروکاردیوگرام (ECG)", body: "ثبت و تفسیر توسط متخصص." },
      { icon: "eye", title: "معاینه چشم‌پزشکی", body: "معاینه و تفسیر تخصصی." },
      { icon: "droplet", title: "نمونه خون ناشتا و بانک زیستی", body: "نگهداری نمونه‌ها در ۸۰− درجه سانتی‌گراد." },
      { icon: "chart-bar", title: "نشانگرهای بیوشیمیایی و هماتولوژیک", body: "اندازه‌گیری از نمونه‌های خون." },
    ] : [
      { icon: "message-circle", title: "Structured interviews", body: "Sociodemographic, medical history, lifestyle, sleep, activities of daily living, cognitive function, quality of life and social capital — with the participant and an informant." },
      { icon: "scale", title: "Anthropometry", body: "Height, weight, waist/hip measures and body-composition indices by trained staff." },
      { icon: "heart-rate-monitor", title: "Electrocardiography (ECG)", body: "Recording and interpretation by a specialist." },
      { icon: "eye", title: "Ophthalmologic examination", body: "Clinical examination and interpretation." },
      { icon: "droplet", title: "Fasting blood & biobank", body: "Samples stored at −80°C." },
      { icon: "chart-bar", title: "Biochemical & haematologic markers", body: "Measured from blood samples." },
    ];
    const ag = document.getElementById("cohort-assessments");
    if (ag) ag.innerHTML = assess.map((a) => `<div class="cohort-assess-card"><span class="cohort-assess-icon">${icon(a.icon)}</span><h3>${esc(a.title)}</h3><p>${esc(a.body)}</p></div>`).join("");
    const forms = [
      { icon: "brain", name: isFa ? "آزمون کوتاه وضعیت ذهنی (MMSE)" : "Mini-Mental State Examination (MMSE)", domain: isFa ? "شناخت / غربالگری اختلال شناختی" : "Cognition / cognitive-impairment screening", ids: ["ART-014", "ART-038", "ART-061"] },
      { icon: "brain", name: isFa ? "آزمون شش‌گزینه‌ای اختلال شناختی (6-CIT)" : "Six-Item Cognitive Impairment Test (6-CIT)", domain: isFa ? "شناخت / غربالگری دمانس" : "Cognition / dementia screening", ids: ["ART-014", "ART-044", "ART-041"] },
      { icon: "brain", name: isFa ? "آزمون کوتاه ذهنی (AMT)" : "Abbreviated Mental Test (AMT)", domain: isFa ? "شناخت / وضعیت روانی" : "Cognition / mental status", ids: ["ART-051", "ART-038", "ART-018"] },
      { icon: "mood-sad", name: isFa ? "پرسشنامهٔ سلامت بیمار-۹ (PHQ-9)" : "Patient Health Questionnaire-9 (PHQ-9)", domain: isFa ? "افسردگی و سلامت روان" : "Depressive symptoms & mental health", ids: ["ART-050", "ART-066", "ART-001"] },
      { icon: "salad", name: isFa ? "ارزیابی مختصر تغذیه (MNA / MNA-SF)" : "Mini Nutritional Assessment (MNA / MNA-SF)", domain: isFa ? "وضعیت تغذیه و خطر سوءتغذیه" : "Nutritional status & malnutrition risk", ids: ["ART-044", "ART-046", "ART-051"] },
      { icon: "notebook", name: isFa ? "پرسشنامهٔ بسامد غذایی (FFQ)" : "Food Frequency Questionnaire (FFQ)", domain: isFa ? "دریافت رژیم غذایی و گروه‌های غذایی" : "Dietary intake & food groups", ids: ["ART-042", "ART-011", "ART-062"] },
      { icon: "calendar-time", name: isFa ? "شاخص کیفیت خواب پیتسبورگ (PSQI)" : "Pittsburgh Sleep Quality Index (PSQI)", domain: isFa ? "کیفیت و الگوی خواب" : "Sleep quality & patterns", ids: ["ART-021", "ART-038", "ART-050"] },
      { icon: "activity", name: isFa ? "پرسشنامهٔ بین‌المللی فعالیت بدنی (IPAQ)" : "International Physical Activity Questionnaire (IPAQ)", domain: isFa ? "فعالیت بدنی" : "Physical activity", ids: ["ART-032"] },
      { icon: "heart", name: isFa ? "پرسشنامهٔ سلامت ۱۲ سؤالی (SF-12)" : "12-Item Short Form Health Survey (SF-12)", domain: isFa ? "کیفیت زندگی مرتبط با سلامت (جسمی و روانی)" : "Health-related quality of life (physical & mental)", ids: ["ART-048", "ART-038"] },
      { icon: "home", name: isFa ? "شاخص بارتل (Barthel Index)" : "Barthel Index (ADL)", domain: isFa ? "فعالیت‌های روزانه زندگی (ADL)" : "Basic activities of daily living (ADL)", ids: ["ART-051", "ART-050", "ART-048"] },
      { icon: "users", name: isFa ? "مقیاس فعالیت‌های ابزاری روزانه زندگی لاوتون (Lawton IADL)" : "Lawton Instrumental Activities of Daily Living (IADL) Scale", domain: isFa ? "فعالیت‌های ابزاری روزانه زندگی (IADL)" : "Instrumental activities of daily living (IADL)", ids: ["ART-051", "ART-050", "ART-062"] },
      { icon: "heart-handshake", name: isFa ? "پرسشنامهٔ سرمایهٔ اجتماعی" : "Social Capital Questionnaire", domain: isFa ? "سرمایه اجتماعی و شبکه‌های اجتماعی" : "Social capital & social networks", ids: ["ART-048", "ART-034", "ART-003"] },
      { icon: "old", name: isFa ? "شاخص ضعف (Frailty Index)" : "Frailty Index (FI)", domain: isFa ? "ضعف چندبعدی / تجمع نقص‌ها" : "Multidimensional frailty / deficit accumulation", ids: ["ART-051", "ART-001", "ART-004"] },
      { icon: "walk", name: isFa ? "فنوتیپ ضعف فرید (Fried phenotype)" : "Fried Frailty Phenotype", domain: isFa ? "ضعف جسمی (فنوتیپ فرید)" : "Physical frailty phenotype", ids: ["ART-051", "ART-001", "ART-004"] },
      { icon: "activity", name: isFa ? "باتری کوتاه عملکرد جسمی (SPPB)" : "Short Physical Performance Battery (SPPB)", domain: isFa ? "عملکرد جسمی / تعادل و راه‌رفتن" : "Physical performance / balance & gait", ids: ["ART-012", "ART-050"] },
      { icon: "walk", name: isFa ? "آزمون برخاستن و رفتن زمان‌دار (TUG)" : "Timed Up and Go (TUG)", domain: isFa ? "تحرک / خطر سقوط" : "Mobility / fall risk", ids: ["ART-050", "ART-044", "ART-012"] },
      { icon: "dental", name: isFa ? "شاخص DMFT و معاینهٔ دهان و دندان" : "DMFT index & oral examination", domain: isFa ? "سلامت دهان و دندان" : "Oral health & dental status", ids: ["ART-025", "ART-026"] },
    ];
    const formsEl = document.getElementById("cohort-forms");
    if (formsEl) {
      formsEl.innerHTML = forms.map((f) => `<div class="cohort-form-card"><div class="cohort-form-head"><span class="cohort-form-icon">${icon(f.icon)}</span><h3>${esc(f.name)}</h3></div><p class="cohort-form-domain">${esc(f.domain)}</p><div class="cohort-form-sources">${f.ids.map((id) => `<button class="btn-link" type="button" data-cohort-form="${esc(id)}">${esc(id)}</button>`).join("")}</div></div>`).join("");
      formsEl.querySelectorAll("[data-cohort-form]").forEach((b) => b.addEventListener("click", () => { const a = ARTICLE_MAP.get(b.dataset.cohortForm); if (a) openRefDrawer(`${a.article_id} — ${a.title}`, [a.article_id]); }));
    }


    // Chart: publication-year time trend of related studies
    const cYears = initChart("chart-cohort-years");
    if (cYears) {
      const years = Array.from(new Set(related.map((a) => a.year).filter(Boolean))).sort();
      const counts = years.map((y) => related.filter((a) => a.year === y).length);
      const trendData = counts.map((value, i) => i === counts.length - 1 ? { value, symbol: "emptyCircle", symbolSize: 8, itemStyle: { color: COL.surface, borderColor: COL.firoozeh, borderWidth: 2 }, lineStyle: { type: "dashed", color: COL.firoozeh } } : value);
      setCardCopy("chart-cohort-years", T("cohortTrendTitle"), T("cohortTrendSub", { n: fmtInt(related.length), total: fmtInt(SC.total) }));
      setOpt(cYears, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "line" }, formatter: (ps) => { const p = ps[0]; const val = p.value && typeof p.value === "object" ? p.value.value : p.value; return `<b>${fmtYear(p.axisValue)}</b>: ${fmtInt(val)} ${esc(T("heroStudies"))}`; } },
        grid: { left: 48, right: 24, top: 22, bottom: 34 },
        xAxis: { type: "category", boundaryGap: false, data: years.map((y) => fmtYear(y)), axisTick: { show: false }, axisLine: { lineStyle: { color: COL.border } }, axisLabel: { fontSize: 12 } },
        yAxis: { type: "value", min: 0, minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        series: [{ type: "line", data: trendData, smooth: false, symbol: "circle", symbolSize: 7, showSymbol: true, connectNulls: false, lineStyle: { width: 2.5, color: COL.firoozeh }, itemStyle: { color: COL.firoozeh, borderColor: COL.surface, borderWidth: 2 }, areaStyle: { color: COL.firoozeh, opacity: 0.07 }, label: { show: true, position: "top", formatter: (p) => fmtInt(p.value && typeof p.value === "object" ? p.value.value : p.value), fontSize: 11, fontWeight: 700, color: COL.ink } }],
      });
      cYears.on("click", (p) => {
        const year = years[p.dataIndex];
        const ids = related.filter((a) => a.year === year).map((a) => a.article_id);
        if (ids.length) openRefDrawer(`${fmtYear(year)} (${fmtInt(ids.length)})`, ids);
      });
    }

    // Chart: design distribution among related studies
    const cDes = initChart("chart-cohort-designs");
    if (cDes) {
      const counts = new Map();
      related.forEach((a) => { const d = a.study_design || (isFa ? "نامشخص" : "Not reported"); counts.set(d, (counts.get(d) || 0) + 1); });
      const entries = [...counts.entries()].sort((a, b) => b[1] - a[1]);
      setCardCopy("chart-cohort-designs", T("cohortDesignTitle"), T("cohortDesignSub", { n: fmtInt(related.length) }));
      setOpt(cDes, {
        textStyle: { fontFamily: fontFam() },
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: (ps) => { const e = entries[ps[0].dataIndex]; return `<b>${esc(trDesign(e[0]))}</b><br/>${fmtInt(e[1])} ${esc(T("heroStudies"))} · ${fmtPctNum((e[1] / related.length) * 100)}`; } },
        grid: { left: LANG === "fa" ? 20 : 150, right: LANG === "fa" ? 150 : 20, top: 14, bottom: 24 },
        xAxis: { type: "value", minInterval: 1, axisLabel: { formatter: (v) => faNum(v) }, splitLine: { lineStyle: { color: COL.grid } } },
        yAxis: { type: "category", position: LANG === "fa" ? "right" : "left", data: entries.map((e) => `${trDesignShort(e[0])} (${fmtInt(e[1])})`).reverse(), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { fontSize: 11, width: 140, overflow: "truncate" } },
        series: [{ type: "bar", barMaxWidth: 20, data: entries.map((e, i) => ({ value: e[1], itemStyle: { color: PALETTE[(entries.length - 1 - i) % PALETTE.length], borderRadius: LANG === "fa" ? [5, 0, 0, 5] : [0, 5, 5, 0] } })).reverse(), label: { show: false } }],
      });
    }

    const rows = document.getElementById("cohort-study-rows");
    if (rows) {
      const thead = rows.closest("table") && rows.closest("table").querySelector("thead");
      if (thead) thead.innerHTML = `<tr><th>${esc(isFa ? "شناسه" : "ID")}</th><th>${esc(isFa ? "سال" : "Year")}</th><th>${esc(isFa ? "طراحی" : "Design")}</th><th>${esc(isFa ? "عنوان" : "Title")}</th></tr>`;
      const sample = [...related].sort((a, b) => (b.year || 0) - (a.year || 0) || a.article_id.localeCompare(b.article_id)).slice(0, 10);
      rows.innerHTML = sample.map((a) => `<tr><td><button class="btn-link mono" type="button" data-cohort-study="${esc(a.article_id)}">${esc(a.article_id)}</button></td><td class="mono">${esc(fmtYear(a.year))}</td><td><span class="badge badge-navy">${esc(trDesignShort(a.study_design))}</span></td><td dir="ltr" style="text-align:left;"><button class="btn-link" type="button" data-cohort-study="${esc(a.article_id)}">${esc(a.title)}</button></td></tr>`).join("");
      rows.querySelectorAll("[data-cohort-study]").forEach((b) => b.addEventListener("click", () => { const a = ARTICLE_MAP.get(b.dataset.cohortStudy); if (a) openRefDrawer(`${a.article_id} — ${a.title}`, [a.article_id], { quotes: a.sample_size_quote ? { [a.article_id]: a.sample_size_quote } : {} }); }));
    }

    const caveats = document.getElementById("cohort-caveats");
    if (caveats) {
      const items = isFa ? [
        "تاریخ‌ها و شماره‌گذاری موج‌ها بین مطالعات همراه متفاوت است؛ صفحه آن‌ها را همان‌گونه که گزارش شده نشان می‌دهد و بین آن‌ها داوری نمی‌کند.",
        "نقشه فقط مرز شهری بیرجند را نشان می‌دهد؛ ۱۰ منطقه روستایی نمونه‌گیری در آن ترسیم نشده‌اند.",
        "۱٬۰۲۵ معاینه و ۱٬۰۱۷ رکورد تحلیل‌شده مربوط به زیرمطالعه سلامت دهان در موج دوم است؛ نرخ نگهداشت کل کوهورت نیست.",
        `${fmtInt(related.length)} مطالعه فقط بیرجند یا BLAS را در عنوان/چکیده/کلیدواژه ذکر می‌کنند؛ این به‌تنهایی به معنای استفاده قطعی از داده‌های BLAS نیست.`,
        "شمارش‌ها مربوط به ۶۴ مطالعه یکتای همین داشبورد است، نه کتاب‌شناسی کامل کوهورت؛ سال ۲۰۲۶ ممکن است ناقص باشد.",
      ] : [
        "Wave dates and numbering differ between included studies; the page reports them as stated and does not reconcile them.",
        "The map shows the Birjand urban boundary only; the 10 rural sampling regions are not drawn.",
        "The 1,025 oral-health examinations and 1,017 analysed records belong to a wave-II oral-health sub-study, not to overall cohort retention.",
        `${related.length} studies merely mention Birjand or BLAS in the title/abstract/keywords; that does not by itself prove use of BLAS data.`,
        "Counts refer to the 64 unique studies in this dashboard, not to the complete BLAS bibliography; 2026 may be incomplete.",
      ];
      caveats.innerHTML = `<div class="card-head"><div><h2 class="card-title">${esc(T("cohortCaveatsTitle"))}</h2><p class="card-subtitle">${esc(T("cohortCaveatsSub"))}</p></div></div><ul class="cohort-caveat-list">${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul><div class="cohort-protocol"><span class="source-badge">${esc(isFa ? "مقاله پروتکل" : "Protocol paper")}</span><p dir="ltr" style="text-align:left;">Moodi M, Firoozabadi MD, Kazemi T, et al. <em>Birjand longitudinal aging study (BLAS): the objectives, study protocol and design (wave I: baseline data gathering).</em> J Diabetes Metab Disord. 2020;19(1):551–559. DOI: <a href="https://doi.org/10.1007/s40200-020-00504-5" target="_blank" rel="noopener">10.1007/s40200-020-00504-5</a> · PMID: <a href="https://pubmed.ncbi.nlm.nih.gov/32550207/" target="_blank" rel="noopener">32550207</a> · PMCID: PMC7271344</p></div>`;
    }

    renderBirjandMap();
  }

  /* ================= TAB & LANGUAGE ORCHESTRATION ================= */
  function announce(msg) {
    const el = document.getElementById("live-region");
    if (!el) return;
    el.textContent = "";
    setTimeout(() => { el.textContent = msg; }, 50);
  }

  function syncTabsUI() {
    document.querySelectorAll("#main-nav [role=tab]").forEach((b) => {
      const on = b.dataset.tab === state.group;
      b.classList.toggle("active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
      b.tabIndex = on ? 0 : -1;
    });
    document.querySelectorAll(".tab-panel").forEach((p) => {
      const on = p.id === `tab-${state.group}`;
      p.classList.toggle("active", on);
      p.hidden = !on;
    });
  }

  const SUB_CONFIG = {
    actions: { btnAttr: "data-rec-sub", panelPrefix: "rec-sub-" },
    library: { btnAttr: "data-lib-sub", panelPrefix: "lib-sub-" },
    landscape: { btnAttr: "data-land-sub", panelPrefix: "landscape-" },
    evidence: { btnAttr: "data-ev-sub", panelPrefix: "evidence-" },
  };

  function syncSubUI() {
    Object.entries(SUB_CONFIG).forEach(([g, cfg]) => {
      const sub = state.sub[g];
      document.querySelectorAll(`[${cfg.btnAttr}]`).forEach((b) => {
        const on = b.getAttribute(cfg.btnAttr) === sub;
        b.classList.toggle("active", on);
        b.setAttribute("aria-selected", on ? "true" : "false");
        b.tabIndex = on ? 0 : -1;
      });
      (GROUPS[g] || []).forEach((s) => {
        const p = document.getElementById(`${cfg.panelPrefix}${s}`);
        if (!p) return;
        const on = s === sub;
        p.classList.toggle("active", on);
        p.hidden = !on;
      });
    });
  }

  function writeHash() {
    const sub = state.sub[state.group];
    const hash = `#g=${state.group}${sub ? `&s=${sub}` : ""}`;
    try { history.replaceState(null, "", hash); } catch (e) {}
  }

  function readHash() {
    try {
      const raw = (location.hash || "").replace(/^#/, "");
      if (!raw) return null;
      const params = new URLSearchParams(raw);
      const g = params.get("g");
      const s = params.get("s");
      if (g && GROUPS[g]) return [g, s && GROUPS[g].includes(s) ? s : undefined];
    } catch (e) {}
    return null;
  }

  function wireTablist(container, selector, onSelect) {
    if (!container) return;
    container.addEventListener("click", (e) => {
      const btn = e.target.closest(selector);
      if (btn && container.contains(btn)) onSelect(btn);
    });
    container.addEventListener("keydown", (e) => {
      const tabs = Array.from(container.querySelectorAll(selector));
      const i = tabs.indexOf(document.activeElement);
      if (i < 0) return;
      const rtl = document.documentElement.dir === "rtl";
      let next = -1;
      if (e.key === "ArrowRight") next = rtl ? i - 1 : i + 1;
      else if (e.key === "ArrowLeft") next = rtl ? i + 1 : i - 1;
      else if (e.key === "Home") next = 0;
      else if (e.key === "End") next = tabs.length - 1;
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(tabs[i]); return; }
      if (next >= 0) {
        e.preventDefault();
        next = (next + tabs.length) % tabs.length;
        tabs[next].focus();
        onSelect(tabs[next]);
      }
    });
  }

  function currentRenderKey() {
    const g = state.group;
    if (g === "overview") return "overview";
    if (g === "actions") return "actions";
    if (g === "library") return "library";
    if (g === "methods") return "methods";
    return `${g}:${state.sub[g]}`;
  }

  function renderCurrentTab() {
    const seq = ++state.renderSeq;
    const g = state.group;
    const sub = state.sub[g];
    const run = () => {
      if (seq !== state.renderSeq || state.group !== g) return;
      if (g === "overview") renderKpisTab();
      else if (g === "actions") renderRecsTab();
      else if (g === "landscape") { if (sub === "visuals") renderVisualsTab(); else if (sub === "epi") renderEpiTab(); else if (sub === "network") renderNetworkTab(); }
      else if (g === "evidence") { if (sub === "forest") renderForestTab(); else renderEvidenceTab(); }
      else if (g === "cohort") renderCohortTab();
      else if (g === "library") renderLibraryTab();
      else if (g === "methods") renderMethodsTab();
      requestAnimationFrame(() => { if (seq === state.renderSeq) resizeVisible(); });
    };
    requestAnimationFrame(() => requestAnimationFrame(run));
  }

  function activateTab(tabName, sub) {
    let g = tabName;
    let s = sub;
    if (ALIAS[tabName]) {
      g = ALIAS[tabName][0];
      s = sub || ALIAS[tabName][1];
    }
    if (!GROUPS[g]) g = "overview";
    if (GROUPS[g].length) {
      if (!s || !GROUPS[g].includes(s)) s = state.sub[g] || GROUPS[g][0];
      state.sub[g] = s;
    }
    if (g !== state.group) window.scrollTo(0, 0);
    state.group = g;
    syncTabsUI();
    syncSubUI();
    disposeInactive();
    renderCurrentTab();
    writeHash();
    announce(T(`tab${g.charAt(0).toUpperCase()}${g.slice(1)}`) || g);
  }

  function activateSub(group, sub) {
    if (!GROUPS[group] || !GROUPS[group].includes(sub)) return;
    state.sub[group] = sub;
    if (state.group === group) {
      syncSubUI();
      disposeInactive();
      renderCurrentTab();
      writeHash();
      announce(T(`tab${group.charAt(0).toUpperCase()}${group.slice(1)}`) + " — " + sub);
    }
  }

  function setLanguage(lang) {
    if (lang !== "fa" && lang !== "en") lang = "fa";
    LANG = lang;
    try { localStorage.setItem("pb.lang", lang); } catch (e) {}
    applyStaticI18n();
    renderLandingStats();
    const netToggle = document.getElementById("btn-toggle-network-keywords");
    if (netToggle) netToggle.textContent = networkToggleLabel();
    renderCurrentTab();
    if (!drawer.hidden) renderDrawerItems();
    announce(T("pageTitle"));
  }

  function debounce(fn, wait) {
    let t = null;
    return function () {
      const args = arguments;
      clearTimeout(t);
      t = setTimeout(() => fn.apply(null, args), wait);
    };
  }

  function exportArticlesCsv(list, fname) {
    downloadCsv(fname, ["Article ID", "DOI", "Title", "First Author", "Year", "Journal", "Study Design", "Primary KPI", "Duplicate Of", "Sample Size", "Citations", "Extraction Status", "APA Citation"], list.map((a) => [a.article_id, a.doi, a.title, a.first_author, a.year, a.journal, a.study_design, a.primary_domain_label, a.duplicate_of || "", a.sample_size || "", a.cited_by_count, a.extraction_status, a.apa_citation]));
  }

  // Event wiring
  const cover = document.getElementById("landing-cover");
  const navIcons = { overview: "layout-dashboard", actions: "clipboard-list", landscape: "chart-bar", evidence: "activity", cohort: "map-pin", library: "library", methods: "book-2" };
  document.querySelectorAll("#main-nav [data-tab]").forEach(b => b.insertAdjacentHTML("afterbegin", icon(navIcons[b.dataset.tab])));
  const hideCover = () => {
    cover.classList.add("hidden");
    cover.setAttribute("aria-hidden", "true");
    setBackgroundInert(false);
    appMain.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  };
  const showCover = () => {
    setBackgroundInert(true);
    cover.classList.remove("hidden");
    cover.removeAttribute("aria-hidden");
    cover.scrollTop = 0;
    document.getElementById("btn-enter-dashboard").focus({ preventScroll: true });
  };
  document.getElementById("btn-enter-dashboard").addEventListener("click", () => { hideCover(); activateTab("overview"); });
  document.getElementById("btn-landing-recs").addEventListener("click", () => { hideCover(); activateTab("actions"); });
  document.getElementById("btn-landing-visuals").addEventListener("click", () => { hideCover(); activateTab("landscape", "visuals"); });
  document.getElementById("btn-landing-forest").addEventListener("click", () => { hideCover(); activateTab("evidence", "forest"); });
  document.getElementById("btn-show-landing").addEventListener("click", showCover);

  document.querySelectorAll("[data-set-lang]").forEach((b) => b.addEventListener("click", () => setLanguage(b.dataset.setLang)));
  wireTablist(document.getElementById("main-nav"), "[role=tab]", (b) => activateTab(b.dataset.tab));
  wireTablist(document.getElementById("rec-subnav"), "[data-rec-sub]", (b) => activateSub("actions", b.dataset.recSub));
  wireTablist(document.getElementById("lib-subnav"), "[data-lib-sub]", (b) => activateSub("library", b.dataset.libSub));
  wireTablist(document.getElementById("landscape-subnav"), "[data-land-sub]", (b) => activateSub("landscape", b.dataset.landSub));
  wireTablist(document.getElementById("evidence-subnav"), "[data-ev-sub]", (b) => activateSub("evidence", b.dataset.evSub));

  document.querySelectorAll("[data-ref-action]").forEach((b) => b.addEventListener("click", () => { const r = resolveRefAction(b.dataset.refAction); openRefDrawer(r.title, r.ids); }));

  document.getElementById("btn-all-refs").addEventListener("click", () => openRefDrawer(`${T("allRefsBtn")} (${SC.total})`, S.unique_article_ids));
  document.getElementById("btn-gap-refs").addEventListener("click", () => activateTab("library", "registry"));
  document.getElementById("btn-reset-network").addEventListener("click", () => renderD3Network());
  const netResetBtn = document.getElementById("btn-reset-network");
  if (netResetBtn && !document.getElementById("btn-toggle-network-keywords")) {
    const toggleBtn = document.createElement("button");
    toggleBtn.className = "btn";
    toggleBtn.id = "btn-toggle-network-keywords";
    toggleBtn.type = "button";
    toggleBtn.setAttribute("aria-pressed", "false");
    toggleBtn.textContent = networkToggleLabel();
    netResetBtn.parentNode.insertBefore(toggleBtn, netResetBtn);
    toggleBtn.addEventListener("click", () => {
      state.showNetworkKeywords = !state.showNetworkKeywords;
      renderD3Network();
    });
  }
  document.getElementById("btn-prev-all-refs").addEventListener("click", () => {
    const ids = Array.from(new Set(DATA.prevalence_benchmarks.map((b) => b.article_id)));
    const q = {}; DATA.prevalence_benchmarks.forEach((b) => { if (!q[b.article_id]) q[b.article_id] = b.evidence_quote; });
    openRefDrawer(T("prevChartTitle"), ids, { quotes: q });
  });

  document.getElementById("btn-export-kpi-csv").addEventListener("click", () => downloadCsv("elderly_kpi_scorecard.csv", ["Category", "KPI", "Tier (heuristic)", "Dedicated (unique studies)", "Any mention", "Full Text / Dedicated", "Citations", "Median n", "Prevalence", "Policy Action"], DATA.kpi_scorecard.map((k) => [k.category, k.label, k.evidence_tier, k.unique_studies_dedicated, k.unique_studies_any, `${k.fulltext_count}/${k.unique_studies_dedicated}`, k.total_citations, k.median_sample_size || "", k.headline_prevalence ? k.headline_prevalence.value_text : "", k.policy_focus])));
  document.getElementById("btn-export-all-csv").addEventListener("click", () => exportArticlesCsv(DATA.articles, "blas_all_articles.csv"));
  document.getElementById("btn-export-prev-csv").addEventListener("click", () => downloadCsv("prevalence_benchmarks.csv", ["Indicator", "KPI", "%", "Article ID", "Quote"], DATA.prevalence_benchmarks.map((b) => [b.label, b.kpi_id, b.value_pct, b.article_id, decodeEntities(b.evidence_quote)])));
  document.getElementById("btn-export-forest-csv").addEventListener("click", () => downloadCsv("forest_plot_effects.csv", ["ID", "Article", "KPI", "Metric", "Estimate", "CI Low", "CI High", "p", "Excerpt", "DOI", "Review"], lastFilteredForest.map((f) => [f.finding_id, f.article_id, f.domain, f.metric_type, f.numeric_value, f.ci_low, f.ci_high, f.p_value, decodeEntities(f.evidence_quote), f.doi, f.review_note])));
  document.getElementById("btn-export-quant-csv").addEventListener("click", () => downloadCsv("quant_findings_filtered.csv", ["ID", "Article", "DOI", "KPI", "Metric", "Value", "CI", "p", "Origin", "Excerpt", "Review", "Evidence level"], lastFilteredQuant.map((f) => [f.finding_id, f.article_id, f.doi, f.domain, f.metric_type, f.value, f.ci_95, f.p_value, f.origin, decodeEntities(f.evidence_quote), f.review_note, f.source_level])));
  document.getElementById("btn-export-lib-csv").addEventListener("click", () => exportArticlesCsv(lastFilteredLib, "articles_filtered.csv"));

  ["f-kpi", "f-metric", "f-level", "f-limit"].forEach((id) => document.getElementById(id).addEventListener("change", renderForestTab));
  const quantSearch = document.getElementById("q-search");
  if (quantSearch) quantSearch.addEventListener("input", debounce(() => { state.page.quant = 1; renderQuantTable(); announce(`${document.getElementById("quant-count-label").textContent}`); }, 180));
  ["q-domain", "q-metric", "q-origin", "q-level"].forEach((id) => document.getElementById(id).addEventListener("change", () => { state.page.quant = 1; renderQuantTable(); announce(`${document.getElementById("quant-count-label").textContent}`); }));
  const tSearch = document.getElementById("t-search");
  if (tSearch) tSearch.addEventListener("input", debounce(() => { state.page.libTake = 1; renderTakeawaysList(); }, 180));
  ["t-domain", "t-level"].forEach((id) => document.getElementById(id).addEventListener("change", () => { state.page.libTake = 1; renderTakeawaysList(); }));
  const rSearch = document.getElementById("r-search");
  if (rSearch) rSearch.addEventListener("input", debounce(() => { state.page.recTake = 1; renderRecTakeaways(); }, 180));
  ["r-domain", "r-level"].forEach((id) => document.getElementById(id).addEventListener("change", () => { state.page.recTake = 1; renderRecTakeaways(); }));
  const lSearch = document.getElementById("l-search");
  if (lSearch) lSearch.addEventListener("input", debounce(() => { state.page.library = 1; renderLibraryTable(); }, 180));
  ["l-domain", "l-status"].forEach((id) => document.getElementById(id).addEventListener("change", () => { state.page.library = 1; renderLibraryTable(); }));
  document.getElementById("l-sort").addEventListener("change", (e) => {
    const v = e.target.value;
    if (v === "citations") state.sort.library = { key: "citations", dir: "desc" };
    else if (v === "year_desc") state.sort.library = { key: "year", dir: "desc" };
    else if (v === "findings") state.sort.library = { key: "findings", dir: "desc" };
    else if (v === "sample") state.sort.library = { key: "sample", dir: "desc" };
    else state.sort.library = { key: "id", dir: "asc" };
    state.page.library = 1;
    renderLibraryTable();
  });

  function wireSortHeader(th, stateKey, tabKey) {
    th.tabIndex = 0;
    th.setAttribute("role", "button");
    const doSort = () => {
      const k = th.dataset.qsort || th.dataset.lsort;
      const cur = state.sort[stateKey];
      state.sort[stateKey] = { key: k, dir: cur.key === k && cur.dir === "asc" ? "desc" : "asc" };
      state.page[tabKey] = 1;
      if (stateKey === "quant") renderQuantTable(); else renderLibraryTable();
    };
    th.addEventListener("click", doSort);
    th.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); doSort(); } });
  }
  document.querySelectorAll("[data-qsort]").forEach((th) => wireSortHeader(th, "quant", "quant"));
  document.querySelectorAll("[data-lsort]").forEach((th) => wireSortHeader(th, "library", "library"));

  // Drawer dialog behavior
  drawer.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); closeRefDrawer(); return; }
    if (e.key !== "Tab") return;
    const f = Array.from(drawer.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])')).filter((el) => el.offsetParent !== null);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
  document.getElementById("drawer-close").addEventListener("click", closeRefDrawer);
  backdrop.addEventListener("click", closeRefDrawer);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !drawer.hidden) closeRefDrawer(); });
  drawerSearchEl.addEventListener("input", debounce(renderDrawerItems, 150));
  drawerFilterEl.addEventListener("change", renderDrawerItems);
  document.getElementById("drawer-copy-apa").addEventListener("click", () => {
    const items = getFilteredDrawerArticles();
    navigator.clipboard?.writeText(items.map((a) => `[${a.article_id}] ${a.apa_citation}`).join("\n"));
    const b = document.getElementById("drawer-copy-apa");
    b.textContent = T("drawerCopied", { n: fmtInt(items.length) });
    setTimeout(() => (b.textContent = T("drawerCopyApa")), 1500);
  });
  document.getElementById("drawer-export-csv").addEventListener("click", () => exportArticlesCsv(getFilteredDrawerArticles(), "references_subset.csv"));

  // Responsive chart lifecycle
  let resizeRaf = null;
  const scheduleResize = () => {
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => { resizeRaf = null; resizeVisible(); });
  };
  window.addEventListener("resize", scheduleResize);
  if (typeof ResizeObserver !== "undefined" && appMain) new ResizeObserver(scheduleResize).observe(appMain);

  // Hash deep-linking (optional, safe on file://)
  window.addEventListener("hashchange", () => {
    const parsed = readHash();
    if (!parsed) return;
    if (!cover.classList.contains("hidden")) hideCover();
    if (parsed[0] !== state.group || (parsed[1] && parsed[1] !== state.sub[state.group])) activateTab(parsed[0], parsed[1]);
  });

  // Boot: Persian by default; restore language and deep-link if present.
  let bootLang = "fa";
  try { bootLang = localStorage.getItem("pb.lang") || "fa"; } catch (e) {}
  setLanguage(bootLang === "en" ? "en" : "fa");
  renderLandingStats();
  const bootHash = readHash();
  if (bootHash) { hideCover(); activateTab(bootHash[0], bootHash[1]); }
  else setBackgroundInert(true);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { resizeVisible(); });
})();
