"""Step 3: Elderly Epidemiologic KPI Synthesis, Policy Brief Excel Workbook, JSON & Markdown."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.finding_review import reconcile_reference, review_findings
from src.config import ANALYSIS_DIR, FULLTEXT_DIR, METADATA_DIR, TEXT_DIR, ensure_directories

# Institutional attribution used in every exported artifact.
ORG_NAME_FA = "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران"
ORG_NAME_EN = "Elderly Health Research Center, Tehran University of Medical Sciences"

# Elderly / Geriatric Policy Brief KPI Pillars (general across aging & geriatric cohorts)
ELDERLY_KPIS: list[dict[str, Any]] = [
    {
        "id": "sarcopenia_muscle",
        "label": "Sarcopenia, Dynapenia & Muscle Health",
        "short": "Sarcopenia & Muscle",
        "category": "Geriatric Syndromes",
        "color": "#B84A32",
        "title_patterns": [r"\bsarcopen", r"\bdynapen", r"\bhandgrip\b", r"\bgrip strength\b", r"\bgait speed\b", r"\bmuscle mass\b", r"\bmuscle strength\b"],
        "body_patterns": [r"\bsarcopeni[ac]\b", r"\bdynapeni[ac]\b", r"\bhandgrip\b", r"\bgrip strength\b", r"\bgait speed\b", r"\bmuscle mass\b"],
        "policy_focus": "Integrate routine handgrip/gait-speed screening into primary elder care; target protein/whole-grain nutrition, pain management, and resistance exercise.",
        "screening_tools": ["EWGSOP", "EWGSOP2", "AWGS", "SARC-F", "handgrip", "gait speed", "SPPB", "BIA", "DXA"],
    },
    {
        "id": "frailty",
        "label": "Frailty (Physical, Cognitive, Psych & Social)",
        "short": "Frailty",
        "category": "Geriatric Syndromes",
        "color": "#9E720A",
        "title_patterns": [r"\bfrailt?y\b", r"\bfrail\b"],
        "body_patterns": [r"\bfrailty\b", r"\bfrail\b", r"\bpre-?frail\b", r"\bfrailty phenotype\b", r"\bfrailty index\b"],
        "policy_focus": "Deploy multi-domain frailty screening (physical, cognitive, psychological, social) and community-based physical activity programs to prevent disability and mortality.",
        "screening_tools": ["frailty phenotype", "frailty index", "Fried", "Rockwood", "Tilburg"],
    },
    {
        "id": "osteoporosis_bone",
        "label": "Osteoporosis, Bone Health & Fractures",
        "short": "Osteoporosis & Bone",
        "category": "Geriatric Syndromes",
        "color": "#7D5A50",
        "title_patterns": [r"\bosteoporos", r"\bosteopeni", r"\bbone mineral\b", r"\bbmd\b", r"\bfracture"],
        "body_patterns": [r"\bosteoporos\w*\b", r"\bosteopeni\w*\b", r"\bbone mineral\b", r"\bfractures?\b"],
        "policy_focus": "Priority evidence gap: commission dedicated BMD/DXA screening, hip-fracture incidence, and calcium/vitamin D intervention studies in older adults.",
        "screening_tools": ["DXA", "DEXA", "FRAX", "BMD", "T-score"],
    },
    {
        "id": "cognition_dementia",
        "label": "Cognitive Impairment, MCI & Dementia (MNCD)",
        "short": "Cognition & Dementia",
        "category": "Brain & Mental Health",
        "color": "#244B6E",
        "title_patterns": [r"\bcognit", r"\bneurocognit", r"\bdementia\b", r"\balzheimer", r"\bmci\b", r"\bmncd\b", r"\bmemory\b"],
        "body_patterns": [r"\bcognitive impairment\b", r"\bcognitive decline\b", r"\bmild neurocognitive\b", r"\bmajor neurocognitive\b", r"\bdementia\b", r"\bmci\b", r"\bmmse\b", r"\b6-?cit\b"],
        "policy_focus": "Scale early cognitive screening (MMSE / 6-CIT) for illiterate and rural elders; address modifiable vascular, pain, metabolic, and ultra-processed diet risks.",
        "screening_tools": ["MMSE", "6-CIT", "MoCA", "AMT", "CDR", "mini-mental"],
    },
    {
        "id": "falls_mobility",
        "label": "Falls, Balance & Mobility Risk",
        "short": "Falls & Mobility",
        "category": "Geriatric Syndromes",
        "color": "#C06C3A",
        "title_patterns": [r"\bfall(?:s|ing)?\b", r"\bmobility\b", r"\bgait\b", r"\bbalance\b"],
        "body_patterns": [r"\bfall(?:s|ing|ers)?\b", r"\bfall risk\b", r"\bgait speed\b", r"\bdynapenic abdominal obesity\b"],
        "policy_focus": "Embed fall-risk assessment for older adults with low physical activity, depression, dynapenic abdominal obesity, or CKD; pair home-safety modifications with strength training.",
        "screening_tools": ["TUG", "timed up and go", "gait speed", "Berg balance", "Morse"],
    },
    {
        "id": "depression_mental",
        "label": "Depression & Psychological Wellbeing",
        "short": "Depression & Mental",
        "category": "Brain & Mental Health",
        "color": "#5E4366",
        "title_patterns": [r"\bdepress", r"\banxiety\b", r"\bmental health\b", r"\bpsychological\b"],
        "body_patterns": [r"\bdepress(?:ion|ive|ed)\b", r"\bphq-?9\b", r"\bgds\b", r"\banxiety\b"],
        "policy_focus": "Screen older adults routinely with PHQ-9/GDS — prioritizing low-literacy, malnourished, and sarcopenic seniors — and integrate psychosocial support into NCD clinics.",
        "screening_tools": ["PHQ-9", "GDS", "GDS-15", "BDI", "HADS"],
    },
    {
        "id": "loneliness_social",
        "label": "Loneliness, Social Isolation & Health Equity",
        "short": "Loneliness & Equity",
        "category": "Social & Equity",
        "color": "#6E658A",
        "title_patterns": [r"\bloneliness\b", r"\bsocial isolation\b", r"\bsocial frailty\b", r"\bsocial support\b", r"\bgender\b", r"\baddict"],
        "body_patterns": [r"\bloneliness\b", r"\bsocial isolation\b", r"\bsocial frailty\b", r"\billiterate\b", r"\bliteracy\b", r"\bsocioeconomic\b"],
        "policy_focus": "Fund age-friendly community hubs, gender-responsive social participation, and literacy-tailored health outreach to reduce isolation and inequity.",
        "screening_tools": ["UCLA loneliness", "Lubben", "De Jong"],
    },
    {
        "id": "diabetes_metabolic",
        "label": "Type 2 Diabetes, Prediabetes & Metabolic Syndrome",
        "short": "Diabetes & MetS",
        "category": "Cardiometabolic & NCDs",
        "color": "#A43D32",
        "title_patterns": [r"\bdiabet", r"\bt2dm\b", r"\bprediabet", r"\bmetabolic syndrome\b", r"\binsulin resistance\b", r"\bchronic diseases?\b"],
        "body_patterns": [r"\btype 2 diabetes\b", r"\bt2dm\b", r"\bdiabetes\b", r"\bmetabolic syndrome\b", r"\bprediabetes\b", r"\bhoma-?ir\b"],
        "policy_focus": "Strengthen primary-care T2DM and MetS detection (especially among women, homemakers, and those with abdominal obesity); promote healthier dairy/dietary patterns and glycemic monitoring.",
        "screening_tools": ["HbA1c", "FPG", "HOMA-IR", "NCEP", "ATP III", "IDF"],
    },
    {
        "id": "hypertension_cvd",
        "label": "Hypertension, Lipids & Cardiovascular Risk",
        "short": "Hypertension & CVD",
        "category": "Cardiometabolic & NCDs",
        "color": "#8C3B4A",
        "title_patterns": [r"\bhypertens", r"\bblood pressure\b", r"\bcardiovascular\b", r"\bcardiac\b", r"\blipid", r"\bdyslipid", r"\bcholesterol\b", r"\bstatin\b", r"\bldl\b", r"\bhdl\b", r"\bapo b\b"],
        "body_patterns": [r"\bhypertension\b", r"\bblood pressure\b", r"\bdyslipidemia\b", r"\bstatin\b", r"\bcardiovascular\b", r"\bldl\b", r"\bhdl\b"],
        "policy_focus": "Optimize hypertension control, statin adherence, and simple anthropometric/lipid-ratio screening (WHtR, Tg/HDL) for cost-effective CVD risk stratification in older adults.",
        "screening_tools": ["WHtR", "ABSI", "BRI", "BAI", "Framingham", "TG/HDL"],
    },
    {
        "id": "nutrition_malnutrition",
        "label": "Malnutrition, Diet Adequacy & Ultra-Processed Foods",
        "short": "Nutrition & Diet",
        "category": "Nutrition & Micronutrients",
        "color": "#246B5E",
        "title_patterns": [r"\bmalnutrit", r"\bnutrition", r"\bdiet(?:ary)?\b", r"\bfood", r"\bbread\b", r"\begg\b", r"\bdairy\b", r"\bultra-processed\b"],
        "body_patterns": [r"\bmalnutrition\b", r"\bmna\b", r"\bdietary intake\b", r"\bultra-processed\b", r"\bwhole-grain\b", r"\bfood groups?\b"],
        "policy_focus": "Incorporate MNA nutrition screening into routine visits; address micronutrient adequacy, shift subsidies toward whole grains/protein, and curb ultra-processed food intake.",
        "screening_tools": ["MNA", "MNA-SF", "FFQ", "24-hour recall"],
    },
    {
        "id": "vitamin_d_anemia",
        "label": "Vitamin D Deficiency, Trace Elements & Anemia",
        "short": "Vitamin D & Anemia",
        "category": "Nutrition & Micronutrients",
        "color": "#2E8B7A",
        "title_patterns": [r"\bvitamin d\b", r"\banemi[ac]\b", r"\banaemi[ac]\b", r"\btrace element"],
        "body_patterns": [r"\bvitamin d\b", r"\b25\(oh\)d\b", r"\banemia\b", r"\banaemia\b", r"\bhemoglobin\b", r"\biron\b"],
        "policy_focus": "Target seasonal/high-risk vitamin D testing and supplementation alongside anemia screening (especially in frail, obese, diabetic, and oldest-old adults).",
        "screening_tools": ["25(OH)D", "hemoglobin", "Hb", "ferritin"],
    },
    {
        "id": "oral_dental",
        "label": "Oral Health, Tooth Loss & Periodontal Disease",
        "short": "Oral & Dental",
        "category": "Sensory & Oral Health",
        "color": "#3D7A80",
        "title_patterns": [r"\boral health\b", r"\bdental\b", r"\btooth\b", r"\bteeth\b", r"\bperiodont", r"\bedentul", r"\bcaries\b"],
        "body_patterns": [r"\boral health\b", r"\bdental caries\b", r"\bperiodontal\b", r"\btooth loss\b", r"\bedentul\w*\b", r"\bdenture\b"],
        "policy_focus": "Expand subsidized geriatric dental care and denture access, linking oral health screening with diabetes clinics to protect nutrition and glycemic control.",
        "screening_tools": ["DMFT", "CPI", "OHIP"],
    },
    {
        "id": "ckd_pain_sleep",
        "label": "CKD, Chronic Pain, Sleep & Biomarkers",
        "short": "CKD, Pain & Sleep",
        "category": "Clinical & Biomarkers",
        "color": "#45647F",
        "title_patterns": [r"\bchronic kidney\b", r"\bckd\b", r"\bpain\b", r"\bsleep\b", r"\binsomnia\b", r"\binflamm", r"\boxidative\b", r"\bmicrobiota\b", r"\bsirt6\b", r"\bnitric oxide\b"],
        "body_patterns": [r"\bchronic kidney\b", r"\bckd\b", r"\bpain\b", r"\bsleep quality\b", r"\bsleep hygiene\b", r"\binflammatory\b", r"\bgut microbiota\b"],
        "policy_focus": "Coordinate pain management, sleep-hygiene promotion, and eGFR monitoring to curb downstream sarcopenia, cognitive decline, metabolic risk, and falls.",
        "screening_tools": ["PSQI", "eGFR", "CKD-EPI", "VAS", "STOP-Bang"],
    },
    {
        "id": "immunization_polypharmacy",
        "label": "Immunization, Infectious Disease & Polypharmacy",
        "short": "Vaccines & Polypharmacy",
        "category": "Prevention & Safety",
        "color": "#557A46",
        "title_patterns": [r"\bvaccin", r"\bimmun", r"\btetanus\b", r"\bhepatitis\b", r"\binfectio", r"\bpolypharmacy\b"],
        "body_patterns": [r"\btetanus\b", r"\bhepatitis b\b", r"\bimmuniz\w*\b", r"\bvaccin\w*\b", r"\bpolypharmacy\b"],
        "policy_focus": "Launch adult booster catch-up (notably tetanus where >70% lacked immunity) and hepatitis B surveillance; commission dedicated polypharmacy/deprescribing studies.",
        "screening_tools": ["Beers Criteria", "STOPP/START", "anti-HBs"],
    },
]

_COMPILED_KPIS = [
    {
        **k,
        "title_rx": [re.compile(p, re.I) for p in k["title_patterns"]],
        "body_rx": [re.compile(p, re.I) for p in k["body_patterns"]],
    }
    for k in ELDERLY_KPIS
]

STUDY_DESIGN_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Systematic Review / Meta-analysis", re.compile(r"\b(?:systematic review|meta-analysis|meta analysis|scoping review|umbrella review)\b", re.I)),
    ("Study Protocol / Cohort Profile", re.compile(r"\b(?:study protocol|cohort profile|protocol for|rationale and design|design and methodology)\b", re.I)),
    ("Randomized Trial / Intervention", re.compile(r"\b(?:randomized controlled|randomised controlled|clinical trial|double-blind|intervention group|quasi-experimental)\b", re.I)),
    ("Validation / Psychometric", re.compile(r"\b(?:validation|validity and reliability|psychometric|cross-cultural adaptation|translation and validation)\b", re.I)),
    ("Prediction / ML / Diagnostic", re.compile(r"\b(?:machine learning|deep learning|random forest|xgboost|prediction model|nomogram|roc curve|auroc)\b", re.I)),
    ("Longitudinal / Cohort", re.compile(r"\b(?:longitudinal|prospective cohort|retrospective cohort|5-year follow|follow-up|incident |incidence of|hazard ratio|cox regression|cox proportional|survival analysis)\b", re.I)),
    ("Case-Control", re.compile(r"\bcase-control\b", re.I)),
    ("Qualitative / Mixed Methods", re.compile(r"\b(?:qualitative study|semi-structured interview|focus group|thematic analysis|mixed-methods|mixed methods)\b", re.I)),
    ("Cross-Sectional", re.compile(r"\b(?:cross-sectional|cross sectional|prevalence of)\b", re.I)),
]

STAT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Adjusted OR (aOR)", re.compile(r"\b(?:aOR|adjusted\s+odds\s+ratio|adjusted\s+OR)\s*(?:=|of|was|:|\s)\s*(\d+(?:\.\d+)?)\s*(?:\(?\s*95%?\s*CI[:\s,=]*([\d.]+\s*[-–—,to]+\s*[\d.]+)\s*\)?)?", re.I)),
    ("Odds Ratio (OR)", re.compile(r"(?<![a-zA-Z])(?:OR|odds\s+ratio)\s*(?:=|:|\bof\b|\bwas\b)\s*(\d+(?:\.\d+)?)\s*(?:\(?\s*95%?\s*CI[:\s,=]*([\d.]+\s*[-–—,to]+\s*[\d.]+)\s*\)?)?", re.I)),
    ("Hazard Ratio (HR/aHR)", re.compile(r"\b(?:aHR|HR|adjusted\s+hazard\s+ratio|hazard\s+ratio)\s*(?:=|of|was|:|\s)\s*(\d+(?:\.\d+)?)\s*(?:\(?\s*95%?\s*CI[:\s,=]*([\d.]+\s*[-–—,to]+\s*[\d.]+)\s*\)?)?", re.I)),
    ("Risk/Rate Ratio (RR/PR)", re.compile(r"\b(?:aRR|RR|IRR|PR|aPR|risk\s+ratio|relative\s+risk|prevalence\s+ratio)\s*(?:=|:|\bof\b|\bwas\b)\s*(\d+(?:\.\d+)?)\s*(?:\(?\s*95%?\s*CI[:\s,=]*([\d.]+\s*[-–—,to]+\s*[\d.]+)\s*\)?)?", re.I)),
    ("Regression Beta (β)", re.compile(r"(?:β|beta)\s*(?:=|:)\s*(-?\d+(?:\.\d+)?)\s*(?:\(?\s*95%?\s*CI[:\s,=]*([-]?[\d.]+\s*[-–—,to]+\s*[-]?[\d.]+)\s*\)?)?", re.I)),
    ("Correlation (r)", re.compile(r"(?<![a-zA-Z])r\s*(?:=)\s*(-?0?\.\d+)\b", re.I)),
    ("AUROC / AUC", re.compile(r"\b(?:AUROC|AUC|area under the curve)\s*(?:=|of|was|:|\s)\s*(0?\.\d{2,3}|\d{2}(?:\.\d+)?%?)\b", re.I)),
    ("Prevalence / Rate (%)", re.compile(r"\b(?:prevalence|incidence|proportion|rate|frequency|overall|lacked immunity|diagnosed with|had hypertension|had cognitive|had diabetes|were malnourished|at risk of malnutrition|vitamin d deficien\w*|vitamin d insufficien\w*|sarcopeni\w*|frailty|anemia|depression|fallers?)\b[^.;]{0,75}?(\d{1,2}(?:\.\d{1,2})?\s*%)", re.I)),
    ("General % Finding", re.compile(r"\b(\d{1,2}(?:\.\d{1,2})?\s*%)\s+(?:of\s+(?:the\s+)?(?:participants|older adults|elderly|patients|individuals|subjects|women|men|population|respondents))", re.I)),
]

PVAL_PATTERN = re.compile(r"\b[pP]\s*(?:[=<>≤≥])\s*(0?\.\d+(?:\s*[×x*]\s*10[-−]\d+)?|0\.001|0\.05|0\.01)\b")
CI_PATTERN = re.compile(r"95%?\s*CI[:\s,=]*(?:\[|\()?\s*(-?\d+(?:\.\d+)?\s*(?:[-–—,]|to)\s*-?\d+(?:\.\d+)?)\s*(?:\]|\))?", re.I)
CI_PARSE_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:[-–—,]|to)\s*(-?\d+(?:\.\d+)?)", re.I)

SAMPLE_PATTERNS = [
    re.compile(r"\b(?:total of|sample of|cohort of|enrolled|included|comprising|analyzed|analysed|evaluating|among|recruited|baseline data from|data from)\s+(?:N|n)?\s*=?\s*([\d,]{2,7})\s*(?:older adults|elderly|participants|individuals|patients|subjects|people|adults|community-dwelling)", re.I),
    re.compile(r"\b(?:N|n)\s*=\s*([\d,]{2,7})\b"),
    re.compile(r"\b([\d,]{2,7})\s+(?:older adults|elderly (?:individuals|participants|adults|people)|community-dwelling (?:older adults|adults|elderly)|participants|subjects|patients)\b", re.I),
]

SUBGROUP_BEFORE_RE = re.compile(r"\b(?:frail|non-?frail|pre-?frail|cases?|controls?|group\s*[a-c1-3]?|depressed|sarcopenic|diabetic|obese|normal|mild|moderate|severe|cluster\s*\d)\s*[\(\[]?\s*$", re.I)
SUBGROUP_AFTER_RE = re.compile(r"^\s*(?:men|women|males?|females?|boys?|girls?)\s+and\s+[\d,]+", re.I)

POLICY_SIGNAL_PATTERN = re.compile(
    r"\b(?:policy|policymakers?|public health|recommend(?:ed|s|ation)?|interventions?|screening|prevent(?:ion|ive|ing)|programs?|strateg(?:y|ies)|should be|warrant(?:s|ed)?|essential|crucial|priority|prioritize|burden|cost-effective|health system|clinicians?|healthcare providers?|integrated care|targeted|early detection|awareness|campaign)\b",
    re.I,
)

# Detect statements that cite external literature rather than this study's own local cohort
EXTERNAL_LIT_RE = re.compile(
    r"(?:\bet al\.?\b|\bmeta-?analysis reported\b|\bsystematic review (?:found|reported)\b|\bother studies\b|\bprevious stud(?:y|ies)\b|\bin spain\b|\bin saudi arabia\b|\bin lebanon\b|\bin tehran\b|\bin china\b|\bin japan\b|\bin korea\b|\bin the u\.?s\.?\b|\bin europe\b|\bglobally\b|\bworldwide\b)",
    re.I,
)

# Skip glossary / abbreviation / boilerplate lines
SKIP_SENTENCE_RE = re.compile(
    r"(?:all rights reserved|creative commons|conflict of interest|competing interests?|ethics approval|informed consent|supplementary|availability of data|correspond(?:ing|ence)|orcid|copyright|©|figure \d|table \d|doi:\s*10\.|http[s]?://|funding:|author contributions|abbreviations:|htn:\s*hypertensive|bmi:\s*body mass index)",
    re.I,
)

AGE_PATTERN = re.compile(r"(?:aged|age[s]?)\s*(?:≥|>=|>|of)?\s*(\d{2})\s*(?:years|\+|and older|or older|-year-old|to\s+\d{2})", re.I)
FOLLOWUP_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*-?\s*(year|month|week)s?\s+(?:of\s+)?follow-?up", re.I)


def norm_title(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (title or "").lower()).strip()


def split_sentences(text: str) -> list[str]:
    if not text:
        return []
    clean = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])", clean)
    return [p.strip() for p in parts if 25 <= len(p.strip()) <= 520]


def parse_ci_bounds(ci_text: str) -> tuple[float | None, float | None]:
    if not ci_text:
        return None, None
    m = CI_PARSE_RE.search(ci_text)
    if not m:
        return None, None
    try:
        lo, hi = float(m.group(1)), float(m.group(2))
        if lo > hi:
            lo, hi = hi, lo
        return lo, hi
    except ValueError:
        return None, None


def classify_kpis(title: str, body_text: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return (matched_kpis_sorted, dedicated_title_kpi_ids)."""
    dedicated = []
    hits = []
    for k in _COMPILED_KPIS:
        t_score = sum(1 for rx in k["title_rx"] if rx.search(title))
        b_score = sum(len(rx.findall(body_text)) for rx in k["body_rx"])
        if t_score > 0:
            dedicated.append(k["id"])
        total_score = t_score * 10 + min(b_score, 12)
        if t_score > 0 or b_score >= 2:
            hits.append(
                {
                    "id": k["id"],
                    "label": k["label"],
                    "short": k["short"],
                    "color": k["color"],
                    "category": k["category"],
                    "dedicated": t_score > 0,
                    "score": total_score,
                }
            )
    hits.sort(key=lambda h: (1 if h["dedicated"] else 0, h["score"]), reverse=True)
    return hits, dedicated


