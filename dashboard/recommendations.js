/* Structured Bilingual Priority Recommendations & Persian Framing (Grounded 100% in BLAS Corpus) */
window.POLICY_RECOMMENDATIONS = [
  {
    code: "01",
    id: "rec_cognition",
    color: "#244B6E",
    phase: 1,
    priority: "immediate",
    type_fa: "غربالگری زودهنگام",
    type_en: "Early Screening",
    kpi_id: "cognition_dementia",
    burden_pct: 64.2,
    stat_val_fa: "۵۸٫۳٪ – ۶۴٫۲٪",
    stat_val_en: "58.3% – 64.2%",
    stat_lbl_fa: "اختلال شناختی (MMSE / 6-CIT)",
    stat_lbl_en: "Cognitive impairment",
    title_fa: "راه‌اندازی غربالگری شناختی ساده و متناسب با سطح سواد",
    title_en: "Deploy Literacy-Adapted Early Cognitive Screening",
    rec_fa:
      "با توجه به بی‌سوادی ۴۴٫۹۶٪ سالمندان و شیوع بالای اختلال شناختی، آزمون‌های بومی‌سازی‌شده و سریع شناختی (6-CIT / MMSE تعدیل‌شده بر اساس سواد) باید در ویزیت سالانه سالمندان در مراکز جامع سلامت ادغام شود تا افت شناختی خفیف (MCI) پیش از پیشرفت به دمانس شناسایی گردد.",
    rec_en:
      "Given 44.96% illiteracy and high positive-screen rates (58.3% MMSE; 64.2% 6-CIT), integrate literacy-adjusted brief cognitive screening into annual primary elder-care visits to detect mild neurocognitive disorder (MNCD) early and target modifiable pain, metabolic, and dietary risks.",
    target_fa: "تمامی سالمندان ۶۰+ (اولویت: کم‌سواد و روستایی)",
    target_en: "All adults 60+ (priority: low-literacy & rural)",
    owner_fa: "وزارت بهداشت · معاونت بهداشتی دانشگاه‌ها",
    owner_en: "MoHME · Primary Health Care Network",
    tool: "6-CIT / MMSE (literacy-adjusted)",
    impact_fa: "تشخیص زودهنگام MNCD و کاهش بار دمانس",
    impact_en: "Earlier MNCD detection & delayed progression",
    article_ids: ["ART-014", "ART-013", "ART-038", "ART-048", "ART-062"],
  },
  {
    code: "02",
    id: "rec_tetanus",
    color: "#557A46",
    phase: 1,
    priority: "immediate",
    type_fa: "پیشگیری و واکسیناسیون",
    type_en: "Prevention & Vaccines",
    kpi_id: "immunization_polypharmacy",
    burden_pct: 71.0,
    stat_val_fa: "۷۱٪",
    stat_val_en: "71%",
    stat_lbl_fa: "فقدان ایمنی در برابر کزاز",
    stat_lbl_en: "Lack tetanus immunity",
    title_fa: "اجرای فوری برنامه یادآور واکسن کزاز و پایش هپاتیت B",
    title_en: "Launch Adult Tetanus Booster Catch-Up & Hepatitis B Surveillance",
    rec_fa:
      "۷۱٪ سالمندان بررسی‌شده ایمنی محافظ در برابر کزاز نداشتند. ضروری است واکسیناسیون یادآور رایگان کزاز/دیفتری بزرگسالان (Td) به‌همراه پایش هدفمند هپاتیت B در بسته خدمات مراقبت ادغام‌یافته سالمندان در شبکه بهداشت فعال شود.",
    rec_en:
      "71% of surveyed older adults lacked protective tetanus immunity. Activate free adult Td booster catch-up campaigns alongside targeted hepatitis B monitoring within routine geriatric primary-care visits.",
    target_fa: "سالمندان ۶۰+ بدون سابقه یادآور ۱۰ سال اخیر",
    target_en: "Adults 60+ without a booster in the past 10 years",
    owner_fa: "مرکز مدیریت بیماری‌های واگیر · شبکه بهداشت",
    owner_en: "CDC Iran · Community Health Centers",
    tool: "Td Booster + Anti-HBs Screening",
    impact_fa: "پیشگیری فوری از مرگ‌ومیر قابل پیشگیری عفونی",
    impact_en: "Rapid closure of preventable infectious risk",
    article_ids: ["ART-063", "ART-024"],
  },
  {
    code: "03",
    id: "rec_sarcopenia",
    color: "#B84A32",
    phase: 1,
    priority: "immediate",
    type_fa: "غربالگری + تغذیه",
    type_en: "Screening + Nutrition",
    kpi_id: "sarcopenia_muscle",
    burden_pct: 31.02,
    stat_val_fa: "۳۱٫۰٪ احتمالی",
    stat_val_en: "31.0% probable",
    stat_lbl_fa: "۱۰٫۱٪ قطعی · aOR سوءتغذیه = ۲٫۰۵",
    stat_lbl_en: "10.1% confirmed · aOR=2.05",
    title_fa: "بسته ملی غربالگری سارکوپنی، تغذیه پروتئینی و تمرین مقاومتی",
    title_en: "Institute Routine Sarcopenia Screening, Protein Support & Resistance Exercise",
    rec_fa:
      "از هر ۳ سالمند، ۱ نفر سارکوپنی احتمالی و ۱ از ۱۰ نفر سارکوپنی قطعی دارد و سوءتغذیه شانس ابتلا را ۲٫۰۵ برابر می‌کند. سنجش ساده قدرت پنجه دست و سرعت راه رفتن (EWGSOP2)، حمایت از مصرف غلات کامل و پروتئین باکیفیت و کاهش غذاهای فوق‌فرآوری‌شده همراه با کلاس‌های تمرین مقاومتی توصیه می‌شود.",
    rec_en:
      "One in three older adults has probable sarcopenia (10.11% confirmed), and malnutrition doubles odds (aOR = 2.05, 95% CI 1.33–3.15). Embed low-cost handgrip and gait-speed checks (EWGSOP2) linked to whole-grain/protein nutrition counseling, UPF reduction, and community resistance training.",
    target_fa: "سالمندان کم‌وزن، دارای درد مزمن یا کم‌تحرک",
    target_en: "Older adults with low weight, chronic pain, or inactivity",
    owner_fa: "اداره سلامت سالمندان · دفاتر تغذیه",
    owner_en: "Geriatric Health Office · Nutrition Units",
    tool: "Handgrip + Gait Speed (EWGSOP2)",
    impact_fa: "کاهش سقوط، وابستگی عملکردی و بستری",
    impact_en: "Lower fall rates, disability & hospitalization",
    article_ids: ["ART-046", "ART-055", "ART-012", "ART-047", "ART-016", "ART-015"],
  },
  {
    code: "04",
    id: "rec_dep_malnut",
    color: "#5E4366",
    phase: 1,
    priority: "immediate",
    type_fa: "سلامت روان + تغذیه",
    type_en: "Mental + Nutrition",
    kpi_id: "depression_mental",
    burden_pct: 19.94,
    stat_val_fa: "۱۹٫۹٪ کل",
    stat_val_en: "19.9% overall",
    stat_lbl_fa: "۳۴٫۷٪ در سارکوپنی شدید · aOR = ۲٫۴۷",
    stat_lbl_en: "34.7% in severe sarcopenia",
    title_fa: "غربالگری هم‌زمان افسردگی (PHQ-9) و خطر سوءتغذیه (MNA)",
    title_en: "Bundle Depression (PHQ-9) and Malnutrition (MNA) Co-Screening",
    rec_fa:
      "سوءتغذیه شانس افسردگی را ۲٫۴۷ برابر می‌کند (aOR = ۲٫۴۷، CI: ۱٫۹۵–۳٫۱۴) و افسردگی در سارکوپنی شدید به ۳۴٫۷۲٪ می‌رسد. هر سالمند مراجعه‌کننده به کلینیک‌های تغذیه یا NCD باید هم‌زمان با PHQ-9 و MNA ارزیابی و به گروه‌های حمایتی اجتماعی ارجاع شود.",
    rec_en:
      "Malnourished older adults face 2.47× higher odds of depression (aOR = 2.47, 95% CI 1.95–3.14), and depression reaches 34.72% in severe sarcopenia. Pair PHQ-9 and MNA screening in every NCD/nutrition visit and connect positive cases to psychosocial & social-support hubs.",
    target_fa: "سالمندان در معرض سوءتغذیه، کم‌سواد و تنها",
    target_en: "Malnourished, low-literacy & socially isolated seniors",
    owner_fa: "واحدهای سلامت روان و تغذیه شبکه بهداشت",
    owner_en: "Mental Health & Nutrition Primary-Care Units",
    tool: "PHQ-9 + MNA-SF",
    impact_fa: "شکستن چرخه معیوب افسردگی–سوءتغذیه–ضعف",
    impact_en: "Breaks the depression–malnutrition–frailty cycle",
    article_ids: ["ART-005", "ART-066", "ART-041", "ART-035", "ART-052", "ART-023"],
  },
  {
    code: "05",
    id: "rec_ncd_oral",
    color: "#8C3B4A",
    phase: 2,
    priority: "high",
    type_fa: "مراقبت یکپارچه",
    type_en: "Integrated Care",
    kpi_id: "hypertension_cvd",
    burden_pct: 56.53,
    stat_val_fa: "۵۶٫۵٪ فشار · ۳۲٫۰٪ دیابت",
    stat_val_en: "56.5% HTN · 32.0% DM",
    stat_lbl_fa: "پریودنتیت در گروه بدون دیابت",
    stat_lbl_en: "Periodontitis in the subgroup without diabetes",
    title_fa: "ادغام کنترل فشار خون، دیابت و خدمات سلامت دهان سالمندان",
    title_en: "Integrate Hypertension, Diabetes & Subsidized Oral-Health Care",
    rec_fa:
      "بیش از نیمی از سالمندان فشار خون بالا، و حدود یک‌سوم دیابت داشتند. در زیرگروه بدون دیابت، شیوع پریودنتیت ۳۲٫۸۴٪ بود. کلینیک‌های دیابت و قلب باید معاینه دهان و یارانه پروتز دندانی را پوشش دهند و از شاخص‌های کم‌هزینه مانند WHtR و نسبت‌های لیپیدی برای غربالگری خطر قلبی‌متابولیک استفاده کنند.",
    rec_en:
      "Hypertension was reported in 56.53% (ART-011). In ART-026, 32.04% had diabetes. Periodontitis was reported in 32.84% of the subgroup without diabetes. Link subsidized geriatric dental/denture services directly to NCD clinics and leverage low-cost WHtR and lipid ratios for risk stratification.",
    target_fa: "سالمندان مبتلا به دیابت، چاقی شکمی و فشار خون",
    target_en: "Seniors with T2DM, abdominal obesity & hypertension",
    owner_fa: "دفتر بیماری‌های غیرواگیر و سلامت دهان · بیمه‌ها",
    owner_en: "NCD & Oral Health Offices · Insurance Funds",
    tool: "BP + HbA1c + WHtR + Oral Exam",
    impact_fa: "کاهش سکته، بهبود کنترل قند و کفایت تغذیه",
    impact_en: "Reduced CVD events & improved chewing/nutrition",
    article_ids: ["ART-011", "ART-026", "ART-025", "ART-032", "ART-039", "ART-019", "ART-009"],
  },
  {
    code: "06",
    id: "rec_frailty_falls",
    color: "#9E720A",
    phase: 2,
    priority: "high",
    type_fa: "فعالیت بدنی و پیشگیری",
    type_en: "Exercise & Fall Prevention",
    kpi_id: "frailty",
    burden_pct: 62.27,
    stat_val_fa: "۲۴٫۰٪ شاخص · ۶۲٫۳٪ چندبُعدی",
    stat_val_en: "24.0% FI · 62.3% multi-domain",
    stat_lbl_fa: "HR سقوط در CKD خفیف = ۲٫۲۲",
    stat_lbl_en: "Mild CKD falls HR=2.22",
    title_fa: "برنامه جامع پیشگیری از ضعف (Frailty) و سقوط در جامعه",
    title_en: "Scale Community Multi-Domain Frailty & Fall-Prevention Programs",
    rec_fa:
      "کم‌تحرکی قوی‌ترین عامل مرتبط با ضعف سالمندی و سقوط است و CKD خفیف نیز خطر سقوط را بالا می‌برد (HR خام = ۲٫۲۲). ایجاد پارک‌ها و باشگاه‌های دوستدار سالمند، ارزیابی خطر سقوط برای بیماران کلیوی/افسرده و آموزش ایمن‌سازی منزل پیشنهاد می‌شود.",
    rec_en:
      "Physical inactivity is the strongest correlate of frailty and falls, while mild CKD elevates crude fall hazard (HR = 2.22, 95% CI 1.38–3.58). Expand age-friendly community exercise programs, routine fall-risk triage for CKD/depressed seniors, and home-hazard modification kits.",
    target_fa: "سالمندان کم‌تحرک، دچار CKD یا سابقه سقوط",
    target_en: "Inactive seniors, CKD patients & prior fallers",
    owner_fa: "شهرداری‌ها · وزارت بهداشت · بهزیستی",
    owner_en: "Municipalities · MoHME · Welfare Org",
    tool: "Frailty Phenotype / FI + eGFR + Fall Screen",
    impact_fa: "پیشگیری از شکستگی، بستری و مرگ‌ومیر",
    impact_en: "Fewer falls, fractures & unplanned admissions",
    article_ids: ["ART-051", "ART-050", "ART-022", "ART-044", "ART-004", "ART-001", "ART-002"],
  },
  {
    code: "07",
    id: "rec_vitd_anemia",
    color: "#2E8B7A",
    phase: 2,
    priority: "high",
    type_fa: "مکمل‌یاری و ریزمغذی‌ها",
    type_en: "Micronutrient Policy",
    kpi_id: "vitamin_d_anemia",
    burden_pct: 30.28,
    stat_val_fa: "۳۰٫۳٪ ناکافی · ۱۶٫۸٪ کم‌خونی",
    stat_val_en: "30.3% insuff. · 16.8% anemia",
    stat_lbl_fa: "کمبود ویتامین D: ۸٫۴٪ تا ۲۵٫۷٪",
    stat_lbl_en: "Vit D deficiency: 8.4%–25.7%",
    title_fa: "پروتکل هدفمند ویتامین D و غربالگری سالانه کم‌خونی",
    title_en: "Target Vitamin D Supplementation & Annual Anemia Screening",
    rec_fa:
      "با توجه به شیوع بالای ناکافی بودن ویتامین D (۳۰٫۲۸٪) و کم‌خونی استانداردشده سنی (۱۶٫۷۸٪)، سنجش و مکمل‌یاری فصلی ویتامین D و آزمایش CBC سالانه باید به‌ویژه در سالمندان چاق، دیابتی، ضعیف و سنین ۸۰+ اجرا شود.",
    rec_en:
      "Given 30.28% vitamin D insufficiency (8.4%–25.7% deficiency across waves) and 16.78% age-standardized anemia, implement targeted seasonal vitamin D supplementation and annual CBC anemia screening for frail, obese, diabetic, and oldest-old adults.",
    target_fa: "سالمندان چاق، دیابتی، کم‌تحرک و ۸۰+",
    target_en: "Obese, diabetic, housebound & 80+ adults",
    owner_fa: "معاونت بهداشتی · دفتر بهبود تغذیه",
    owner_en: "Deputy of Health · Nutrition Office",
    tool: "25(OH)D + CBC / Hemoglobin",
    impact_fa: "تقویت عضله، استخوان و ایمنی و کاهش خستگی",
    impact_en: "Improved bone, muscle & metabolic resilience",
    article_ids: ["ART-003", "ART-065", "ART-054", "ART-028", "ART-056", "ART-057", "ART-067"],
  },
  {
    code: "08",
    id: "rec_osteoporosis_gap",
    color: "#7D5A50",
    phase: 3,
    priority: "gap",
    type_fa: "شکاف پژوهشی اولویت‌دار",
    type_en: "Research Priority Gap",
    kpi_id: "osteoporosis_bone",
    burden_pct: null,
    stat_val_fa: "۰ مطالعه",
    stat_val_en: "0 studies",
    stat_lbl_fa: "شکاف شواهد پوکی استخوان / DXA",
    stat_lbl_en: "Osteoporosis / BMD gap",
    title_fa: "تأمین بودجه فوری برای مطالعه کوهورت پوکی استخوان، DXA و شکستگی",
    title_en: "Commission Dedicated Osteoporosis, BMD (DXA) & Fracture Cohort Studies",
    rec_fa:
      "در میان ۶۴ مطالعه یکتای این مجموعه، هیچ مقاله اختصاصی درباره پوکی استخوان، سنجش تراکم استخوان (DXA) یا بروز شکستگی لگن وجود ندارد. پیشنهاد می‌شود در موج بعدی کوهورت، زیرمطالعه اختصاصی سلامت استخوان و ابزار FRAX تعریف شود.",
    rec_en:
      "Across 64 unique studies, zero dedicated papers examine osteoporosis, bone mineral density (DXA), or hip-fracture incidence. Prioritize funding an osteoporosis & FRAX risk module inside the next longitudinal cohort wave.",
    target_fa: "زنان یائسه و سالمندان با سابقه سقوط یا شکستگی",
    target_en: "Postmenopausal women & high-fall-risk elders",
    owner_fa: "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران",
    owner_en: "Elderly Health Research Center, Tehran University of Medical Sciences",
    tool: "DXA / BMD / FRAX",
    impact_fa: "پر کردن شکاف اصلی پیشگیری از شکستگی لگن",
    impact_en: "Closes core evidence gap in fracture prevention",
    article_ids: [],
  },
  {
    code: "09",
    id: "rec_polypharmacy_gap",
    color: "#3C4F65",
    phase: 3,
    priority: "gap",
    type_fa: "پژوهش + ایمنی دارو",
    type_en: "Research + Drug Safety",
    kpi_id: "immunization_polypharmacy",
    burden_pct: null,
    stat_val_fa: "۰ مطالعه اختصاصی",
    stat_val_en: "0 dedicated",
    stat_lbl_fa: "پایش چنددارویی و تجویز نامناسب",
    stat_lbl_en: "Polypharmacy & deprescribing",
    title_fa: "تعریف پژوهش اختصاصی چنددارویی (Polypharmacy) و بازنگری نسخ سالمندان",
    title_en: "Establish Polypharmacy Audits & Deprescribing Protocols (Beers/STOPP)",
    rec_fa:
      "با توجه به هم‌زمانی بالای فشار خون، دیابت و بیماری‌های مزمن (۱۷ مطالعه به چنددارویی اشاره داشته‌اند اما هیچ مطالعه اختصاصی وجود ندارد)، استقرار پایش سالانه داروها با معیارهای Beers/STOPP-START و پژوهش اختصاصی تداخلات دارویی ضروری است.",
    rec_en:
      "Despite high multimorbidity (17 texts mention polypharmacy, 0 dedicated studies), formal medication-safety evidence is lacking. Fund dedicated polypharmacy surveillance and annual deprescribing reviews using Beers / STOPP-START criteria.",
    target_fa: "سالمندان با مصرف هم‌زمان ≥۵ دارو",
    target_en: "Older adults taking ≥5 concurrent medications",
    owner_fa: "معاونت غذا و دارو · پزشکان خانواده",
    owner_en: "Food & Drug Org · Family Physicians",
    tool: "Beers Criteria / STOPP-START",
    impact_fa: "کاهش عوارض دارویی، گیجی و سقوط",
    impact_en: "Fewer adverse drug events, delirium & falls",
    article_ids: ["ART-051", "ART-022"],
  },
];