def classify_study_design(title: str, abstract: str, pub_types: list[str], doi: str) -> str:
    if doi.startswith("10.21203/rs."):
        return "Preprint (Research Square)"
    combined = f"{title} {' '.join(pub_types)} {abstract}"
    for label, pat in STUDY_DESIGN_RULES:
        if pat.search(combined):
            return label
    return "Observational / Other"


# Reviewed analytic samples. Omit conflicting or multi-population totals.
REVIEWED_SAMPLES = {
    "10.1186/s12877-021-02518-x": (1417, "1417 geriatric"),
    "10.1007/s40200-026-01962-z": (1324, "1324 older"),
    "10.1007/s40200-025-01784-5": (1278, '1278 participants'),
    "10.1002/cre2.70170": (1017, '1017 participants'),
    "10.1186/s43042-022-00366-x": None,
    "10.34785/bums024.2022.026": (230, '230 older adults'),
    "10.1186/s12877-024-04944-z": (1348, '1348 participants'),
    "10.3389/fnut.2026.1808784": None,
    "10.1007/s40520-025-03092-7": None,
    "10.1007/s40520-025-03162-w": (1325, '1,325 older adults'),
    "10.1186/s12877-023-04469-x": (1344, '1344 participants were analyzed'),
    "10.47176/mjiri.35.86": (1396, '1396 people aged'),
    "10.1016/j.tjnut.2023.06.033": (1219, '1219 participants'),
    "10.1038/s41598-024-81551-3": (104, '40 participants were selected as controls, while 64 participants'),
    "10.34785/bums024.2022.009": (186, '186 individuals'),
    "10.1007/s40520-024-02904-6": (1344, '1344 eligible participants'),
}


def extract_sample_size(title: str, abstract: str, methods: str, results: str) -> tuple[int | None, str]:
    search_order = [
        ("Abstract", abstract),
        ("Title", title),
        ("Methods", methods[:6000]),
        ("Results", results[:5000]),
    ]
    for pat_idx, pat in enumerate(SAMPLE_PATTERNS):
        for sec_name, text in search_order:
            if not text:
                continue
            for sent in split_sentences(text):
                if SKIP_SENTENCE_RE.search(sent):
                    continue
                for m in pat.finditer(sent):
                    raw_num = m.group(1).replace(",", "").strip()
                    if not raw_num.isdigit():
                        continue
                    val = int(raw_num)
                    if 1990 <= val <= 2030 and pat_idx == 1 and "participant" not in sent.lower() and "older" not in sent.lower():
                        continue
                    before_ctx = sent[max(0, m.start() - 30):m.start()]
                    after_ctx = sent[m.end():m.end() + 35]
                    if SUBGROUP_BEFORE_RE.search(before_ctx) or SUBGROUP_AFTER_RE.search(after_ctx):
                        continue
                    split_m = re.search(r"\b(\d[\d,]*)\s+(?:men|males?)\s+and\s+(\d[\d,]*)\s+(?:women|females?)\b", sent, re.I)
                    if split_m and raw_num in {split_m.group(1).replace(",", ""), split_m.group(2).replace(",", "")}:
                        total_mf = int(split_m.group(1).replace(",", "")) + int(split_m.group(2).replace(",", ""))
                        if 30 <= total_mf <= 500000:
                            return total_mf, f"[{sec_name}] {sent}"
                    if 30 <= val <= 500000:
                        return val, f"[{sec_name}] {sent}"
    return None, ""


def detect_tools_in_text(text: str) -> list[str]:
    found = set()
    low = text.lower()
    for k in ELDERLY_KPIS:
        for tool in k["screening_tools"]:
            if len(tool) <= 3:
                if re.search(rf"\b{re.escape(tool)}\b", text):
                    found.add(tool)
            elif tool.lower() in low:
                found.add(tool)
    return sorted(found)


def assign_finding_kpi(sent: str, default_kpi_id: str, default_kpi_label: str) -> tuple[str, str]:
    best = None
    best_score = 0
    for k in _COMPILED_KPIS:
        sc = sum(1 for rx in k["body_rx"] if rx.search(sent))
        if sc > best_score:
            best_score = sc
            best = k
    if best and best_score >= 1:
        return best["id"], best["label"]
    return default_kpi_id, default_kpi_label


def extract_quantitative_findings(
    art: dict[str, Any],
    ext: dict[str, Any],
    primary_kpi_id: str,
    primary_kpi_label: str,
    is_dup_study: bool,
) -> list[dict[str, Any]]:
    is_ft = bool(ext.get("is_fulltext"))
    source_level = "FULL_TEXT" if is_ft else ("ABSTRACT" if art.get("abstract") else "NONE")
    sections = ext.get("sections") or {}

    ordered_sections: list[tuple[str, str]] = []
    if is_ft:
        if sections.get("abstract"):
            ordered_sections.append(("Abstract", sections["abstract"][:6000]))
        elif art.get("abstract"):
            ordered_sections.append(("Abstract", art["abstract"]))
        if sections.get("results"):
            ordered_sections.append(("Results", sections["results"][:32000]))
        if sections.get("conclusion"):
            ordered_sections.append(("Conclusion", sections["conclusion"][:10000]))
        if sections.get("discussion"):
            ordered_sections.append(("Discussion", sections["discussion"][:10000]))
    elif art.get("abstract"):
        ordered_sections.append(("Abstract", art["abstract"]))

    findings: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    max_per_article = 18 if is_ft else 10

    for sec_name, sec_text in ordered_sections:
        for sent in split_sentences(sec_text):
            if SKIP_SENTENCE_RE.search(sent):
                continue
            # Reject abbreviation glossary sentences (3+ colon-separated definitions)
            if len(re.findall(r"\b[A-Z]{2,5}:", sent)) >= 3:
                continue
            origin = "LITERATURE_CONTEXT" if (sec_name == "Discussion" and EXTERNAL_LIT_RE.search(sent)) else ("LITERATURE_CONTEXT" if EXTERNAL_LIT_RE.search(sent) else "LOCAL_COHORT")
            low_s = sent.lower()
            for metric_type, pat in STAT_PATTERNS:
                for m in pat.finditer(sent):
                    val = re.sub(r"\s+%", "%", m.group(1).strip())
                    num_f: float | None = None
                    if metric_type in {"Prevalence / Rate (%)", "General % Finding"}:
                        span_after = sent[m.end():m.end() + 20].lower()
                        if val.startswith(("95%", "99%", "90%")) and ("ci" in span_after or "confidence" in span_after):
                            continue
                        try:
                            num_f = float(val.replace("%", "").strip())
                            if num_f <= 0 or num_f > 100:
                                continue
                        except ValueError:
                            continue
                    elif metric_type in {"Odds Ratio (OR)", "Adjusted OR (aOR)", "Hazard Ratio (HR/aHR)", "Risk/Rate Ratio (RR/PR)"}:
                        try:
                            num_f = float(val)
                            if num_f <= 0 or num_f > 60:
                                continue
                        except ValueError:
                            continue
                        if metric_type == "Odds Ratio (OR)" and re.search(r"\b(?:aOR|adjusted\s+OR|adjusted\s+odds)", sent[max(0, m.start() - 12):m.end()], re.I):
                            continue
                    elif metric_type == "AUROC / AUC":
                        if "%" not in val:
                            try:
                                num_f = float(val)
                                if not (0.45 <= num_f <= 1.0):
                                    continue
                            except ValueError:
                                continue
                    else:
                        try:
                            num_f = float(val)
                        except ValueError:
                            num_f = None

                    ci_txt = ""
                    if m.lastindex and m.lastindex >= 2 and m.group(2):
                        ci_txt = m.group(2).strip()
                    else:
                        cm = CI_PATTERN.search(sent[m.start():m.end() + 65])
                        if cm:
                            ci_txt = cm.group(1).strip()
                    ci_low, ci_high = parse_ci_bounds(ci_txt)

                    pm = PVAL_PATTERN.search(sent[m.start():m.end() + 95]) or PVAL_PATTERN.search(sent)
                    p_txt = pm.group(0).strip() if pm else ""

                    ci_norm = re.sub(r"[^0-9.\-]", "", ci_txt.replace("to", "-").replace("–", "-").replace("—", "-"))
                    dedup_key = f"{metric_type}|{val}|{ci_norm}" if ci_norm else f"{metric_type}|{val}|{re.sub(r'[^a-z0-9]', '', sent[:45].lower())}"
                    if dedup_key in seen_keys:
                        continue
                    seen_keys.add(dedup_key)

                    kpi_id, kpi_label = assign_finding_kpi(sent, primary_kpi_id, primary_kpi_label)
                    findings.append(
                        {
                            "article_id": art["article_id"],
                            "doi": art["doi"],
                            "year": art.get("year"),
                            "journal": art.get("journal") or "",
                            "kpi_id": kpi_id,
                            "domain": kpi_label,
                            "metric_type": metric_type,
                            "value": val,
                            "numeric_value": num_f,
                            "ci_95": ci_txt,
                            "ci_low": ci_low,
                            "ci_high": ci_high,
                            "p_value": p_txt,
                            "section": sec_name,
                            "source_level": source_level,
                            "origin": origin,
                            "is_duplicate_study": is_dup_study,
                            "evidence_quote": sent,
                            "apa_citation": art.get("apa_citation") or "",
                            "doi_url": art.get("doi_url") or "",
                            "pubmed_url": art.get("pubmed_url") or "",
                            "pmc_url": art.get("pmc_url") or "",
                        }
                    )
                    if len(findings) >= max_per_article:
                        return findings
    return findings


def extract_policy_takeaways(art: dict[str, Any], ext: dict[str, Any], primary_kpi_id: str, primary_kpi_label: str) -> list[dict[str, Any]]:
    is_ft = bool(ext.get("is_fulltext"))
    sections = ext.get("sections") or {}
    source_level = "FULL_TEXT" if is_ft else ("ABSTRACT" if art.get("abstract") else "NONE")

    candidates_text: list[tuple[str, str]] = []
    if is_ft and sections.get("conclusion"):
        candidates_text.append(("Conclusion", sections["conclusion"][:8000]))
    if art.get("abstract"):
        candidates_text.append(("Abstract", art["abstract"]))
    if is_ft and sections.get("discussion"):
        candidates_text.append(("Discussion", sections["discussion"][-5000:]))

    takeaways: list[dict[str, Any]] = []
    seen: set[str] = set()
    for sec_name, txt in candidates_text:
        for sent in split_sentences(txt):
            if SKIP_SENTENCE_RE.search(sent):
                continue
            matches = POLICY_SIGNAL_PATTERN.findall(sent)
            if not matches:
                continue
            score = len(set(m.lower() for m in matches)) + (2 if sec_name == "Conclusion" else 0)
            if re.search(r"\b(?:conclud|recommend|polic|public health|should|warrant|intervention|screening|program|priorit)", sent, re.I):
                score += 2
            if score < 2:
                continue
            norm = re.sub(r"[^a-z0-9]", "", sent[:60].lower())
            if norm in seen:
                continue
            seen.add(norm)
            takeaways.append(
                {
                    "article_id": art["article_id"],
                    "doi": art["doi"],
                    "year": art.get("year"),
                    "kpi_id": primary_kpi_id,
                    "domain": primary_kpi_label,
                    "section": sec_name,
                    "source_level": "ABSTRACT" if sec_name == "Abstract" else source_level,
                    "signal_score": score,
                    "signals": sorted(set(m.lower() for m in matches))[:6],
                    "statement": sent,
                    "apa_citation": art.get("apa_citation") or "",
                    "doi_url": art.get("doi_url") or "",
                }
            )
    takeaways.sort(key=lambda t: t["signal_score"], reverse=True)
    return takeaways[:3]