/* Concise Persian thematic translation generator for verbatim English author takeaways */
window.translateTakeawayFa = function (t) {
  const sigMap = {
    screening: "غربالگری زودهنگام",
    prevention: "پیشگیری",
    preventive: "اقدامات پیشگیرانه",
    intervention: "مداخله هدفمند",
    interventions: "مداخلات هدفمند",
    "public health": "سلامت عمومی",
    policy: "سیاست‌گذاری سلامت",
    policymaker: "تصمیم‌گیری سیاست‌گذاران",
    policymakers: "تصمیم‌گیری سیاست‌گذاران",
    program: "برنامه اجرایی",
    programs: "برنامه‌های اجرایی",
    strategy: "راهبرد",
    strategies: "راهبردها",
    "integrated care": "مراقبت یکپارچه",
    "early detection": "تشخیص زودهنگام",
    awareness: "افزایش آگاهی",
    campaign: "پویش سلامت",
    clinicians: "پزشکان و کادر درمان",
    "healthcare providers": "ارائه‌دهندگان مراقبت سلامت",
    recommend: "توصیه نویسندگان",
    recommended: "توصیه شده",
    recommends: "توصیه می‌کند",
    priority: "اولویت",
    burden: "کاهش بار بیماری",
  };
  const kpiShort = (window.DASHBOARD_I18N && window.DASHBOARD_I18N.kpi[t.kpi_id] && window.DASHBOARD_I18N.kpi[t.kpi_id].fa.short) || "سلامت سالمندان";
  const matchedSigs = Array.from(new Set((t.signals || []).map((s) => sigMap[s.toLowerCase()]).filter(Boolean))).slice(0, 3);
  const sigStr = matchedSigs.length ? matchedSigs.join("، ") : "اقدام سیاستی و بالینی";

  const st = (t.statement || "").toLowerCase();
  let coreAction = "بر تقویت مراقبت و پایش مبتنی بر شواهد تأکید دارد.";
  if (st.includes("physical activity") || st.includes("exercise")) coreAction = "بر ترویج فعالیت بدنی منظم و تمرینات تقویتی به‌عنوان راهکار کلیدی تأکید می‌کند.";
  else if (st.includes("diet") || st.includes("nutrition") || st.includes("malnutrit") || st.includes("protein") || st.includes("bread") || st.includes("egg") || st.includes("dairy") || st.includes("ultra-processed")) coreAction = "بر اصلاح الگوی تغذیه، بهبود دریافت پروتئین/غلات کامل و پیشگیری از سوءتغذیه تأکید می‌کند.";
  else if (st.includes("vitamin d")) coreAction = "بر سنجش، پیشگیری و جبران هدفمند کمبود ویتامین D در سالمندان تأکید می‌کند.";
  else if (st.includes("depress") || st.includes("loneliness") || st.includes("mental")) coreAction = "بر غربالگری و حمایت روانی-اجتماعی سالمندان در معرض خطر تأکید می‌کند.";
  else if (st.includes("cognit") || st.includes("dementia") || st.includes("mmse")) coreAction = "بر شناسایی زودهنگام اختلال شناختی و مدیریت عوامل خطر قابل اصلاح تأکید می‌کند.";
  else if (st.includes("sarcopen") || st.includes("handgrip") || st.includes("gait")) coreAction = "بر غربالگری عملکرد عضلانی و پیشگیری زودهنگام از سارکوپنی تأکید می‌کند.";
  else if (st.includes("frail")) coreAction = "بر شناسایی چندبُعدی و مداخله به‌موقع برای کاهش ضعف سالمندی تأکید می‌کند.";
  else if (st.includes("fall")) coreAction = "بر ارزیابی و پیشگیری هدفمند از حوادث سقوط در سالمندان تأکید می‌کند.";
  else if (st.includes("oral") || st.includes("dental") || st.includes("tooth") || st.includes("periodont")) coreAction = "بر گسترش مراقبت و دسترسی به خدمات سلامت دهان و دندان سالمندان تأکید می‌کند.";
  else if (st.includes("tetanus") || st.includes("hepatitis") || st.includes("vaccin") || st.includes("immun")) coreAction = "بر تقویت پوشش ایمن‌سازی و خدمات پیشگیرانه بیماری‌های عفونی تأکید می‌کند.";
  else if (st.includes("diabetes") || st.includes("hypertens") || st.includes("metabolic") || st.includes("lipid") || st.includes("statin")) coreAction = "بر کنترل بهینه عوامل خطر قلبی‌متابولیک و پایش منظم در مراقبت اولیه تأکید می‌کند.";
  else if (st.includes("sleep")) coreAction = "بر ارتقای بهداشت خواب و مدیریت اختلالات خواب سالمندان تأکید می‌کند.";
  else if (st.includes("pain")) coreAction = "بر ارزیابی و مدیریت مؤثر درد مزمن برای حفظ عملکرد سالمندان تأکید می‌کند.";
  else if (st.includes("anemia")) coreAction = "بر غربالگری و مداخله هدفمند برای کاهش بار کم‌خونی در سالمندان تأکید می‌کند.";

  return `جمع‌بندی فارسی [${kpiShort} · ${sigStr}]: این مطالعه ${coreAction}`;
};

/* Deterministic, number-preserving Persian evidence translator (zero hallucination!) */
window.translateEvidenceFa = function (quote, meta = {}) {
  const raw = String(quote || "").replace(/<[^>]+>/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim();
  if (!raw) return "";
  const low = raw.toLowerCase();
  const FA_D = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
  const toFa = (s) => String(s).replace(/[0-9]/g, (d) => FA_D[Number(d)]).replace(/\./g, "٫");

  const terms = [
    [/\bsevere sarcopenia\b/i, "سارکوپنی شدید"],
    [/\bprobable sarcopenia\b/i, "سارکوپنی احتمالی"],
    [/\bsarcopenic obesity\b/i, "چاقی سارکوپنیک"],
    [/\bsarcopeni[ac]\b/i, "سارکوپنی"],
    [/\bdynapeni[ac]\b/i, "دایناپنی (کاهش قدرت عضله)"],
    [/\bfrailty index\b/i, "شاخص ضعف (FI)"],
    [/\bfrailty phenotype\b/i, "فنوتیپ ضعف"],
    [/\bfrailt?y\b|\bfrail\b/i, "ضعف سالمندی"],
    [/\b(?:mncd|major neurocognitive)\b/i, "اختلال عصبی-شناختی شدید (دمانس)"],
    [/\b(?:mci|mild neurocognitive|mild cognitive impairment)\b/i, "اختلال شناختی خفیف (MCI)"],
    [/\bcognitive (?:impairment|decline|dysfunction|function)\b/i, "اختلال/عملکرد شناختی"],
    [/\bdementia\b/i, "دمانس"],
    [/\bdepress(?:ion|ive|ed)\b/i, "افسردگی"],
    [/\bloneliness\b/i, "تنهایی"],
    [/\bmalnutrit(?:ion|ed)\b|\bmalnourished\b/i, "سوءتغذیه"],
    [/\bat (?:high )?risk of malnutrition\b/i, "در معرض خطر سوءتغذیه"],
    [/\bultra-processed foods?\b|\bupf\b/i, "غذاهای فوق‌فرآوری‌شده"],
    [/\bwhole[- ]grain\b/i, "غلات کامل"],
    [/\bvitamin d deficiency\b|\bdeficient.*vitamin d\b/i, "کمبود ویتامین D"],
    [/\bvitamin d insufficiency\b|\bvitamin d insufficient\b/i, "ناکافی بودن ویتامین D"],
    [/\bvitamin d\b/i, "ویتامین D"],
    [/\banemi[ac]\b|\banaemi[ac]\b/i, "کم‌خونی"],
    [/\bhypertens(?:ion|ive)\b/i, "پرفشاری خون"],
    [/\bblood pressure\b/i, "فشار خون"],
    [/\bmetabolic syndrome\b|\bmets\b/i, "سندرم متابولیک"],
    [/\btype 2 diabetes\b|\bt2dm\b|\bdiabetes(?: mellitus)?\b|\bdm\b/i, "دیابت"],
    [/\bdyslipid(?:a)?emia\b|\bcholesterol\b|\bldl\b|\bhdl\b/i, "چربی خون/لیپید"],
    [/\babdominal obesity\b|\bwaist circumference\b/i, "چاقی شکمی"],
    [/\bobesity\b|\bobese\b/i, "چاقی"],
    [/\bbmi\b|\bbody mass index\b/i, "شاخص توده بدنی (BMI)"],
    [/\bperiodont(?:itis|al)\b/i, "بیماری لثه (پریودنتیت)"],
    [/\btooth loss\b|\bdental caries\b|\bedentul|\boral health\b/i, "سلامت دهان و دندان"],
    [/\bchronic kidney disease\b|\bmild ckd\b|\bckd\b|\bgfr\b/i, "بیماری مزمن کلیه (CKD)"],
    [/\bfall(?:s|ing|ers| risk)?\b/i, "سقوط"],
    [/\bhandgrip(?: strength)?\b|\bgrip strength\b/i, "قدرت پنجه دست"],
    [/\bgait speed\b/i, "سرعت راه رفتن"],
    [/\bphysical activity\b/i, "فعالیت بدنی"],
    [/\bsleep(?: quality| hygiene| duration)?\b/i, "خواب"],
    [/\bpain\b/i, "درد"],
    [/\btetanus\b/i, "کزاز"],
    [/\bhepatitis b\b/i, "هپاتیت B"],
    [/\bosteoporos|\bfracture\b/i, "پوکی استخوان/شکستگی"],
    [/\bpolypharmacy\b/i, "چنددارویی"],
    [/\billiterate\b|\bliteracy\b|\beducation\b/i, "سطح سواد/تحصیلات"],
    [/\bmortality\b/i, "مرگ‌ومیر"],
    [/\bdairy\b/i, "لبنیات"],
    [/\bprotein\b/i, "پروتئین"],
    [/\begg\b/i, "تخم‌مرغ"],
    [/\bbread\b/i, "نان"],
    [/\bstatin\b/i, "داروی استاتین"],
  ];

  const foundTopics = [];
  for (const [rx, label] of terms) {
    if (rx.test(raw) && !foundTopics.includes(label)) {
      foundTopics.push(label);
      if (foundTopics.length >= 4) break;
    }
  }
  const topicText = foundTopics.length ? foundTopics.join("، ") : "شاخص سلامت سالمندان";

  if (meta.isTitle) {
    return `موضوع مقاله: ${topicText}`;
  }

  // Extract statistical cue verbatim
  const parts = [];
  if (meta.metric_type && meta.value) {
    const mShort = String(meta.metric_type)
      .replace("Adjusted OR (aOR)", "نسبت شانس تعدیل‌شده (aOR)")
      .replace("Odds Ratio (OR)", "نسبت شانس (OR)")
      .replace("Hazard Ratio (HR/aHR)", "نسبت مخاطره (HR)")
      .replace("Risk/Rate Ratio (RR/PR)", "نسبت خطر (RR)")
      .replace("Prevalence / Rate (%)", "شیوع")
      .replace("General % Finding", "درصد گزارش‌شده")
      .replace("Correlation (r)", "همبستگی (r)")
      .replace("AUROC / AUC", "دقت تشخیصی (AUC)")
      .replace("Regression Beta (β)", "ضریب رگرسیون (β)");
    parts.push(`${mShort}: ${toFa(meta.value)}`);
  } else {
    const pctM = raw.match(/\b(\d{1,2}(?:\.\d{1,2})?)\s*%/);
    if (pctM) parts.push(`مقدار گزارش‌شده: ${toFa(pctM[1])}٪`);
  }
  if (meta.ci_95) parts.push(`CI 95%: ${toFa(meta.ci_95)}`);
  if (meta.p_value) parts.push(`${toFa(meta.p_value)}`);

  // Determine direction / phrasing accurately from sentence
  let interp = "در این یافته گزارش شده است";
  if (/\b(?:non-?significant|no significant|not significant|became weaker)\b/i.test(low)) {
    interp = "ارتباط معنادار آماری پس از تعدیل یا در مقایسه مشاهده نشد";
  } else if (meta.ci_low != null && meta.ci_low > 1.0) {
    interp = "با افزایش معنادار خطر/شانس پیامد همراه بوده است";
  } else if (meta.ci_high != null && meta.ci_high < 1.0) {
    interp = "با کاهش معنادار خطر/شانس (اثر محافظتی) همراه بوده است";
  } else if (/\b(?:higher odds|increased (?:odds|risk|hazard)|positive association|positively correlated|heightened risk|risk factor)\b/i.test(low)) {
    interp = "با افزایش خطر/شانس یا ارتباط مثبت همراه بوده است";
  } else if (/\b(?:lower odds|reduced (?:odds|risk)|inverse correlation|protective|negatively associated)\b/i.test(low)) {
    interp = "با کاهش خطر/شانس یا اثر محافظتی همراه بوده است";
  } else if (/\b(?:prevalence|diagnosed with|had |were |identified with|lacked immunity)\b/i.test(low)) {
    interp = "شیوع/فراوانی آن در سالمندان بررسی‌شده گزارش شده است";
  } else if (/\b(?:recommend|should|need for|essential|crucial|priority|important)\b/i.test(low)) {
    interp = "نویسندگان بر ضرورت توجه، غربالگری یا مداخله در این حوزه تأکید کرده‌اند";
  }

  const statSuffix = parts.length ? ` (${parts.join(" · ")})` : "";
  return `در ارتباط با «${topicText}»، ${interp}${statSuffix}.`;
};