def build_curated_prevalence_benchmarks(all_quant: list[dict[str, Any]], enriched_articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract clean, verified, OVERALL local-cohort headline prevalence estimates for policymaker KPI comparison."""
    kpi_color = {k["id"]: k["color"] for k in ELDERLY_KPIS}
    art_map = {a["article_id"]: a for a in enriched_articles if not a["is_duplicate_study"]}

    # Dynamic extraction rules: (key, label, kpi_id, regex capturing the exact overall %)
    # Runs against verified article abstracts (and full-text Results for articles with full text), prioritizing FULL_TEXT & non-subgroup wording.
    rules: list[tuple[str, str, str, re.Pattern[str]]] = [
        ("probable_sarcopenia", "Probable Sarcopenia", "sarcopenia_muscle", re.compile(r"\((\d{1,2}\.\d{1,2})%\)\s+were identified with probable sarcopenia|probable sarcopenia\s*\((\d{1,2}\.\d{1,2})%\)", re.I)),
        ("confirmed_sarcopenia", "Confirmed Sarcopenia", "sarcopenia_muscle", re.compile(r"\((\d{1,2}\.\d{1,2})%\)\s+had sarcopenia", re.I)),
        ("cognitive_impairment_6cit", "Cognitive Impairment (6-CIT)", "cognition_dementia", re.compile(r"(\d{1,2}\.\d{1,2})%\s+of the participants had cognitive impairment according to \(6-CIT|(\d{1,2}\.\d{1,2})%\s+based on 6-CIT", re.I)),
        ("cognitive_impairment_mmse", "Cognitive Impairment (MMSE)", "cognition_dementia", re.compile(r"MMSE test,\s*(\d{1,2}\.\d{1,2})%|(\d{1,2}\.\d{1,2})%\s+had cognitive decline based on \(MMSE", re.I)),
        ("frailty_any", "Any Frailty (Multi-domain)", "frailty", re.compile(r"Some type of frailty had been experienced by\s*(\d{1,2}\.\d{1,2})\s*%", re.I)),
        ("frailty_index", "Frailty index (age-standardized)", "frailty", re.compile(r"(\d{1,2}\.\d{1,2})%\s+according to the frailty index", re.I)),
        ("frailty_phenotype", "Frailty phenotype (age-standardized)", "frailty", re.compile(r"(\d{1,2}\.\d{1,2})%\s+according to the frailty phenotype", re.I)),
        ("hypertension", "Hypertension", "hypertension_cvd", re.compile(r"(\d{1,2}\.\d{1,2})%\s+had hypertension", re.I)),
        ("t2dm_wave1", "Type 2 Diabetes (Wave 1)", "diabetes_metabolic", re.compile(r"T2DM prevalence of\s*(\d{1,2}\.\d{1,2})%|(\d{1,2}\.\d{1,2})%\s+of participants were diagnosed with T2DM", re.I)),
        ("t2dm_wave2", "Diabetes Mellitus (Wave 2)", "diabetes_metabolic", re.compile(r"(\d{1,2}\.\d{1,2})%\)\s+had DM\.", re.I)),
        ("depression_overall", "Depression (Overall, PHQ-9)", "depression_mental", re.compile(r"\((\d{1,2}\.\d{1,2})%\)\s+had depression|268\s*\((\d{1,2}(?:\.\d{1,2})?)%\)\s+were diagnosed with depression", re.I)),
        ("malnutrition_risk", "At Risk of Malnutrition (MNA)", "nutrition_malnutrition", re.compile(r"and\s+(\d{1,2}\.\d{1,2})\s*%\s+of the participants,\s*respectively", re.I)),
        ("vit_d_insuff", "Vitamin D Insufficiency", "vitamin_d_anemia", re.compile(r"\((\d{1,2}\.\d{1,2})%\)\s+were vitamin D insufficient", re.I)),
        ("vit_d_def", "Vitamin D deficiency (<12 ng/mL)", "vitamin_d_anemia", re.compile(r"(\d{1,2}\.\d{1,2})%\s*\(\s*n\s*=\s*111\) of the participants had VDD", re.I)),
        ("anemia_age_std", "Anemia (Age-Standardized)", "vitamin_d_anemia", re.compile(r"age-standardized prevalence.*?(\d{1,2}\.\d{1,2})\s*%", re.I)),
        ("anemia_crude", "Anemia (Crude)", "vitamin_d_anemia", re.compile(r"crude prevalence of anemia was\s*(\d{1,2}\.\d{1,2})\s*%", re.I)),
        ("periodontitis_oral", "Periodontitis (without diabetes)", "oral_dental", re.compile(r"prevalence of periodontitis[^.]*?without DM[^.]*?(\d{1,2}\.\d{1,2})%", re.I)),
        ("tetanus_nonimmune", "Lack of Tetanus Immunity", "immunization_polypharmacy", re.compile(r"\((\d{1,2}(?:\.\d+)?)%\) cases lacked immunity against tetanus", re.I)),
        ("illiteracy", "Illiteracy (Equity Indicator)", "loneliness_social", re.compile(r"\((\d{1,2}\.\d{1,2})%\)\s+were classified as illiterate", re.I)),
    ]

    # Build searchable sentence pool from unique articles (Abstract + Results sections)
    sent_pool: list[tuple[dict[str, Any], str, str]] = []
    for a in art_map.values():
        ext_path = TEXT_DIR / f"{a['doi'].replace('/', '_').replace(':', '_')}.json"
        if a.get("abstract"):
            for s_txt in split_sentences(a["abstract"]):
                sent_pool.append((a, "Abstract", s_txt))
    # Also scan pre-extracted quantitative findings quotes (captures Results sections cleanly)
    for f in all_quant:
        if f["is_duplicate_study"] or f["origin"] != "LOCAL_COHORT":
            continue
        a = art_map.get(f["article_id"])
        if a:
            sent_pool.append((a, f["section"], f["evidence_quote"]))

    out = []
    for key, label, kpi_id, rx in rules:
        hits = []
        for a, sec_name, s_txt in sent_pool:
            m = rx.search(s_txt)
            if not m:
                continue
            val_str = next((g for g in m.groups() if g), None)
            if not val_str:
                continue
            val_f = float(val_str)
            if not (0.5 <= val_f <= 95.0):
                continue
            hits.append((1 if a["is_fulltext"] else 0, 1 if sec_name in {"Abstract", "Results"} else 0, a, sec_name, s_txt, round(val_f, 2)))
        if not hits:
            continue
        hits.sort(key=lambda x: (x[0], x[1]), reverse=True)
        _, _, a, sec_name, s_txt, val_f = hits[0]
        val_disp = f"{val_f:.2f}%".replace(".00%", "%")
        out.append(
            {
                "id": key,
                "label": label,
                "kpi_id": kpi_id,
                "color": kpi_color.get(kpi_id, "#244B6E"),
                "value_pct": val_f,
                "value_text": val_disp,
                "article_id": a["article_id"],
                "doi": a["doi"],
                "year": a["year"],
                "source_level": "ABSTRACT" if sec_name == "Abstract" else "FULL_TEXT",
                "section": sec_name,
                "evidence_quote": s_txt,
                "apa_citation": a["apa_citation"],
            }
        )
    # ART-014 Table 1 confirms the counts also found in ART-059.
    counts = {
        ("ART-014", "cognitive_impairment_mmse"): (789, 1353),
        ("ART-014", "cognitive_impairment_6cit"): (869, 1353),
        ("ART-011", "t2dm_wave1"): (366, 1348),
        ("ART-063", "tetanus_nonimmune"): (132, 186),
        ("ART-065", "vit_d_def"): (111, 1319),
        ("ART-026", "periodontitis_oral"): (110, 335),
    }
    for item in out:
        pair = counts.get((item["article_id"], item["id"]))
        if pair:
            item["numerator"], item["denominator"] = pair
    out.sort(key=lambda x: x["value_pct"], reverse=True)
    return out


def detect_corpus_label(articles: list[dict[str, Any]]) -> str:
    acronyms = Counter()
    ignore = {"COVID", "SARS", "WHO", "BMI", "LDL", "HDL", "CVD", "CKD", "ADL", "IADL", "MMSE", "MOCA", "DNA", "RNA", "ROC", "AUC", "IRAN", "USA", "PMID", "DOI", "SPSS", "STROBE"}
    for a in articles:
        for tok in re.findall(r"\b([A-Z]{3,6})\b", a.get("title") or ""):
            if tok not in ignore:
                acronyms[tok] += 1
    if acronyms:
        top, cnt = acronyms.most_common(1)[0]
        if cnt >= max(3, int(len(articles) * 0.1)):
            return f"{top} Healthy Aging Corpus"
    return "Elderly Policy Brief Corpus"


def build_topic_network(enriched_articles: list[dict[str, Any]], kpi_scorecard: list[dict[str, Any]]) -> dict[str, Any]:
    nodes, links = [], []
    for k in kpi_scorecard:
        if k["unique_studies_any"] == 0:
            continue
        nodes.append(
            {
                "id": f"kpi:{k['id']}",
                "label": k["short"],
                "full_label": k["label"],
                "group": "kpi",
                "color": k["color"],
                "count": k["unique_studies_dedicated"] or k["unique_studies_any"],
                "article_ids": k["dedicated_article_ids"] if k["dedicated_article_ids"] else k["all_article_ids"],
            }
        )

    kw_articles: dict[str, list[str]] = defaultdict(list)
    for a in enriched_articles:
        if a["is_duplicate_study"]:
            continue
        terms = set()
        for t in (a.get("mesh_terms") or []) + (a.get("keywords") or []):
            tl = t.strip().lower()
            if 3 <= len(tl) <= 32 and tl not in {"humans", "aged", "male", "female", "adult", "middle aged", "aged, 80 and over", "cross-sectional studies", "iran", "older adults", "elderly", "aging"}:
                terms.add(tl)
        for tl in terms:
            kw_articles[tl].append(a["article_id"])

    top_kws = [(k, ids) for k, ids in kw_articles.items() if len(ids) >= 3]
    top_kws.sort(key=lambda kv: len(kv[1]), reverse=True)
    top_kws = top_kws[:24]

    for kw, ids in top_kws:
        nodes.append({"id": f"kw:{kw}", "label": kw.title(), "group": "keyword", "color": "#5C6F7E", "count": len(ids), "article_ids": sorted(set(ids))})

    # KPI-to-KPI co-occurrence across unique studies
    pair_cnt: Counter[tuple[str, str]] = Counter()
    pair_arts: dict[tuple[str, str], list[str]] = defaultdict(list)
    for a in enriched_articles:
        if a["is_duplicate_study"]:
            continue
        kids = sorted(k["id"] for k in a["kpis"] if k["dedicated"] or k["score"] >= 3)
        for i in range(len(kids)):
            for j in range(i + 1, len(kids)):
                pair = (f"kpi:{kids[i]}", f"kpi:{kids[j]}")
                pair_cnt[pair] += 1
                pair_arts[pair].append(a["article_id"])
    for (u, v), w in pair_cnt.items():
        if w >= 2:
            links.append({"source": u, "target": v, "weight": w, "kind": "kpi-kpi", "article_ids": sorted(set(pair_arts[(u, v)]))})

    kpi_sets = {k["id"]: set(k["all_article_ids"]) for k in kpi_scorecard}
    for kw, kw_ids in top_kws:
        kset = set(kw_ids)
        for k in kpi_scorecard:
            overlap = sorted(kset & kpi_sets[k["id"]])
            if len(overlap) >= 2:
                links.append({"source": f"kpi:{k['id']}", "target": f"kw:{kw}", "weight": len(overlap), "kind": "kpi-keyword", "article_ids": overlap})

    return {"nodes": nodes, "links": links}


def _style_header(ws, row: int = 1, fill_hex: str = "1B2836") -> None:
    fill = PatternFill("solid", fgColor=fill_hex)
    font = Font(color="FFFFFF", bold=True, size=10)
    for c in ws[row]:
        c.fill = fill
        c.font = font
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 25


def _auto_fit(ws, max_w: int = 62) -> None:
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        vals = [len(str(ws.cell(r, col_idx).value or "")) for r in range(1, min(ws.max_row + 1, 160))]
        ws.column_dimensions[col_letter].width = min(max(max(vals, default=10) + 2, 10), max_w)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    """Load Step 2 attempt diagnostics when available (used for missing-fulltext export)."""
    manifest_path = FULLTEXT_DIR / "fulltext_manifest.json"
    if not manifest_path.exists():
        return {}
    try:
        with manifest_path.open("r", encoding="utf-8") as fh:
            rows = json.load(fh)
        return {r.get("article_id"): r for r in rows if r.get("article_id")}
    except Exception:
        return {}


def _attempt_summary(manifest_row: dict[str, Any] | None) -> str:
    if not manifest_row:
        return "No attempt diagnostics available."
    attempts = manifest_row.get("attempts") or []
    if not attempts:
        return "No download attempts recorded."
    counts = Counter(str(a.get("result") or "UNKNOWN") for a in attempts)
    detail = ", ".join(f"{k} ×{v}" for k, v in counts.most_common())
    return f"{len(attempts)} attempts: {detail}"


def _missing_fulltext_rows(data: dict[str, Any]) -> list[list[Any]]:
    manifest_by_id = _load_manifest_by_id()
    rows: list[list[Any]] = []
    for idx, a in enumerate([x for x in data["articles"] if not x["is_fulltext"]], start=1):
        status = a["extraction_status"]
        status_fa = {"ABSTRACT_ONLY": "فقط چکیده", "METADATA_ONLY": "فقط فراداده"}.get(status, status)
        next_step = (
            "Full text was not retrieved by the pipeline; check the publisher/PMC links manually or request it through the library."
            if status == "ABSTRACT_ONLY"
            else "No abstract or full text was retrieved; verify the DOI and request the paper through the library."
        )
        rows.append(
            [
                idx,
                a["article_id"],
                a["title"],
                a["doi"],
                a["doi_url"],
                a["year"],
                a["journal"],
                a["first_author"],
                status,
                status_fa,
                a.get("pubmed_url") or "",
                a.get("pmc_url") or "",
                a.get("openalex_url") or "",
                a.get("europepmc_url") or "",
                "Duplicate preprint" if a.get("is_duplicate_study") else "Unique study",
                _attempt_summary(manifest_by_id.get(a["article_id"])),
                next_step,
            ]
        )
    return rows


def export_missing_fulltext_excel(data: dict[str, Any], out_path: Path) -> int:
    """Export every DOI record whose full text was not retrieved by Step 2.

    The wording is deliberately "not retrieved by the pipeline" rather than
    "does not exist": many records are open access but were blocked by HTTP 403
    or publisher challenge pages during the automated attempt.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Missing Full Text"
    headers = [
        "#", "Article ID", "Name (Article Title)", "DOI", "DOI Link", "Year", "Journal",
        "First Author", "Access Status", "Access Status (FA)", "PubMed", "PMC", "OpenAlex",
        "Europe PMC", "Record Type", "Last Attempt Summary", "Suggested Next Step",
    ]
    ws.append(headers)
    _style_header(ws, fill_hex="1B3A3A")
    rows = _missing_fulltext_rows(data)
    for row in rows:
        ws.append(row)
    # Hyperlinks for URL columns.
    for r_idx in range(2, ws.max_row + 1):
        for col_idx in (5, 11, 12, 13, 14):
            cell = ws.cell(row=r_idx, column=col_idx)
            url = str(cell.value or "")
            if url.startswith("http"):
                cell.hyperlink = url
                cell.style = "Hyperlink"
        ws.cell(row=r_idx, column=4).number_format = "@"
        ws.cell(row=r_idx, column=3).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=r_idx, column=16).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=r_idx, column=17).alignment = Alignment(wrap_text=True, vertical="top")
    widths = {
        "A": 5, "B": 10, "C": 58, "D": 34, "E": 40, "F": 8, "G": 28, "H": 20, "I": 16,
        "J": 14, "K": 34, "L": 34, "M": 34, "N": 34, "O": 16, "P": 48, "Q": 48,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30

    # Summary sheet
    ws2 = wb.create_sheet("Summary")
    ws2.append(["Metric", "Value", "Definition / Note"])
    _style_header(ws2, fill_hex="1F5F53")
    s = data["summary"]
    sc = s.get("study_counts", {})
    rc = s.get("record_counts", {})
    summary_rows = [
        ("Institution (FA)", ORG_NAME_FA, "Attribution"),
        ("Institution (EN)", ORG_NAME_EN, "Attribution"),
        ("Generated at (UTC)", data.get("generated_at", ""), "Snapshot timestamp"),
        ("Input DOI records", rc.get("total", s["total_articles"]), "One row per unique valid DOI after exact-duplicate cleanup"),
        ("Unique studies", sc.get("total", s["unique_studies_count"]), "After merging 4 preprint/published duplicate pairs"),
        ("Full text retrieved — records", rc.get("fulltext", s["fulltext_count"]), "Records with is_fulltext = TRUE"),
        ("Full text retrieved — unique studies", sc.get("fulltext", ""), "Unique studies with is_fulltext = TRUE"),
        ("Records without retrieved full text", len(rows), "is_fulltext = FALSE (ABSTRACT_ONLY + METADATA_ONLY)"),
        ("— ABSTRACT_ONLY", rc.get("abstract_only", s["abstract_only_count"]), "Verified abstract stored, full text not retrieved"),
        ("— METADATA_ONLY", rc.get("metadata_only", s.get("metadata_only_count", "")), "Neither full text nor abstract retrieved"),
        ("Duplicate preprints among missing", sum(1 for a in data["articles"] if not a["is_fulltext"] and a.get("is_duplicate_study")), "All 4 duplicate preprints have full text, so 0 appear here"),
        ("Definition", "Full text not retrieved by the automated pipeline", "This is NOT a claim that no full text exists elsewhere. Many records are open access but returned HTTP 403 or publisher challenge pages."),
    ]
    for row in summary_rows:
        ws2.append(list(row))
    ws2.column_dimensions["A"].width = 46
    ws2.column_dimensions["B"].width = 52
    ws2.column_dimensions["C"].width = 78
    for r in ws2.iter_rows(min_row=2):
        r[1].alignment = Alignment(wrap_text=True, vertical="top")
        r[2].alignment = Alignment(wrap_text=True, vertical="top")
    ws2.freeze_panes = "A2"

    # Optional dated external-check snapshot (round 3, 2026-12-22).
    status_path = ANALYSIS_DIR / "retrieval_round3_status.json"
    if status_path.exists():
        status = json.loads(status_path.read_text(encoding="utf-8"))
        ws3 = wb.create_sheet("External Check 2026-12-22")
        ws3.append([
            "Article ID", "DOI", "OA Status", "OA Route", "PMCID",
            "PMC Release Date", "Result (2026-12-22)", "Next Step",
        ])
        _style_header(ws3, fill_hex="1F5F53")
        for rec in status.get("records", {}).values():
            ws3.append([
                rec.get("article_id", ""),
                rec.get("doi", ""),
                rec.get("oa_status", ""),
                rec.get("route", ""),
                rec.get("pmcid", ""),
                rec.get("pmc_release", ""),
                rec.get("round3_result", ""),
                rec.get("next_step", ""),
            ])
        for col, width in {
            "A": 11, "B": 34, "C": 10, "D": 24, "E": 14,
            "F": 16, "G": 76, "H": 56,
        }.items():
            ws3.column_dimensions[col].width = width
        for r in ws3.iter_rows(min_row=2):
            r[1].number_format = "@"
            for cell in (r[6], r[7]):
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws3.freeze_panes = "A2"
        ws3.auto_filter.ref = ws3.dimensions
        ws3.row_dimensions[1].height = 30

    wb.save(out_path)
    return len(rows)


def export_policy_excel(data: dict[str, Any], out_path: Path) -> None:
    wb = openpyxl.Workbook()
    s = data["summary"]

    # Sheet 1: Elderly KPI Scorecard (MAIN sheet for policymakers!)
    ws0 = wb.active
    ws0.title = "Elderly KPI Scorecard"
    ws0.append([
        "KPI Category", "Geriatric / Epidemiologic KPI", "Evidence Tier",
        "Dedicated Studies (Unique)", "Total Mentions (Unique)", "Full-Text (n)",
        "Abstract-Only (n)", "Citations", "Median Sample (n)",
        "Screening Tools Detected", "Headline Local Prevalence", "Top Effect Size (CI)",
        "Policy Action Recommendation", "Dedicated Article IDs", "Top Reference Citation",
    ])
    _style_header(ws0, fill_hex="B84A32")
    for k in data["kpi_scorecard"]:
        prev_txt = f"{k['headline_prevalence']['value_text']} ({k['headline_prevalence']['article_id']})" if k.get("headline_prevalence") else "No local % extracted"
        eff = k["top_effect_sizes"][0] if k["top_effect_sizes"] else None
        eff_txt = f"{eff['metric_type']}={eff['value']}" + (f" (95% CI {eff['ci_95']})" if eff["ci_95"] else "") + f" [{eff['article_id']}]" if eff else "—"
        ws0.append([
            k["category"], k["label"], k["evidence_tier"],
            k["unique_studies_dedicated"], k["unique_studies_any"], k["fulltext_count"],
            k["abstract_only_count"], k["total_citations"], k["median_sample_size"],
            ", ".join(k["screening_tools_found"]), prev_txt, eff_txt,
            k["policy_focus"], ", ".join(k["dedicated_article_ids"]),
            eff["apa_citation"] if eff else (k["headline_prevalence"]["apa_citation"] if k.get("headline_prevalence") else ""),
        ])
    ws0.freeze_panes = "C2"
    ws0.auto_filter.ref = ws0.dimensions
    _auto_fit(ws0, 58)

    # Sheet 2: Prevalence Benchmarks
    ws_p = wb.create_sheet("Prevalence Benchmarks")
    ws_p.append(["Indicator", "KPI Pillar", "Prevalence (%)", "Article ID", "DOI", "Year", "Evidence Level", "Verbatim Evidence Quote", "APA Citation"])
    _style_header(ws_p, fill_hex="246B5E")
    for b in data["prevalence_benchmarks"]:
        ws_p.append([b["label"], b["kpi_id"], b["value_pct"], b["article_id"], b["doi"], b["year"], b["source_level"], b["evidence_quote"], b["apa_citation"]])
    ws_p.freeze_panes = "A2"
    ws_p.auto_filter.ref = ws_p.dimensions
    _auto_fit(ws_p, 65)

    # Sheet 3: Forest Plot Effect Sizes (OR/aOR/HR/RR with 95% CI)
    ws_f = wb.create_sheet("Forest Plot Effect Sizes")
    ws_f.append(["Finding ID", "Article ID", "KPI Pillar", "Metric", "Estimate", "95% CI Low", "95% CI High", "p-value", "Origin", "Evidence Level", "Evidence excerpt", "APA Citation"])
    _style_header(ws_f, fill_hex="244B6E")
    for f in data["forest_plot_data"]:
        ws_f.append([f["finding_id"], f["article_id"], f["domain"], f["metric_type"], f["numeric_value"], f["ci_low"], f["ci_high"], f["p_value"], f["origin"], f["source_level"], f["evidence_quote"], f["apa_citation"]])
    ws_f.freeze_panes = "D2"
    ws_f.auto_filter.ref = ws_f.dimensions
    _auto_fit(ws_f, 65)

    # Sheet 4: Executive Summary
    ws1 = wb.create_sheet("Executive Summary")
    ws1.append(["Indicator", "Value", "Notes"])
    _style_header(ws1)
    rows = [
        ("Corpus Label", data["corpus_label"], "Auto-detected aging cohort label"),
        ("Institution", f"{ORG_NAME_FA} — {ORG_NAME_EN}", "Prepared by"),
        ("Unique Valid DOI Records", s["record_counts"]["total"], "Deduplicated across input Excel rows"),
        ("Unique Non-Duplicate Studies", s["study_counts"]["total"], f"{s['preprint_dup_count']} duplicate preprint pair(s) merged"),
        ("Full-Text Extracted — Unique Studies", f"{s['study_counts']['fulltext']}/{s['study_counts']['total']} ({s['study_fulltext_pct']}%)", "Primary study-level denominator"),
        ("Full-Text Extracted — DOI Records", f"{s['record_counts']['fulltext']}/{s['record_counts']['total']} ({s['fulltext_pct']}%)", "Record-level view includes 4 duplicate preprints"),
        ("Abstract-Only — Unique Studies", f"{s['study_counts']['abstract_only']}/{s['study_counts']['total']} ({s['study_abstract_only_pct']}%)", "Verified abstract preserved; full text not retrieved"),
        ("Metadata-Only — Unique Studies", f"{s['study_counts']['metadata_only']}/{s['study_counts']['total']} ({s['study_metadata_only_pct']}%)", "Neither abstract nor full text retrieved"),
        ("Open Access — Unique Studies", f"{s['study_oa_count']}/{s['study_counts']['total']} ({s['study_oa_pct']}%)", f"Record level: {s['oa_count']}/{s['total_articles']} ({s['oa_pct']}%)"),
        ("PubMed Indexed — Unique Studies", f"{s['study_pmid_count']}/{s['study_counts']['total']} ({s['study_pmid_pct']}%)", f"Record level: {s['pmid_count']}/{s['total_articles']} ({s['pmid_pct']}%)"),
        ("PMC Indexed — Unique Studies", f"{s['study_pmcid_count']}/{s['study_counts']['total']} ({s['study_pmcid_pct']}%)", f"Record level: {s['pmcid_count']}/{s['total_articles']} ({s['pmcid_pct']}%)"),
        ("Total Citations", s["total_citations"], f"Across {s['study_counts']['total']} unique studies | Median {s['median_citations']} | Max {s['max_citations']}"),
        ("Retained findings", s["finding_counts"]["unique_study_findings"], f"{s['finding_counts']['local_cohort']} local cohort + {s['finding_counts']['literature_context']} literature context; {s['finding_counts']['duplicate_preprint_findings']} duplicate-record findings excluded"),
        ("Forest-Plot Ready Effect Sizes (with 95% CI)", len(data["forest_plot_data"]), "OR, aOR, HR, RR with numeric CI bounds"),
        ("Policy Takeaways Extracted", s["total_policy_takeaways"], "Verbatim author conclusions & recommendations"),
        ("Evidence Gaps Flagged", len(s["evidence_gap_kpis"]), ", ".join(s["evidence_gap_kpis"])),
        ("Publication Span", s["year_span"], ""),
        ("Invalid Excel DOI Rows Flagged", s["invalid_doi_rows"], "See Data Quality & Issues sheet"),
    ]
    for r in rows:
        ws1.append(list(r))
    ws1.freeze_panes = "A2"
    _auto_fit(ws1, 65)

    for label in ("reviewed", "corrected", "unchanged", "excluded"):
        ws1.append(["Source review — " + label, s["finding_counts"][label], "See finding_review.csv"])
    # Sheet 5: All Quantitative Findings
    ws3 = wb.create_sheet("All Quantitative Findings")
    ws3.append(["Finding ID", "Article ID", "DOI", "Year", "KPI Pillar", "Metric Type", "Value", "95% CI", "p-value", "Origin", "Section", "Evidence Level", "Duplicate Study?", "Evidence excerpt", "Citation", "Source review"])
    _style_header(ws3, fill_hex="8B3A3A")
    for f in data["quantitative_findings"]:
        ws3.append([
            f["finding_id"], f["article_id"], f["doi"], f["year"], f["domain"],
            f["metric_type"], f["value"], f["ci_95"], f["p_value"], f["origin"],
            f["section"], f["source_level"], "Yes" if f["is_duplicate_study"] else "No",
            f["evidence_quote"], f["apa_citation"], f["review_note"],
        ])
    ws3.freeze_panes = "D2"
    ws3.auto_filter.ref = ws3.dimensions
    _auto_fit(ws3, 62)

    # Sheet 6: Policy Takeaways
    ws4 = wb.create_sheet("Policy Takeaways")
    ws4.append(["Takeaway ID", "Article ID", "DOI", "Year", "KPI Pillar", "Section", "Evidence Level", "Policy Signals", "Verbatim Statement", "APA Citation"])
    _style_header(ws4, fill_hex="5E4366")
    for t in data["policy_takeaways"]:
        ws4.append([t["takeaway_id"], t["article_id"], t["doi"], t["year"], t["domain"], t["section"], t["source_level"], ", ".join(t["signals"]), t["statement"], t["apa_citation"]])
    ws4.freeze_panes = "D2"
    ws4.auto_filter.ref = ws4.dimensions
    _auto_fit(ws4, 65)

    # Sheet 7: Articles Master
    ws5 = wb.create_sheet("Articles Master")
    ws5.append(["Article ID", "DOI", "Title", "First Author", "Year", "Journal", "Study Design", "Primary KPI", "Duplicate Study?", "Sample Size (n)", "Age Group", "OA Status", "Extraction Status", "Words", "Citations", "Screening Tools", "PMID", "PMCID", "DOI URL", "APA Citation"])
    _style_header(ws5, fill_hex="1B2836")
    for a in data["articles"]:
        ws5.append([
            a["article_id"], a["doi"], a["title"], a["first_author"], a["year"], a["journal"],
            a["study_design"], a["primary_domain_label"], a["duplicate_of"] or "No",
            a["sample_size"], a["age_group"], a["oa_status"], a["extraction_status"],
            a["word_count"], a["cited_by_count"], ", ".join(a["screening_tools"]),
            a["pmid"], a["pmcid"], a["doi_url"], a["apa_citation"],
        ])
    ws5.freeze_panes = "C2"
    ws5.auto_filter.ref = ws5.dimensions
    _auto_fit(ws5, 55)

    # Sheet 8: Data Quality & Preprint Duplicates
    ws7 = wb.create_sheet("Data Quality & Issues")
    ws7.append(["Issue Type", "Value / DOI", "Location / Link", "Details"])
    _style_header(ws7, fill_hex="7A5C3A")
    for d in data["duplicates"]:
        ws7.append(["Exact Duplicate DOI", d["doi"], d["duplicate_at"], f"First seen at {d['first_seen']}"])
    for pd in data["preprint_duplicates"]:
        ws7.append(["Duplicate Study / Preprint Pair", pd["duplicate_article_id"], f"Matches {pd['primary_article_id']}", pd["title"]])
    for inv in data["invalid_rows"]:
        ws7.append(["Invalid DOI", inv["raw_value"], f"{inv['source_file']}:{inv['sheet']}:R{inv['row']}C{inv['column']}", inv["reason"]])
    ws7.freeze_panes = "A2"
    _auto_fit(ws7, 65)

    # Sheet 9: Missing Full Text (same rows as the standalone workbook)
    ws_m = wb.create_sheet("Missing Full Text")
    ws_m.append([
        "#", "Article ID", "Name (Article Title)", "DOI", "DOI Link", "Year", "Journal",
        "First Author", "Access Status", "Access Status (FA)", "PubMed", "PMC", "OpenAlex",
        "Europe PMC", "Record Type", "Last Attempt Summary", "Suggested Next Step",
    ])
    _style_header(ws_m, fill_hex="1B3A3A")
    for row in _missing_fulltext_rows(data):
        ws_m.append(row)
    ws_m.freeze_panes = "D2"
    ws_m.auto_filter.ref = ws_m.dimensions
    _auto_fit(ws_m, 48)

    wb.save(out_path)


def export_policy_markdown(data: dict[str, Any], out_path: Path) -> None:
    s = data["summary"]
    sc = s["study_counts"]
    rc = s["record_counts"]
    fc = s["finding_counts"]
    lines = [
        f"# {data['corpus_label']} — Elderly Epidemiologic KPI Policy Brief",
        "",
        f"**{ORG_NAME_FA}** · {ORG_NAME_EN}",
        "",
        f"*Generated: {data['generated_at'][:10]} | DOI records: **{rc['total']}** | Unique studies: **{sc['total']}** "
        f"(after merging {s['preprint_dup_count']} duplicate preprint pairs) | Full text: **{sc['fulltext']}/{sc['total']} unique studies "
        f"({s['study_fulltext_pct']}%)** — record level {rc['fulltext']}/{rc['total']} ({s['fulltext_pct']}%) | "
        f"Quantitative findings: **{fc['unique_study_findings']}** from unique studies "
        f"({fc['local_cohort']} local cohort + {fc['literature_context']} literature context; "
        f"{fc['duplicate_preprint_findings']} findings from duplicate records excluded)*",
        "",
        f"**Source review:** {fc['reviewed']} candidates, {fc['corrected']} corrected, {fc['unchanged']} retained as extracted, {fc['excluded']} withheld. See [decision log](finding_review.csv).",
        "",
        "> **Population rule:** study-level figures use the 64 unique studies. Record-level figures use all 68 DOI records. "
        "The two denominators are shown explicitly and are not interchangeable.",
        "",
        "## 1. Elderly KPI Scorecard (For Policymakers)",
        "",
        "| KPI Pillar | Evidence Tier (heuristic) | Dedicated Studies | Any Mention | Full-Text / Dedicated | Citations | Headline Local Prevalence | Screening Tools |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |",
    ]
    for k in data["kpi_scorecard"]:
        hp = f"{k['headline_prevalence']['value_text']} ({k['headline_prevalence']['article_id']})" if k.get("headline_prevalence") else "—"
        tools = ", ".join(k["screening_tools_found"][:4]) or "—"
        lines.append(
            f"| **{k['label']}** | {k['evidence_tier']} | {k['unique_studies_dedicated']} | {k['unique_studies_any']} | "
            f"{k['fulltext_count']} / {k['unique_studies_dedicated']} | {k['total_citations']} | {hp} | {tools} |"
        )

    lines += [
        "",
        "*Evidence tier is an evidence-coverage heuristic based on dedicated-study count and full-text availability — not GRADE or a formal quality assessment.*",
        "",
        "## 2. Flagged Evidence Gaps",
        "",
    ]
    for k in data["kpi_scorecard"]:
        if k["evidence_tier"] in {"Evidence Gap", "Limited"}:
            lines.append(f"- **{k['label']}** (`{k['evidence_tier']}`, {k['unique_studies_dedicated']} dedicated study/studies): {k['policy_focus']}")

    lines += ["", "## 3. Headline Local-Cohort Prevalence Benchmarks", ""]
    for b in data["prevalence_benchmarks"]:
        lines.append(f"- **{b['label']}**: **{b['value_text']}** — *[{b['article_id']}|{b['source_level']}]* \"{b['evidence_quote'][:220]}\"")

    lines += [
        "",
        "## 4. Access & Extraction Reconciliation",
        "",
        "| Status | DOI records (N=68) | Unique studies (N=64) |",
        "| :--- | ---: | ---: |",
        f"| Full text (PDF or XML) | {rc['fulltext']} ({s['fulltext_pct']}%) | {sc['fulltext']} ({s['study_fulltext_pct']}%) |",
        f"| Abstract only | {rc['abstract_only']} ({s['abstract_only_pct']}%) | {sc['abstract_only']} ({s['study_abstract_only_pct']}%) |",
        f"| Metadata only | {rc['metadata_only']} ({s['metadata_only_pct']}%) | {sc['metadata_only']} ({s['study_metadata_only_pct']}%) |",
        "",
        f"- Open access: {rc['oa']}/{rc['total']} records ({s['oa_pct']}%) · {sc['oa']}/{sc['total']} unique studies ({s['study_oa_pct']}%).",
        f"- PubMed: {rc['pmid']}/{rc['total']} records · {sc['pmid']}/{sc['total']} unique studies.",
        f"- PMC: {rc['pmc']}/{rc['total']} records · {sc['pmc']}/{sc['total']} unique studies.",
        f"- Extracted words: {rc['words_extracted']:,} across all records · {sc['words_extracted']:,} across unique studies.",
        f"- Missing-fulltext workbook: `articles_without_fulltext.xlsx` — {rc['total'] - rc['fulltext']} records (ABSTRACT_ONLY + METADATA_ONLY).",
        "",
        "## 5. Evidence Gaps & Caveats",
        "",
        "- Evidence tiers, KPI 'dedicated' labels (title regex match) and 'any mention' labels are automated screening aids; they are not clinical judgments.",
        "- Headline prevalence values are single-study, local estimates for the stated sample or subgroup. No estimates are pooled. Check the quoted sentence and outcome definition before comparing.",
        "- Recommendations in the dashboard are editorial policy interpretation. Their `burden_pct` values come from local prevalence benchmarks; `null` means no local estimate exists.",
        "- 'Full text not retrieved' is not a claim that an article is unavailable elsewhere; the automated pipeline may have been blocked (HTTP 403 / challenge page).",
        "",
        f"**Institution:** {ORG_NAME_FA} — {ORG_NAME_EN}",
        "",
    ]

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_step3() -> dict[str, Any]:
    ensure_directories()
    meta_path = METADATA_DIR / "articles_metadata.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Missing Step 1 output: {meta_path}")
    with meta_path.open("r", encoding="utf-8") as fh:
        meta_payload = json.load(fh)

    articles = meta_payload["articles"]
    duplicates = meta_payload.get("duplicates") or []
    invalid_rows = meta_payload.get("invalid_rows") or []

    # First pass: load extractions and detect exact/near-duplicate studies (e.g., preprint + published article)
    ext_by_id: dict[str, dict[str, Any]] = {}
    title_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for art in articles:
        ext_path = TEXT_DIR / f"{art['safe_id']}.json"
        if ext_path.exists():
            with ext_path.open("r", encoding="utf-8") as fh:
                ext_by_id[art["article_id"]] = json.load(fh)
        else:
            ext_by_id[art["article_id"]] = {"is_fulltext": False, "extraction_status": "NOT_EXTRACTED", "word_count": 0, "sections": {}, "sections_found": [], "source_used": "", "source_url": ""}
        nt = norm_title(art.get("title") or "")
        if len(nt) >= 25:
            title_groups[nt].append(art)

    duplicate_of_map: dict[str, str] = {}
    preprint_duplicates: list[dict[str, str]] = []
    for nt, grp in title_groups.items():
        if len(grp) <= 1:
            continue
        # Prefer non-preprint, then full-text, then highest citations
        grp_sorted = sorted(
            grp,
            key=lambda a: (
                0 if a["doi"].startswith("10.21203/rs.") else 1,
                1 if ext_by_id[a["article_id"]].get("is_fulltext") else 0,
                int(a.get("cited_by_count") or 0),
            ),
            reverse=True,
        )
        primary = grp_sorted[0]
        for dup in grp_sorted[1:]:
            duplicate_of_map[dup["article_id"]] = primary["article_id"]
            preprint_duplicates.append(
                {
                    "duplicate_article_id": dup["article_id"],
                    "primary_article_id": primary["article_id"],
                    "duplicate_doi": dup["doi"],
                    "primary_doi": primary["doi"],
                    "title": dup.get("title") or "",
                }
            )

    enriched_articles: list[dict[str, Any]] = []
    all_quant: list[dict[str, Any]] = []
    all_takeaways: list[dict[str, Any]] = []

    for art in articles:
        ext = ext_by_id[art["article_id"]]
        sections = ext.get("sections") or {}
        is_dup_study = art["article_id"] in duplicate_of_map
        dup_of = duplicate_of_map.get(art["article_id"], "")

        body_for_kpi = " ".join(
            filter(None, [art.get("abstract") or "", (sections.get("introduction") or "")[:3000], (sections.get("methods") or "")[:3000], (sections.get("results") or "")[:4000], (sections.get("conclusion") or "")[:2000]])
        )
        kpis, dedicated_ids = classify_kpis(art.get("title") or "", body_for_kpi)
        if not kpis:
            kpis = [{"id": "general_aging", "label": "General Aging & Population Health", "short": "General Aging", "color": "#5C6F7E", "category": "General", "dedicated": False, "score": 1}]
        primary_kpi = kpis[0]

        design = classify_study_design(art.get("title") or "", art.get("abstract") or "", art.get("publication_types") or [], art.get("doi") or "")
        sample_n, sample_quote = extract_sample_size(art.get("title") or "", art.get("abstract") or "", sections.get("methods") or "", sections.get("results") or "")
        doi_key = art["doi"].lower()
        if doi_key in REVIEWED_SAMPLES:
            sample_n, sample_quote = None, ""
            reviewed = REVIEWED_SAMPLES[doi_key]
            if reviewed:
                total, anchor = reviewed
                for section, source in (("Abstract", art.get("abstract")), ("Results", sections.get("results"))):
                    match = next((s for s in split_sentences(source or "") if anchor in s), None)
                    if match:
                        sample_n, sample_quote = total, f"[{section}] {match}"
                        break
        tools = detect_tools_in_text(f"{art.get('title') or ''} {art.get('abstract') or ''} {(sections.get('methods') or '')[:4000]}")

        age_match = AGE_PATTERN.search(f"{art.get('title') or ''} {art.get('abstract') or ''}")
        age_group = f"≥{age_match.group(1)} yrs" if age_match else ""
        fu_match = FOLLOWUP_PATTERN.search(f"{art.get('abstract') or ''} {(sections.get('methods') or '')[:3000]}")
        followup = f"{fu_match.group(1)} {fu_match.group(2)}s" if fu_match else ""

        q_findings = extract_quantitative_findings(art, ext, primary_kpi["id"], primary_kpi["label"], is_dup_study)
        takeaways = [] if is_dup_study else extract_policy_takeaways(art, ext, primary_kpi["id"], primary_kpi["label"])

        reconcile_reference(art)
        for item in q_findings + takeaways:
            item.update(apa_citation=art["apa_citation"], year=art["year"])
            if "journal" in item:
                item["journal"] = art["journal"]
        all_quant.extend(q_findings)
        all_takeaways.extend(takeaways)

        enriched_articles.append(
            {
                "article_id": art["article_id"],
                "doi": art["doi"],
                "doi_url": art["doi_url"],
                "title": art.get("title") or "(No title retrieved)",
                "cached_preprint": art.get("cached_preprint"),
                "first_author": art.get("first_author") or "",
                "authors": art.get("authors") or [],
                "year": art.get("year"),
                "journal": art.get("journal") or "Unknown Journal",
                "publisher": art.get("publisher") or "",
                "type": art.get("type") or "",
                "study_design": design,
                "is_oa": bool(art.get("is_oa")),
                "oa_status": art.get("oa_status") or "unknown",
                "license": art.get("license") or "",
                "cited_by_count": int(art.get("cited_by_count") or 0),
                "fwci": art.get("fwci"),
                "pmid": art.get("pmid") or "",
                "pmcid": art.get("pmcid") or "",
                "openalex_id": art.get("openalex_id") or "",
                "pubmed_url": art.get("pubmed_url") or "",
                "pmc_url": art.get("pmc_url") or "",
                "openalex_url": art.get("openalex_url") or "",
                "europepmc_url": art.get("europepmc_url") or "",
                "sources_found": art.get("sources_found") or [],
                "has_abstract": bool(art.get("abstract")),
                "abstract": art.get("abstract") or "",
                "tldr": art.get("tldr") or "",
                "extraction_status": ext.get("extraction_status") or "NOT_EXTRACTED",
                "is_fulltext": bool(ext.get("is_fulltext")),
                "source_used": ext.get("source_used") or "",
                "word_count": int(ext.get("word_count") or 0),
                "page_count": ext.get("page_count"),
                "tables_count": int(ext.get("tables_count") or 0),
                "sections_found": ext.get("sections_found") or [],
                "binary_file": ext.get("binary_file") or "",
                "is_duplicate_study": is_dup_study,
                "duplicate_of": dup_of,
                "kpis": kpis,
                "dedicated_kpi_ids": dedicated_ids,
                "domains": kpis[:4],  # compat alias
                "primary_domain_id": primary_kpi["id"],
                "primary_domain_label": primary_kpi["label"],
                "primary_domain_color": primary_kpi["color"],
                "sample_size": sample_n,
                "sample_size_quote": sample_quote,
                "age_group": age_group,
                "followup": followup,
                "screening_tools": tools,
                "mesh_terms": art.get("mesh_terms") or [],
                "keywords": art.get("keywords") or [],
                "quant_findings_count": len(q_findings),
                "takeaways_count": len(takeaways),
                "apa_citation": art.get("apa_citation") or "",
                "source_locations": art.get("source_locations") or [],
            }
        )

    for idx, f in enumerate(all_quant, start=1):
        f["finding_id"] = f"F-{idx:04d}"
    for idx, t in enumerate(all_takeaways, start=1):
        t["takeaway_id"] = f"P-{idx:03d}"

    def _median(nums: list[int | float]) -> float | int | None:
        if not nums:
            return None
        s_nums = sorted(nums)
        m = len(s_nums) // 2
        return s_nums[m] if len(s_nums) % 2 == 1 else round((s_nums[m - 1] + s_nums[m]) / 2, 1)

    unique_articles = [a for a in enriched_articles if not a["is_duplicate_study"]]
    raw_count = len(all_quant)
    duplicate_quant_count = sum(1 for f in all_quant if f["is_duplicate_study"])
    all_quant, review = review_findings(all_quant, enriched_articles)
    prevalence_benchmarks = build_curated_prevalence_benchmarks(all_quant, enriched_articles)

    # Forest-plot ready effect sizes (unique, local-cohort, numeric OR/aOR/HR/RR with valid 95% CI bounds)
    forest_plot_data = []
    for f in all_quant:
        if (
            not f["is_duplicate_study"]
            and f["origin"] == "LOCAL_COHORT"
            and f["metric_type"] in {"Adjusted OR (aOR)", "Odds Ratio (OR)", "Hazard Ratio (HR/aHR)", "Risk/Rate Ratio (RR/PR)"}
            and f["numeric_value"] is not None
            and f["ci_low"] is not None
            and f["ci_high"] is not None
            and 0.05 <= f["ci_low"] <= f["numeric_value"] <= f["ci_high"] <= 25.0
            and f["ci_high"] - f["ci_low"] <= 18.0
        ):
            forest_plot_data.append(f)
    # Sort by full-text first, adjusted/HR first, then strength of association
    forest_plot_data.sort(
        key=lambda x: (
            1 if x["source_level"] == "FULL_TEXT" else 0,
            1 if ("aOR" in x["metric_type"] or "HR" in x["metric_type"]) else 0,
            abs(x["numeric_value"] - 1.0),
        ),
        reverse=True,
    )

    # Build Elderly KPI Scorecard (all 14 pillars, including Evidence Gaps!)
    kpi_scorecard = []
    for kdef in ELDERLY_KPIS:
        kid = kdef["id"]
        ded_arts = [a for a in unique_articles if kid in a["dedicated_kpi_ids"]]
        any_arts = [a for a in unique_articles if any(x["id"] == kid for x in a["kpis"])]
        ft_cnt = sum(a["is_fulltext"] for a in ded_arts) if ded_arts else sum(a["is_fulltext"] for a in any_arts)
        abs_cnt = sum(a["extraction_status"] == "ABSTRACT_ONLY" for a in ded_arts) if ded_arts else sum(a["extraction_status"] == "ABSTRACT_ONLY" for a in any_arts)
        n_ded = len(ded_arts)
        has_long = any("Longitudinal" in a["study_design"] or "Review" in a["study_design"] for a in ded_arts)

        if n_ded == 0:
            tier = "Evidence Gap"
        elif n_ded >= 6 and ft_cnt >= 3:
            tier = "Strong"
        elif n_ded >= 4 or (n_ded >= 2 and has_long and ft_cnt >= 1):
            tier = "Moderate"
        elif n_ded >= 2:
            tier = "Emerging"
        else:
            tier = "Limited"

        # Headline local prevalence matching this KPI
        kpi_prevs = [b for b in prevalence_benchmarks if b["kpi_id"] == kid]
        headline_prev = kpi_prevs[0] if kpi_prevs else None

        # Top effect sizes matching this KPI (from unique local cohort studies)
        ded_id_set = {a["article_id"] for a in ded_arts}
        any_id_set = {a["article_id"] for a in any_arts}
        k_effects = [
            f for f in forest_plot_data
            if (f["kpi_id"] == kid) or (f["article_id"] in ded_id_set)
        ][:5]
        # Fall back to any matching local finding (even without CI) if no forest-plot CI found
        if not k_effects:
            k_effects = [
                f for f in all_quant
                if not f["is_duplicate_study"] and f["origin"] == "LOCAL_COHORT" and (f["kpi_id"] == kid or f["article_id"] in ded_id_set) and f["metric_type"] != "General % Finding"
            ][:3]

        # Sample sizes from dedicated studies (fallback to all matched)
        src_for_n = ded_arts if ded_arts else any_arts
        samples = [a["sample_size"] for a in src_for_n if a["sample_size"]]
        tools_found = sorted({t for a in src_for_n for t in a["screening_tools"] if t in kdef["screening_tools"]})
        takeaways_k = [t for t in all_takeaways if t["kpi_id"] == kid or t["article_id"] in ded_id_set]
        takeaways_k.sort(key=lambda t: (1 if t["source_level"] == "FULL_TEXT" else 0, t["signal_score"]), reverse=True)

        kpi_scorecard.append(
            {
                "id": kid,
                "label": kdef["label"],
                "short": kdef["short"],
                "category": kdef["category"],
                "color": kdef["color"],
                "evidence_tier": tier,
                "unique_studies_dedicated": n_ded,
                "unique_studies_any": len(any_arts),
                "fulltext_count": ft_cnt,
                "abstract_only_count": abs_cnt,
                "total_citations": sum(a["cited_by_count"] for a in ded_arts),
                "median_sample_size": _median(samples),
                "max_sample_size": max(samples) if samples else None,
                "has_longitudinal_or_review": has_long,
                "screening_tools_found": tools_found,
                "policy_focus": kdef["policy_focus"],
                "headline_prevalence": headline_prev,
                "top_effect_sizes": k_effects,
                "sample_takeaway": takeaways_k[0]["statement"] if takeaways_k else "",
                "sample_takeaway_article_id": takeaways_k[0]["article_id"] if takeaways_k else "",
                "dedicated_article_ids": [a["article_id"] for a in ded_arts],
                "all_article_ids": [a["article_id"] for a in any_arts],
            }
        )

    # Year / Journal / Design / Extraction / OA / Database coverage / Metric stats
    def _group_stats(items, key_fn, label_key):
        buckets = defaultdict(list)
        for a in items:
            buckets[key_fn(a)].append(a)
        return buckets

    by_year = defaultdict(list)
    for a in unique_articles:
        if isinstance(a["year"], int):
            by_year[a["year"]].append(a)
    year_stats = [
        {"year": y, "count": len(lst), "fulltext_count": sum(a["is_fulltext"] for a in lst), "oa_count": sum(a["is_oa"] for a in lst), "citations": sum(a["cited_by_count"] for a in lst), "article_ids": [a["article_id"] for a in lst]}
        for y, lst in sorted(by_year.items())
    ]

    by_journal = _group_stats(unique_articles, lambda a: a["journal"] or "Unknown Journal", "journal")
    journal_stats = [
        {"journal": j, "count": len(lst), "fulltext_count": sum(a["is_fulltext"] for a in lst), "citations": sum(a["cited_by_count"] for a in lst), "article_ids": [a["article_id"] for a in lst]}
        for j, lst in sorted(by_journal.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    ]

    by_design = _group_stats(unique_articles, lambda a: a["study_design"], "design")
    design_stats = [
        {"design": d, "count": len(lst), "fulltext_count": sum(a["is_fulltext"] for a in lst), "citations": sum(a["cited_by_count"] for a in lst), "article_ids": [a["article_id"] for a in lst]}
        for d, lst in sorted(by_design.items(), key=lambda kv: -len(kv[1]))
    ]

    by_ext = _group_stats(enriched_articles, lambda a: a["extraction_status"], "status")
    extraction_stats = [{"status": st, "count": len(lst), "article_ids": [a["article_id"] for a in lst]} for st, lst in sorted(by_ext.items(), key=lambda kv: -len(kv[1]))]

    by_oa = _group_stats(unique_articles, lambda a: a["oa_status"], "status")
    oa_stats = [{"status": st, "count": len(lst), "article_ids": [a["article_id"] for a in lst]} for st, lst in sorted(by_oa.items(), key=lambda kv: -len(kv[1]))]

    db_coverage = []
    for db in ("OpenAlex", "PubMed", "EuropePMC", "Crossref", "Unpaywall", "SemanticScholar"):
        matched_ids = [a["article_id"] for a in enriched_articles if db in a["sources_found"]]
        db_coverage.append({"database": db, "count": len(matched_ids), "article_ids": matched_ids})

    by_metric: dict[str, list[str]] = defaultdict(list)
    for f in all_quant:
        if not f["is_duplicate_study"]:
            by_metric[f["metric_type"]].append(f["article_id"])
    metric_stats = [
        {"metric_type": m, "findings_count": len(ids), "article_count": len(set(ids)), "article_ids": sorted(set(ids))}
        for m, ids in sorted(by_metric.items(), key=lambda kv: -len(kv[1]))
    ]

    # Screening tools prevalence across corpus
    tool_map: dict[str, list[str]] = defaultdict(list)
    for a in unique_articles:
        for t in a["screening_tools"]:
            tool_map[t].append(a["article_id"])
    screening_tools_stats = [
        {"tool": t, "count": len(set(ids)), "article_ids": sorted(set(ids))}
        for t, ids in sorted(tool_map.items(), key=lambda kv: -len(set(kv[1])))
    ][:18]

    # Summary KPIs — explicit populations so record-level and study-level
    # denominators can never be mixed silently by a consumer.
    total = len(enriched_articles) or 1
    ft_arts = [a for a in enriched_articles if a["is_fulltext"]]
    abs_only_arts = [a for a in enriched_articles if a["extraction_status"] == "ABSTRACT_ONLY"]
    meta_only_arts = [a for a in enriched_articles if a["extraction_status"] == "METADATA_ONLY"]
    oa_arts = [a for a in enriched_articles if a["is_oa"]]
    pmid_arts = [a for a in enriched_articles if a["pmid"]]
    pmcid_arts = [a for a in enriched_articles if a["pmcid"]]
    cits = [a["cited_by_count"] for a in unique_articles]
    years = [a["year"] for a in unique_articles if isinstance(a["year"], int)]
    samples_all = [a["sample_size"] for a in unique_articles if a["sample_size"] and a["sample_size"] <= 20000]
    gap_kpis = [k["short"] for k in kpi_scorecard if k["evidence_tier"] == "Evidence Gap"]
    local_quant_count = sum(1 for f in all_quant if not f["is_duplicate_study"] and f["origin"] == "LOCAL_COHORT")
    context_quant_count = sum(1 for f in all_quant if not f["is_duplicate_study"] and f["origin"] == "LITERATURE_CONTEXT")
    unique_quant_count = len(all_quant)

    def _counts_for(arts: list[dict[str, Any]]) -> dict[str, int]:
        return {
            "total": len(arts),
            "fulltext": sum(1 for a in arts if a["is_fulltext"]),
            "abstract_only": sum(1 for a in arts if a["extraction_status"] == "ABSTRACT_ONLY"),
            "metadata_only": sum(1 for a in arts if a["extraction_status"] == "METADATA_ONLY"),
            "oa": sum(1 for a in arts if a["is_oa"]),
            "pmid": sum(1 for a in arts if a["pmid"]),
            "pmc": sum(1 for a in arts if a["pmcid"]),
            "words_extracted": sum(int(a["word_count"] or 0) for a in arts),
        }

    record_counts = _counts_for(enriched_articles)
    study_counts = _counts_for(unique_articles)
    study_counts["citations"] = sum(cits)
    study_counts["policy_takeaways"] = len(all_takeaways)
    study_counts["quant_articles"] = len({f["article_id"] for f in all_quant if not f["is_duplicate_study"]})
    finding_counts = {
        "all_record_findings": raw_count,
        "reviewed": sum(review.values()),
        "excluded": review["exclude"],
        "corrected": review["correct"],
        "unchanged": review["keep"],
        "abstract_evidence": sum(f["source_level"] == "ABSTRACT" for f in all_quant),
        "fulltext_evidence": sum(f["source_level"] == "FULL_TEXT" for f in all_quant),
        "duplicate_preprint_findings": duplicate_quant_count,
        "unique_study_findings": unique_quant_count,
        "local_cohort": local_quant_count,
        "literature_context": context_quant_count,
    }

    unique_ft = [a for a in unique_articles if a["is_fulltext"]]
    unique_abs = [a for a in unique_articles if a["extraction_status"] == "ABSTRACT_ONLY"]
    unique_meta = [a for a in unique_articles if a["extraction_status"] == "METADATA_ONLY"]
    unique_oa = [a for a in unique_articles if a["is_oa"]]
    unique_pmid = [a for a in unique_articles if a["pmid"]]
    unique_pmcid = [a for a in unique_articles if a["pmcid"]]
    unique_cited = [a["article_id"] for a in sorted(unique_articles, key=lambda x: -x["cited_by_count"]) if a["cited_by_count"] > 0]

    summary = {
        "total_articles": len(enriched_articles),
        "unique_studies_count": len(unique_articles),
        "preprint_dup_count": len(preprint_duplicates),
        "duplicate_doi_rows": len(duplicates),
        "invalid_doi_rows": len(invalid_rows),
        # Legacy keys: fulltext/abstract/OA/PMID/PMC/word counts below use all
        # 68 DOI records. Prefer record_counts / study_counts for new consumers.
        "fulltext_count": len(ft_arts),
        "fulltext_pct": round(len(ft_arts) * 100.0 / total, 1),
        "abstract_only_count": len(abs_only_arts),
        "abstract_only_pct": round(len(abs_only_arts) * 100.0 / total, 1),
        "oa_count": len(oa_arts),
        "oa_pct": round(len(oa_arts) * 100.0 / total, 1),
        "pmid_count": len(pmid_arts),
        "pmid_pct": round(len(pmid_arts) * 100.0 / total, 1),
        "pmcid_count": len(pmcid_arts),
        "pmcid_pct": round(len(pmcid_arts) * 100.0 / total, 1),
        "total_citations": sum(cits),
        "median_citations": _median(cits) or 0,
        "max_citations": max(cits) if cits else 0,
        "median_cohort_n": _median(samples_all) or 0,
        "max_cohort_n": max((a["sample_size"] for a in unique_articles if a["sample_size"]), default=0),
        "total_words_extracted": sum(a["word_count"] for a in enriched_articles),
        "total_quant_findings": len(all_quant),
        "local_quant_findings": local_quant_count,
        "forest_plot_count": len(forest_plot_data),
        "total_policy_takeaways": len(all_takeaways),
        "evidence_gap_kpis": gap_kpis,
        "year_span": f"{min(years)}–{max(years)}" if years else "N/A",
        "all_article_ids": [a["article_id"] for a in enriched_articles],
        "unique_article_ids": [a["article_id"] for a in unique_articles],
        # Legacy ID lists are record-level (68 DOI records).
        "fulltext_article_ids": [a["article_id"] for a in ft_arts],
        "abstract_only_article_ids": [a["article_id"] for a in abs_only_arts],
        "oa_article_ids": [a["article_id"] for a in oa_arts],
        "pmid_article_ids": [a["article_id"] for a in pmid_arts],
        "pmcid_article_ids": [a["article_id"] for a in pmcid_arts],
        "cited_article_ids": unique_cited,
        "quant_article_ids": sorted({f["article_id"] for f in all_quant if not f["is_duplicate_study"]}),
        "forest_article_ids": sorted({f["article_id"] for f in forest_plot_data}),
        "takeaway_article_ids": sorted({t["article_id"] for t in all_takeaways}),
        # Explicit, dashboard-facing contract (schema_version 2.0).
        "record_counts": record_counts,
        "study_counts": study_counts,
        "finding_counts": finding_counts,
        "cached_preprint_ids": [a["article_id"] for a in unique_articles if a["cached_preprint"]],
        "metadata_only_count": record_counts["metadata_only"],
        "metadata_only_pct": round(record_counts["metadata_only"] * 100.0 / total, 1),
        "nonfulltext_count": record_counts["total"] - record_counts["fulltext"],
        "nonfulltext_pct": round((record_counts["total"] - record_counts["fulltext"]) * 100.0 / total, 1),
        "study_fulltext_count": study_counts["fulltext"],
        "study_fulltext_pct": round(study_counts["fulltext"] * 100.0 / max(study_counts["total"], 1), 1),
        "study_abstract_only_count": study_counts["abstract_only"],
        "study_abstract_only_pct": round(study_counts["abstract_only"] * 100.0 / max(study_counts["total"], 1), 1),
        "study_metadata_only_count": study_counts["metadata_only"],
        "study_metadata_only_pct": round(study_counts["metadata_only"] * 100.0 / max(study_counts["total"], 1), 1),
        "study_oa_count": study_counts["oa"],
        "study_oa_pct": round(study_counts["oa"] * 100.0 / max(study_counts["total"], 1), 1),
        "study_pmid_count": study_counts["pmid"],
        "study_pmid_pct": round(study_counts["pmid"] * 100.0 / max(study_counts["total"], 1), 1),
        "study_pmcid_count": study_counts["pmc"],
        "study_pmcid_pct": round(study_counts["pmc"] * 100.0 / max(study_counts["total"], 1), 1),
        "unique_words_extracted": study_counts["words_extracted"],
        "study_article_ids": {
            "fulltext": [a["article_id"] for a in unique_ft],
            "abstract_only": [a["article_id"] for a in unique_abs],
            "metadata_only": [a["article_id"] for a in unique_meta],
            "oa": [a["article_id"] for a in unique_oa],
            "pmid": [a["article_id"] for a in unique_pmid],
            "pmc": [a["article_id"] for a in unique_pmcid],
            "cited": unique_cited,
        },
    }

    # Study-level extraction status and database coverage (N=64 unique studies).
    by_ext_study: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in unique_articles:
        by_ext_study[a["extraction_status"]].append(a)
    study_extraction_stats = [
        {"status": st, "count": len(lst), "article_ids": [a["article_id"] for a in lst]}
        for st, lst in sorted(by_ext_study.items(), key=lambda kv: -len(kv[1]))
    ]
    study_db_coverage = []
    for db in ("OpenAlex", "PubMed", "EuropePMC", "Crossref", "Unpaywall", "SemanticScholar"):
        matched_ids = [a["article_id"] for a in unique_articles if db in a["sources_found"]]
        study_db_coverage.append({"database": db, "count": len(matched_ids), "article_ids": matched_ids})

    network = build_topic_network(enriched_articles, kpi_scorecard)
    corpus_label = detect_corpus_label(enriched_articles)

    definitions = {
        "schema_version": "2.0",
        "institution": {"fa": ORG_NAME_FA, "en": ORG_NAME_EN},
        "populations": {
            "doi_records": "One unique valid DOI record from the input workbook after exact-duplicate cleanup (N=68).",
            "unique_studies": "DOI records after merging preprint/published duplicate title groups (N=64). This is the default analytical population for study-level charts.",
            "duplicate_preprint_records": "DOI records merged into another record because the normalized title matches (N=4).",
        },
        "access_status": {
            "FULLTEXT_PDF": "Verified PDF full text extracted (is_fulltext=true).",
            "FULLTEXT_XML": "Verified JATS XML full text extracted (is_fulltext=true).",
            "ABSTRACT_ONLY": "Verified abstract preserved; full text was not retrieved by the automated pipeline.",
            "METADATA_ONLY": "Neither full text nor abstract retrieved; bibliographic metadata only.",
            "note": "FULLTEXT means the pipeline retrieved and validated the full text; it does not imply the article is not available elsewhere.",
        },
        "kpi_metrics": {
            "unique_studies_dedicated": "Unique non-duplicate studies whose TITLE matches at least one KPI title pattern.",
            "unique_studies_any": "Unique non-duplicate studies whose title OR body matches KPI patterns (overlapping; a study can map to several KPIs).",
            "fulltext_count": "Dedicated studies with is_fulltext=true (falls back to any matched studies only when dedicated=0).",
            "total_citations": "Sum of OpenAlex cited_by_count over dedicated studies at snapshot time.",
            "median_sample_size": "Median extracted sample size among dedicated studies (falls back to any matched).",
            "benchmark_counts": "When present, numerator and denominator refer to participants meeting the stated definition and the analysed sample. ART-014 Table 1 confirms both screening counts.",
            "headline_prevalence": "Single local study estimate for the named sample or subgroup. No pooling across studies.",
        },
        "evidence_tier": {
            "type": "Evidence-coverage heuristic — NOT GRADE and not a formal risk-of-bias or certainty-of-evidence assessment.",
            "rules_in_order": [
                "Evidence Gap: 0 dedicated studies",
                "Strong: >=6 dedicated studies AND >=3 with full text",
                "Moderate: >=4 dedicated studies OR (>=2 dedicated AND has longitudinal/review design AND >=1 full text)",
                "Emerging: >=2 dedicated studies",
                "Limited: otherwise (1 dedicated study)",
            ],
        },
        "cached_preprint_ids": "Study records with preprint full text in the local cache. A published version may also have been consulted in the finding review.",
        "quantitative_findings": {
            "all_record_findings": "All extracted findings including records later merged as duplicate preprints.",
            "duplicate_preprint_findings": "Findings belonging to duplicate preprint records; excluded from the evidence table and forest plot.",
            "reviewed": "All nonduplicate candidates examined individually. Corrected and unchanged rows are retained. Source-level labels reflect material checked. Exclusions remain in finding_review.csv.",
            "unique_study_findings": "Retained findings from unique studies; the dashboard evidence table and metric chart use this population.",
            "local_cohort": "Findings about the study's own cohort/sample.",
            "literature_context": "Findings quoting external literature; shown separately and not treated as local burden.",
        },
        "recommendations": "Priority phases, action wording and target groups are editorial policy interpretation, not measured effects. burden_pct values are taken from local prevalence benchmarks; null means no local prevalence estimate is available. Subjective evidence scores were removed in schema 2.0.",
        "retrieval_round3": "Dated external retrieval check (2026-12-22) of records without retrieved full text. Routes: pmc_green_embargo (confirmed PMC release date), publisher_oa_blocked (OA/free-to-read per Unpaywall/OpenAlex but HTTP 403 in this environment), closed_no_oa (no open-access location found). This is a search-status snapshot, not an evidence tier or quality score.",
    }

    data = {
        "schema_version": "2.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "corpus_label": corpus_label,
        "definitions": definitions,
        "summary": summary,
        "kpi_scorecard": kpi_scorecard,
        "domain_stats": [
            {
                "id": k["id"],
                "label": k["label"],
                "color": k["color"],
                "article_count": k["unique_studies_dedicated"],
                "fulltext_count": k["fulltext_count"],
                "total_citations": k["total_citations"],
                "quant_findings_count": len(k["top_effect_sizes"]),
                "median_sample_size": k["median_sample_size"],
                "article_ids": k["dedicated_article_ids"],
                "dois": [],
                "sample_takeaway": k["sample_takeaway"],
                "sample_takeaway_article_id": k["sample_takeaway_article_id"],
            }
            for k in kpi_scorecard
        ],
        "prevalence_benchmarks": prevalence_benchmarks,
        "forest_plot_data": forest_plot_data,
        "screening_tools_stats": screening_tools_stats,
        "year_stats": year_stats,
        "journal_stats": journal_stats,
        "design_stats": design_stats,
        "extraction_stats": extraction_stats,
        "study_extraction_stats": study_extraction_stats,
        "oa_stats": oa_stats,
        "db_coverage": db_coverage,
        "study_db_coverage": study_db_coverage,
        "metric_stats": metric_stats,
        "network": network,
        "quantitative_findings": all_quant,
        "policy_takeaways": all_takeaways,
        "articles": enriched_articles,
        "duplicates": duplicates,
        "preprint_duplicates": preprint_duplicates,
        "invalid_rows": invalid_rows,
    }

    round3_path = ANALYSIS_DIR / "retrieval_round3_status.json"
    if round3_path.exists():
        data["retrieval_round3"] = json.loads(round3_path.read_text(encoding="utf-8"))

    json_path = ANALYSIS_DIR / "policy_brief_data.json"
    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    excel_path = ANALYSIS_DIR / "policy_brief_materials.xlsx"
    export_policy_excel(data, excel_path)

    missing_path = ANALYSIS_DIR / "articles_without_fulltext.xlsx"
    missing_n = export_missing_fulltext_excel(data, missing_path)

    md_path = ANALYSIS_DIR / "policy_brief_summary.md"
    export_policy_markdown(data, md_path)

    print(
        f"[Step 3] Done! UniqueStudies={len(unique_articles)} (preprint/dup pairs={len(preprint_duplicates)}) | "
        f"KPIs={len(kpi_scorecard)} (Gaps={len(gap_kpis)}) | "
        f"PrevalenceBenchmarks={len(prevalence_benchmarks)} | ForestPlotPoints={len(forest_plot_data)} | "
        f"QuantFindings={len(all_quant)} (Local={local_quant_count}, unique={unique_quant_count}) | "
        f"MissingFullText={missing_n}"
    )
    print(f"[Step 3] Saved: {excel_path}, {missing_path}, {json_path}, {md_path}")
    return data


if __name__ == "__main__":
    run_step3()
