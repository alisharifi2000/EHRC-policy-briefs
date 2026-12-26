"""Build the two December 2026 Birjand decision briefs from the audited snapshot."""
import io
import json
import shutil
from pathlib import Path

from PIL import Image
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

root = Path(__file__).resolve().parents[2]
out = root / "dashboard/downloads"
data = json.loads((out / "policy_brief_data.json").read_text("utf8"))
articles = {a["article_id"]: a for a in data["articles"]}
bench = {b["id"]: b for b in data["prevalence_benchmarks"]}
counts = data["summary"]["study_counts"]
assert [len(articles), counts["total"], counts["fulltext"], counts["abstract_only"], counts["metadata_only"]] == [68,64,43,19,2]
assert sum(a["is_duplicate_study"] for a in articles.values()) == 4
for key,aid,n,total,precision,token in [
    ("cognitive_impairment_mmse","ART-014",789,1353,1,"789 (58.3%)"),
    ("cognitive_impairment_6cit","ART-014",869,1353,1,"869 (64.2%)"),
    ("t2dm_wave1","ART-011",366,1348,2,"366, 27.15%"),
    ("tetanus_nonimmune","ART-063",132,186,0,"132 (71%)")]:
    fid={"cognitive_impairment_mmse":"F-0077","cognitive_impairment_6cit":"F-0078","t2dm_wave1":"F-0037","tetanus_nonimmune":"F-0301"}[key]
    finding=next(row for row in data["quantitative_findings"] if row["finding_id"] == fid)
    assert finding["article_id"] == aid and finding["numeric_value"] == round(100*n/total,precision)
    a = articles[aid]
    text = (root/"extraction/data/fulltext/text"/(a["doi"].replace("/","_")+".txt")).read_text("utf8")
    assert a["is_fulltext"] and token in text and str(total) in text
    assert (bench[key]["numerator"],bench[key]["denominator"]) == (n,total)
    assert bench[key]["article_id"] == aid and bench[key]["value_pct"] == round(100*n/total,precision)

org = "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران"
eng = "Elderly Health Research Center, Tehran University of Medical Sciences"
navy,teal,ink = "102E50","006D70","203747"
site = "https://alisharifi2000.github.io/EHRC-policy-briefs/"

def tag(element, **attrs):
    e = OxmlElement("w:"+element)
    for k,v in attrs.items():
        e.set(qn("w:"+k),str(v))
    return e

def build(fa, ministry=False):
    def tr(en,ir):
        return ir if fa else en
    def num(s):
        return s.translate(str.maketrans("0123456789.%","۰۱۲۳۴۵۶۷۸۹٫٪")) if fa else s
    doc = Document()
    sec = doc.sections[0]
    sec.page_width,sec.page_height = Cm(21),Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(2)
    sec.top_margin,sec.bottom_margin=Cm(2.45),Cm(1.85)
    sec.header_distance,sec.footer_distance=Cm(.78),Cm(.9)
    doc.core_properties.author=tr(eng,org)
    doc.core_properties.title=tr("Healthy ageing in Birjand","سلامت سالمندان بیرجند")
    def para(s,level=0,*,p=None,ltr=False,size=None,color=None,new=False,url=None):
        if p is None:
            p=doc.add_paragraph(style="Heading 1" if level==1 else "Heading 2" if level==2 else "Normal")
        rtl=fa and not ltr
        if rtl:
            p._p.get_or_add_pPr().append(tag("bidi"))
        p.alignment=0
        f=p.paragraph_format
        f.space_before=Pt((6 if fa else 10) if level==2 else 0)
        f.space_after=Pt(6 if fa else 8)
        f.line_spacing=1.0 if rtl else 1.16
        if new: f.page_break_before=True
        r=p.add_run(s)
        font=("B Titr" if level else "B Nazanin") if rtl else ("Cambria" if level==1 else "Calibri")
        r.font.name=font
        r.bold=bool(level)
        size=size or ({0:14,1:23,2:16} if rtl else {0:12.5,1:24,2:16})[level]
        r.font.size=Pt(size)
        r.font.color.rgb=RGBColor.from_string(color or (teal if level==2 or url else navy if level else ink))
        pr=r._r.get_or_add_rPr()
        pr.rFonts.set(qn("w:cs"),font)
        pr.append(tag("szCs",val=int(size*2)))
        if rtl:
            pr.append(tag("rtl"))
            pr.append(tag("lang",bidi="fa-IR"))
            if level: pr.append(tag("bCs"))
        if url:
            link=tag("hyperlink")
            link.set(qn("r:id"),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
            r.underline=True
            link.append(r._r)
            p._p.append(link)
        return p
    def row(widths, colors, height=None):
        table = doc.add_table(rows=1, cols=len(widths))
        table.autofit = False
        table.table_direction = int(fa)
        table.alignment = 1
        line = table.rows[0]
        if height:
            line.height = Cm(height)
            line.height_rule = 2
        for col, cell, width, color in zip(table.columns, line.cells, widths, colors):
            col.width = cell.width = Cm(width)
            cell.vertical_alignment = 1
            cell._tc.get_or_add_tcPr().append(tag("shd", fill=color))
        return line.cells

    def bar(values, colors):
        # Word stores widths in twips. Each strip spans the entire study sample.
        cells = row([17*v/sum(values) for v in values], colors, .32)
        for cell in cells:
            cell.paragraphs[0].paragraph_format.line_spacing = Pt(1)
        gap = doc.add_paragraph()
        gap.paragraph_format.line_spacing = Pt(2)
        gap.paragraph_format.space_after = Pt(2)

    def label(cell, text, color=navy, size=None, bold=True, ltr=False):
        p = para(text, 2 if bold else 0, p=cell.paragraphs[0], color=color, size=size or (13 if fa else 11), ltr=ltr)
        p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(4)
        return p

    white, cream, mist, gold = "FFFFFF", "FFF6E6", "E8F4F2", "A95A1A"
    def edition(short, official):
        return official if ministry else short
    header = sec.header.paragraphs[0]
    header.add_run().add_picture(str(Path(__file__).with_name("kashi-print.png")), width=Cm(17))
    header.paragraph_format.space_after = Pt(0)
    para(tr(edition("BIRJAND    /    HEALTHY AGEING                                  POLICY BRIEF    /    DECEMBER 2026","MINISTRY OF HEALTH AND MEDICAL EDUCATION     /     REVIEW DRAFT     /     DECEMBER 2026"),
            edition("خلاصه سیاستی سلامت سالمندان بیرجند                                         دسامبر ۲۰۲۶","پیش‌نویس برای بررسی وزارت بهداشت، درمان و آموزش پزشکی                     دسامبر ۲۰۲۶")),
         p=sec.header.add_paragraph(), size=12 if fa else 10, color=teal)
    footer=para(tr(eng,org)+"       ",p=sec.footer.paragraphs[0],size=12 if fa else 10,color=navy)
    footer.alignment=1
    footer._p.append(tag("fldSimple",instr="PAGE"))

    lead, art = row([10,7],[white,white])
    label(lead, tr(edition("EXECUTIVE SUMMARY","POLICY BRIEF"),edition("خلاصه مدیریتی","خلاصه سیاستی")), gold)
    para(doc.core_properties.title,1,p=lead.add_paragraph(style="Heading 1"), size=22)
    if ministry:
        para(tr("Evidence from the Birjand Longitudinal Aging Study and related research to inform primary care planning in Iran",
                "تحلیل شواهد مطالعه طولی سالمندی بیرجند و پژوهش‌های مرتبط برای سیاست‌گذاری در حوزه مراقبت‌های اولیه سلامت سالمندان"),p=lead.add_paragraph(),color=teal)
    else:
        para(tr("We propose a pilot in Birjand clinics. At each routine visit, ask what matters to the older adult, agree on a next step and assign a team member to follow up.",
            "پیشنهاد می‌شود مراکز بهداشت بیرجند در ویزیت‌های معمول، ثبت پیگیری را به‌صورت آزمایشی آغاز کنند. اولویت سالمند را بپرسند، درباره گام بعدی با او توافق کنند و مسئول پیگیری را مشخص کنند."),p=lead.add_paragraph())
    buf=io.BytesIO()
    with Image.open(root/"dashboard/images/birjand-garden.webp") as image:
        image.convert("RGB").save(buf, "JPEG", quality=94, optimize=True)
    pic=art.paragraphs[0].add_run().add_picture(buf,width=Cm(6.6))
    pic._inline.docPr.set("descr",tr("AI illustration of two older adults sharing tea in a Persian garden.",
                                    "تصویرسازی با هوش مصنوعی از دو سالمند در حال نوشیدن چای در باغ ایرانی"))
    if ministry:
        para(tr("Introduction and purpose","مقدمه و هدف سند"),2)
        para(tr("This policy brief is intended for the Ministry of Health and Medical Education and managers of the Birjand district health network. It examines which needs of older adults merit attention in primary care and how the district could assess whether people receive the care recommended at their first visit.",
                "این سند سیاستی برای مدیران و برنامه‌ریزان وزارت بهداشت، درمان و آموزش پزشکی و مسئولان شبکه بهداشت و درمان شهرستان بیرجند تدوین شده است. این سند با تکیه بر پژوهش‌های محلی، نیازهای سلامت سالمندان و راه‌های تداوم مراقبت را از زمان شناسایی نیاز در مراجعه نخست تا دریافت خدمت و ثبت نتیجه بررسی می‌کند."))
        para(tr("The policy problem","بیان مسئله و اهمیت آن برای نظام سلامت"),2)
        para(tr("The Birjand studies examine chronic disease, physical function, cognition and social circumstances [11, 14, 22, 35]. An older adult may require support in several of these areas. A record of referral identifies a recommended service but does not establish whether the person received it. Assessing continuity of care therefore requires information on attendance, the outcome and barriers to access.",
                "پژوهش‌های بیرجند بیماری‌های مزمن، توانایی جسمی، وضعیت شناختی و شرایط اجتماعی سالمندان را بررسی کرده‌اند [۱۱، ۱۴، ۲۲، ۳۵]. یک سالمند ممکن است هم‌زمان در چند حوزه به مراقبت نیاز داشته باشد. ثبت ارجاع مشخص می‌کند چه خدمتی توصیه شده است، اما دریافت آن را تأیید نمی‌کند. برای ارزیابی تداوم مراقبت لازم است وضعیت مراجعه، نتیجه خدمت و موانع دسترسی نیز مشخص باشد."))
        para(tr("Population and scope of the evidence","جامعه مورد مطالعه و دامنه شواهد"),2)
        para(tr("The Birjand Longitudinal Aging Study recruited community residents aged 60 years and over in urban and rural areas of Birjand County [B]. This review covers 64 distinct reports across 14 domains [M]. Several analyses draw on the same participants. Each estimate applies to the sample, period and measurement method reported in the corresponding article. The results cannot establish national prevalence.",
                "مطالعه طولی سالمندی بیرجند با مشارکت افراد ۶۰ ساله و بالاتر ساکن مناطق شهری و روستایی شهرستان بیرجند آغاز شد [B]. در این سند، ۶۴ گزارش پژوهشی یکتا در ۱۴ حوزه بررسی شده است [M]. برخی مقالات داده‌های افراد مشترک را تحلیل کرده‌اند. هر برآورد باید با توجه به نمونه، زمان و روش سنجش همان مقاله تفسیر شود. تعمیم مستقیم این یافته‌ها به کل کشور موجه نیست."))
        para(tr("Application to the Ministry’s decision","کاربرد سند در تصمیم‌گیری وزارت بهداشت"),2)
        para(tr("The Ministry can use this analysis to decide whether to commission a district review of referral outcomes before allocating funds to a pilot. The review would establish how many referrals remain unresolved, why this occurs and whether existing staff and services can provide follow-up. The studies do not establish the effectiveness or cost of the proposed approach.",
                "این تحلیل مبنایی برای تصمیم‌گیری درباره امکان‌سنجی پیگیری ارجاع‌ها در بیرجند فراهم می‌کند. پیش از تخصیص اعتبار به اجرای آزمایشی، لازم است سهم ارجاع‌های فاقد نتیجه مشخص، علل آن و ظرفیت کارکنان و مراکز پذیرنده بررسی شود. اثربخشی و هزینه روش پیشنهادی از مطالعات موجود قابل تعیین نیست."))
        para(tr("The executive summary appears on page 2 and the linked table of contents on page 3.",
                "خلاصه مدیریتی در صفحه ۲ و فهرست مطالب با پیوند به فصل‌ها و منابع در صفحه ۳ آمده است."),size=13 if fa else 11,color=teal)
        summary=para(tr("Executive summary","خلاصه مدیریتی"),1,new=True)
        para(tr("Decision requested","تصمیم پیشنهادی"),2)
        para(tr("The proposed first step is a district audit of referrals and a cost estimate for follow-up during routine visits. For each referral, a designated team member would agree on a contact date with the older person and record whether care took place.",
                "پیشنهاد می‌شود وزارت بهداشت از شبکه بهداشت بیرجند بخواهد نمونه‌ای از ارجاع‌ها را بررسی و هزینه اجرای آزمایشی پیگیری در ویزیت‌های معمول را برآورد کند. در روش پیشنهادی، برای هر ارجاع یکی از اعضای تیم با سالمند درباره زمان تماس توافق می‌کند و نتیجه مراجعه را ثبت می‌کند."))
        para(tr("Implications of cognitive screening for referral planning [14]","تأثیر انتخاب ابزار غربالگری شناختی بر برنامه‌ریزی ارجاع [۱۴]"),2)
    else:
        para(tr("Cognitive screening in the same group ","غربالگری شناختی در یک گروه مشترک ")+num(edition("[1]","[14]")),2)
    para(tr("The proportion of positive results differed between tests. Both tests assessed the same 1,353 people. The groups can overlap, and a positive screen alone cannot establish dementia.",
            "هر دو آزمون روی همان ۱۳۵۳ نفر انجام شد. درصد نتایج مثبت بسته به ابزار متفاوت بود. ممکن است نتیجه هر دو آزمون برای یک نفر مثبت باشد. غربالگری به‌تنهایی برای تشخیص زوال عقل کافی نیست."))
    for key, name, color in [("cognitive_impairment_mmse","MMSE",teal),("cognitive_impairment_6cit","6-CIT",navy)]:
        b=bench[key]
        n,total=b["numerator"],b["denominator"]
        test, ratio, pct = row([6,7,4],[white]*3)
        label(test,name,color,ltr=True).alignment=2 if fa else 0
        label(ratio,tr(f"{n:,} of {total:,}",num(f"{n} نفر از {total}")),bold=False).alignment=1
        label(pct,num(f"{b['value_pct']}%"),color,15 if fa else 13).alignment=2
        bar([n,total-n],[color,"E3E9EB"])
    para(tr("Each full bar represents 100% of participants. Comparisons require consistent testing criteria.",
            "طول کامل هر نوار نشان‌دهنده ۱۰۰٪ شرکت‌کنندگان است. مقایسه مستلزم کاربرد معیارهای یکسان است."),size=13 if fa else 10)
    para(tr("Two findings for routine care","دو یافته برای مراقبت‌های معمول"),2)
    for key,title,note,shade in [
        ("t2dm_wave1",tr("Type 2 diabetes at baseline ","دیابت نوع دو در آغاز مطالعه ")+num(edition("[2]","[11]")),
         tr("The date of the last care review helps identify overdue follow-up.","تاریخ آخرین بازبینی برنامه مراقبت، مبنای شناسایی موارد معوق است."),mist),
        ("tetanus_nonimmune",tr("Lack of protective tetanus antibodies ","فقدان پادتن محافظ در برابر کزاز ")+num(edition("[3]","[63]")),
         tr("Assessment of booster eligibility also requires vaccination history.","تعیین نیاز به دوز یادآور مستلزم بررسی سابقه واکسیناسیون نیز هست."),cream)]:
        b=bench[key]
        n,total=b["numerator"],b["denominator"]
        metric, copy = row([4.4,12.6],[shade,shade])
        label(metric,num(f"{b['value_pct']:g}%"),navy,18).alignment=1
        para(tr(f"{n:,} of {total:,}",num(f"{n} نفر از {total}")),p=metric.add_paragraph(),size=13 if fa else 11).alignment=1
        label(copy,title)
        para(note,p=copy.add_paragraph(),size=14 if fa else 12)
    if ministry:
        para(tr("Conditions for a pilot","شرایط اجرای آزمایشی"),2)
        para(tr("Any pilot requires an assessment of referral capacity and cost. Evaluation should cover timely completion, waiting times and rural access. The evidence remains insufficient to estimate local osteoporosis prevalence or concurrent use of multiple medicines [M].",
                "ارزیابی ظرفیت پذیرش و هزینه، پیش‌نیاز اجرای آزمایشی است. پایش برنامه باید تکمیل به‌موقع ارجاع، زمان انتظار و دسترسی روستاییان را پوشش دهد. شواهد برای برآورد شیوع محلی پوکی استخوان و مصرف هم‌زمان چند دارو کافی نیست [M]."))
        para(tr("Citation convention","راهنمای ارجاع به منابع"),2)
        para(tr("Numbers in brackets identify articles in the study register. Letters identify methods and policy sources. The references on pages 25–28 link to the original publications.",
                "عدد در کروشه شناسه مقاله و حرف نشانه منبع تکمیلی است. پیوند منابع در صفحات ۲۵ تا ۲۸ آمده است."),size=13 if fa else 11)
    else:
        para(tr("When to expand the pilot","شرط گسترش اجرای آزمایشی"),2)
        para(tr("Consider expansion if more of the referrals due are completed without longer waits or wider access gaps. These local samples describe care needs. They cannot predict the pilot’s effect or establish current district prevalence [1–3].",
                "اگر سهم ارجاع‌های انجام‌شده افزایش یافت و زمان انتظار و شکاف دسترسی بیشتر نشد، گسترش برنامه را بررسی کنید. این نمونه‌های محلی برای تعیین شیوع فعلی در شهرستان یا پیش‌بینی اثر برنامه کافی نیستند [۱ تا ۳]."))


        para(tr("Explore the study results and sources in the Birjand dashboard [5]",
                "مشاهده نتایج مطالعات و منابع در داشبورد بیرجند [۵]"), size=13 if fa else 11, url=site+"#g=overview")
    if ministry:
        folder = root / "ministry"
        def read(name):
            blocks = (folder/(name+".txt")).read_text("utf-8-sig").strip().split("\n\n")
            return [[tr(*line.split("|")) if "|" in line else line for line in block.splitlines()] for block in blocks]
        targets=[doc.tables[0].cell(0,0).paragraphs[1],summary,None]
        def chapter(title):
            targets.append(para(title,1,new=True,size=21))
        def section(block):
            chapter(block[0])
            for head,body in zip(block[1::2],block[2::2]):
                para(head,2)
                para(body)
        sections=read("sections")
        domains=read("domains")
        kpis=data["kpi_scorecard"]
        assert len(kpis)==len(domains)==14 and len(sections)==6
        para(tr("Table of contents","فهرست مطالب"),1,new=True,size=21)
        contents=[]
        def entry(page,topic):
            cells=row([15,2],[mist if len(contents)%2==0 else "F5F8FA"]*2)
            for cell,value in zip(cells,[topic,num(str(page))]):
                p=label(cell,value,teal if cell is cells[1] else navy,13 if fa else 11.5,False)
                p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(1)
                p.paragraph_format.line_spacing=Pt(19)
                if cell is cells[1]:
                    p.alignment=1
                link=tag("hyperlink",anchor=f"Section{page}",history=1)
                link.append(p.runs[0]._r)
                p._p.append(link)
            contents.append(page)
        def group(en,ir):
            p=para(tr(en,ir),2,size=14 if fa else 13)
            p.paragraph_format.space_after=Pt(3)
        group("Purpose and methods","هدف و روش بررسی")
        entry(1,tr("Introduction and purpose","مقدمه و کاربرد سند"))
        entry(2,summary.text)
        entry(4,sections[0][0])
        group("Evidence by health domain","شواهد به تفکیک حوزه سلامت")
        for page,block in enumerate(domains,5):
            entry(page,block[1])
        group("Policy options and implementation","گزینه‌های سیاستی و اجرا")
        for page,block in enumerate(sections[1:],19):
            entry(page,block[0])
        group("Evidence coverage and references","پوشش شواهد و منابع")
        entry(24,tr("Study coverage by domain","پوشش مطالعات به تفکیک حوزه"))
        entry(25,tr("Birjand studies, pages 25–27","مطالعات بیرجند، صفحات ۲۵ تا ۲۷"))
        entry(28,tr("Methods and policy references","منابع روش‌شناختی و سیاستی"))
        section(sections[0])
        coverage=[counts[k] for k in ("fulltext","abstract_only","metadata_only")]
        bar(coverage,[teal,navy,gold])
        para(tr("43 full texts including preprints, 19 abstracts alone and 2 metadata records among 64 reports [M].",
                "از ۶۴ گزارش، ۴۳ متن کامل شامل پیش‌چاپ، ۱۹ چکیده تنها و ۲ مورد فقط فراداده در دسترس بود [M]."),size=13 if fa else 11)
        para(tr("Interpretation of statistical measures","راهنمای خواندن نتایج آماری"),2)
        para(tr("A percentage applies to the population defined by its denominator. An odds ratio of 1 indicates equal odds in the groups compared. If its 95% confidence interval includes 1, the data are compatible with no difference. Adjustment accounts only for the factors in the model.",
                "هر درصد باید بر اساس جمعیتی تفسیر شود که در مخرج آن قرار دارد. نسبت شانس برابر یک به معنای برابری شانس در دو گروه است. اگر فاصله اطمینان ۹۵٪ شامل یک باشد، داده‌ها با نبود تفاوت نیز سازگارند. تعدیل آماری فقط عوامل واردشده در مدل را در نظر می‌گیرد."))
        used=set()
        for block in domains:
            refs,title,lead,results,limit,action,risk,metric=block
            chapter(title)
            label(row([17],[mist])[0],lead,teal,15 if fa else 14)
            for head,body in [(tr("Local evidence","شواهد محلی"),results),(tr("Interpretation and limitations","تفسیر و محدودیت‌ها"),limit),
                              (tr("Proposed service response","پیشنهاد برای ارائه خدمت"),action),(tr("Implementation risk","ملاحظه اجرایی"),risk),
                              (tr("Proposed measure","شاخص پیشنهادی"),metric)]:
                para(head,2)
                para(body)
            for key in refs.split():
                used.add(int(key))
                a=articles[f"ART-{int(key):03}"]
                loc="Abstract" if int(key) in [22,29,33,35,46,51,52,54,63,66,3,12] else "Periodontitis table" if key=="26" else "Table 1"
                para(f"[{key}]  {a['first_author']} ({a['year']}). {loc}.  doi:{a['doi']}",ltr=True,url=a["doi_url"],size=10)
        for block in sections[1:]:
            section(block)
        chapter(tr("Study coverage by domain","پوشش مطالعات به تفکیک حوزه"))
        para(tr("The middle column counts unique titles matching the domain rule. The final column counts full texts among them. One title can match several domains. These counts describe availability, not quality or disease burden [M].",
                "ستون میانی تعداد عناوین یکتای منطبق با قاعده هر حوزه و ستون آخر تعداد متون کامل همان گروه را نشان می‌دهد. یک عنوان می‌تواند در چند حوزه قرار گیرد. این شمارش دسترسی به شواهد را نشان می‌دهد و معیاری برای کیفیت یا بار بیماری نیست [M]."))
        def grid(items,idx):
            cells=row([10,3.5,3.5],([navy]*3 if idx==0 else [mist if idx%2 else "F3F6FA"]*3))
            for j,(c,v) in enumerate(zip(cells,items)):
                el=label(c,v,navy if idx else white,13 if fa else 11.5,not idx or bool(j))
                if j: el.alignment=1
        grid([tr("Domain","حوزه"),tr("Titles","عنوان"),tr("Full texts","متن کامل")],0)
        for idx,(block,k) in enumerate(zip(domains,kpis),1):
            grid([block[1],num(str(k["unique_studies_dedicated"])),num(str(k["fulltext_count"]))],idx)
        para(tr("Interpretation of study coverage","راهنمای خواندن جدول"),2)
        para(tr("A match for one topic in a combined category can obscure gaps in another. For example, publications on infection and immunity do not supply an estimate for concurrent medicine use.",
                "در گروه‌های ترکیبی ممکن است شواهد یک موضوع، کمبود شواهد موضوع دیگر را پنهان کند. برای نمونه، مطالعات عفونت و ایمنی، برآوردی از مصرف هم‌زمان چند دارو ارائه نمی‌کنند."))
        keys=sorted(used)
        for start in range(0,len(keys),5):
            chapter(tr("Cited Birjand studies","مطالعات مورد استناد بیرجند"))
            para(tr("Numbers follow the project register. Titles link to the published articles. Where relevant, the second DOI identifies an archived preprint [M].",
                    "شماره‌ها مطابق فهرست پروژه است. عنوان به مقاله منتشرشده پیوند دارد. در موارد مربوط، شناسه دوم نسخه پیش‌چاپ ذخیره‌شده را نشان می‌دهد [M]."),size=13 if fa else 11)
            for key in keys[start:start+5]:
                a=articles[f"ART-{key:03}"]
                para(f"[{key}]  {a['first_author']} et al. ({a['year']}). {a['title']}",ltr=True,size=11.5,url=a["doi_url"])
                para(f"{a['journal']}.  DOI {a['doi']}",ltr=True,size=10.5)
                if a["cached_preprint"]:
                    para("Archived preprint   "+a["cached_preprint"],ltr=True,size=10,url="https://doi.org/"+a["cached_preprint"])
        chapter(tr("Methods and policy references","منابع روش‌شناختی و سیاستی"))
        para(tr("The document adapts Iranian policy-writing guidance [P], research on evidence use in the Iranian Ministry [H], WHO guidance [E] and a Canadian evidence brief [C]. These sources inform the format. They do not imply Ministry approval.",
                "ساختار سند با استفاده از راهنمای ایرانی نگارش خلاصه سیاستی [P]، پژوهش کاربرد شواهد در وزارت بهداشت [H]، راهنمای سازمان جهانی بهداشت [E] و نمونه کانادایی [C] تنظیم شده است. این منابع به معنای تأیید وزارت بهداشت نیستند."))
        for text,url in [
            ("[B] Moodi et al. Birjand longitudinal aging study (BLAS). Study protocol and design. 2020. doi:10.1007/s40200-020-00504-5","https://doi.org/10.1007/s40200-020-00504-5"),
            ("[M] EHRC. Birjand study register, domain rules and methods. December 2026.",site+"#g=methods"),
            ("[R] EHRC. Individual finding decisions and source identifiers. CSV.",site+"downloads/finding_review.csv"),
            ("[P] Mosadeghrad AM. Writing a policy brief in the health sector. Payesh. 2024. doi:10.61186/payesh.23.1.131","https://doi.org/10.61186/payesh.23.1.131"),
            ("[H] Validity and reliability of the Evidence Utilisation in Policymaking Measurement Tool. Health Research Policy and Systems. 2017. doi:10.1186/s12961-017-0232-6","https://doi.org/10.1186/s12961-017-0232-6"),
            ("[I] Evaluation of Elderly’s Integrated Healthcare components in primary healthcare centers of Tehran, Iran. PMC8318151.","https://pmc.ncbi.nlm.nih.gov/articles/PMC8318151/"),
            ("[N] Process Evaluation of a National Elderly Nutrition–Care Program in Iran. PMC7434527.","https://pmc.ncbi.nlm.nih.gov/articles/PMC7434527/"),
            ("[W] WHO. Integrated care for older people. Guidance for person-centred assessment and pathways in primary care, second edition.","https://www.who.int/publications/i/item/9789240103726"),
            ("[E] WHO Europe. Evidence briefs for policy. WHO-EURO-2020-1740-41491-56588.","https://iris.who.int/handle/10665/337950"),
            ("[C] McMaster Health Forum. Strengthening Care for Frail Older Adults in Canada.","https://www.mcmasterforum.org/docs/default-source/Product-Documents/evidence-briefs/strengthening-care-frail-older-adults-eb.pdf")]:
            para(text,ltr=True,size=11,url=url)
        para(tr("Before submission","پیش از ارسال"),2)
        para(tr("The issuing team should verify final article versions, local protocols and costs, confirm authorship, funding and interests, and obtain permission for institutional attribution. No endorsement is asserted.",
                "گروه ارائه‌دهنده نسخه نهایی مقالات، ضوابط محلی و هزینه‌ها را بررسی و پدیدآورندگان، تأمین مالی و تعارض منافع را مشخص کند. مجوز انتساب سازمانی اخذ شود. تأیید رسمی مفروض نیست."))
        assert len(targets)==28 and len(contents)==len(set(contents))==25
        for page in contents:
            target=targets[page-1]._p
            target.insert(1,tag("bookmarkStart",id=page,name=f"Section{page}"))
            target.append(tag("bookmarkEnd",id=page))
        report = folder / ("Birjand-Ministry-" + tr("EN", "FA") + ".docx")
        doc.save(report)
        # Keep existing dashboard URLs and bookmarks on the Ministry edition.
        shutil.copyfile(report, out / ("Birjand-" + tr("EN", "FA") + ".docx"))
        return


    para(tr("How to test the proposal","شیوه اجرای آزمایشی پیشنهاد"),1,new=True)
    para(tr("Why start with follow-up?","چرا از پیگیری شروع کنیم؟"),2)
    para(tr("The studies describe health needs but do not measure missed appointments or prove that a register will help. A pilot can establish where patients lose contact with care before the district invests in additional screening.","مطالعات وضعیت سلامت را توصیف می‌کنند. تعداد نوبت‌های از دست رفته و اثربخشی ثبت پیگیری در این مطالعات سنجیده نشده است. اجرای آزمایشی پیش از گسترش غربالگری نشان می‌دهد ارتباط سالمند با خدمات مراقبتی در کدام مرحله قطع می‌شود."))
    para(tr("Options for the district","گزینه‌های پیش روی شبکه بهداشت"),2)
    para(tr("Keeping current visits unchanged requires no new reporting but may leave referrals unresolved. A separate screening campaign could reach people who rarely attend, yet could overwhelm referral services. We propose testing follow-up in existing clinics first, with outreach for people who cannot attend.","ادامه روند فعلی نیازی به گزارش‌دهی تازه ندارد، اما ممکن است نتیجه ارجاع روشن نشود. کارزار جداگانه غربالگری می‌تواند به افراد کم‌مراجعه دسترسی پیدا کند، ولی ممکن است از ظرفیت مراکز ارجاع فراتر رود. پیشنهاد می‌شود ابتدا پیگیری در مراکز موجود و تماس با افراد ناتوان از مراجعه آزموده شود."))
    para(tr("Responsibilities at each visit [1–4]","مسئولیت‌ها در هر ویزیت [۱ تا ۴]"),2)
    for index, (role, en, ir) in enumerate([
        (tr("Nurse","پرستار"), "The nurse asks what matters most to the older adult. If cognition is a concern, document the instrument, language and any barriers to completing it. Arrange clinical review when indicated.","پرستار اولویت سالمند را می‌پرسد. در صورت نگرانی درباره شناخت، نام ابزار، زبان آزمون و موانع پاسخ‌گویی را ثبت می‌کند و در صورت نیاز برای ارزیابی بالینی وقت می‌گیرد."),
        (tr("Clinician","پزشک"), "The clinician checks the diabetes care plan and vaccination history. Use local protocols for clinical decisions. Mark missing records as unknown and assign someone to retrieve them.","پزشک برنامه مراقبت دیابت و سابقه واکسیناسیون را بررسی می‌کند. مبنای تصمیم بالینی، دستورالعمل محلی است. اگر سابقه در دسترس نیست، وضعیت را نامشخص ثبت و مسئول بازیابی آن را تعیین می‌کند."),
        (tr("Health worker","مراقب سلامت"), "With consent, the health worker agrees on a contact method and due date. Confirm whether the visit took place and record barriers such as transport or cost. Keep identifying details within the care team.","مراقب سلامت با رضایت سالمند، شیوه تماس و موعد پیگیری را تعیین می‌کند. سپس انجام مراجعه و موانعی مانند رفت‌وآمد یا هزینه را ثبت می‌کند. اطلاعات هویتی در اختیار تیم مراقبت می‌ماند.")]):
        who, task = row([3.6,13.4],[navy if index%2 else teal, "F1F4F8" if index%2 else mist])
        label(who,role,white).alignment=1
        label(task,tr(en,ir),size=14 if fa else 12,bold=False)
    para(tr("What would justify expansion?","چه زمانی گسترش برنامه موجه است؟"),2)
    para(tr("Compare completed referrals with all referrals due in the same period. Count unknown outcomes separately within that denominator. Also track staff time per visit, waiting time and the share of eligible people reached in rural and urban areas.","تعداد ارجاع‌های انجام‌شده را بر کل ارجاع‌هایی که موعدشان در همان دوره بوده تقسیم کنید. موارد با نتیجه نامشخص را جداگانه بشمارید و در مخرج نگه دارید. زمان کارکنان برای هر ویزیت، زمان انتظار و سهم افراد واجد شرایط تحت پوشش را به تفکیک شهر و روستا بسنجید."))
    para(tr("Compare with a baseline audit using the same definitions. Consider expansion only if completion improves without longer waits or wider access gaps. Otherwise address the bottleneck first. No costs or effects have been estimated.","نتایج را با بررسی پیش از اجرا و با تعریف یکسان مقایسه کنید. تنها در صورت بهبود تکمیل ارجاع، بدون افزایش انتظار یا شکاف دسترسی، گسترش برنامه را بررسی کنید. در غیر این صورت ابتدا مانع را برطرف کنید. هزینه و اثر برنامه هنوز برآورد نشده است."))
    para(tr("Evidence and sources","شواهد و منابع"),1,new=True)
    para(tr("How the evidence was selected [5]","روش انتخاب شواهد [۵]"),2)
    para(tr("The supplied list contained 68 DOI records. Merging 4 preprint pairs left 64 distinct studies. We retrieved 43 full texts (including preprints), 19 abstracts alone and 2 metadata-only records. This is a targeted synthesis of the supplied material, not a systematic review.","فهرست ورودی شامل ۶۸ رکورد دارای شناسه دیجیتال بود. پس از ادغام ۴ جفت پیش‌چاپ و مقاله، ۶۴ مطالعه یکتا باقی ماند. برای ۴۳ مطالعه متن کامل (شامل پیش‌چاپ‌ها)، برای ۱۹ مطالعه فقط چکیده و برای ۲ مطالعه فقط فراداده در دسترس پروژه بود. این جمع‌بندی هدفمند از فهرست موجود است و مرور نظام‌مند محسوب نمی‌شود."))
    coverage=[counts[k] for k in ("fulltext","abstract_only","metadata_only")]
    assert sum(coverage)==counts["total"]
    palette=[teal,navy,"B5691F"]
    bar(coverage,palette)
    for cell, value, text, color in zip(row([5.7,5.6,5.7],[white]*3),coverage,
            [tr("full texts","متن کامل"),tr("abstracts only","فقط چکیده"),tr("metadata only","فقط فراداده")],palette):
        label(cell,num(str(value))+" "+text,color).alignment=1
    para(tr("We selected local studies with traceable counts and a possible follow-up action in primary care. The selection reflects editorial judgement. Participants may overlap across papers. Each percentage uses its own sample. These cross-sectional estimates cannot establish cause, current district prevalence or intervention benefit.","مطالعات محلی دارای تعداد قابل ردیابی و امکان پیگیری در مراقبت اولیه با قضاوت تدوینگران انتخاب شدند. افراد ممکن است در چند مقاله مشترک باشند. هر درصد به نمونه همان مطالعه مربوط است. از این برآوردهای مقطعی نمی‌توان رابطه علّی، شیوع فعلی در شهرستان یا اثربخشی مداخله را نتیجه گرفت."))
    fc=data["summary"]["finding_counts"]
    para(tr(
        f"AI reviewers checked {fc['reviewed']} extracted findings individually. They corrected {fc['corrected']}, retained {fc['unchanged']} unchanged and withheld {fc['excluded']}. Of {fc['unique_study_findings']} retained, {fc['abstract_evidence']} relied on abstracts alone. See log [6].",
        num(f"دستیاران هوش مصنوعی {fc['reviewed']} یافته را جداگانه بررسی کردند. {fc['corrected']} مورد اصلاح شد، {fc['unchanged']} مورد بدون تغییر ماند و {fc['excluded']} مورد کنار گذاشته شد. از {fc['unique_study_findings']} یافته باقی‌مانده، {fc['abstract_evidence']} مورد فقط بر چکیده متکی بود [۶].")))
    para(tr("Reading the estimates","تفسیر برآوردها"),2)
    para(tr("Table 1 reports results for the Mini-Mental State Examination (MMSE) and the Six Item Cognitive Impairment Test (6-CIT) [1]. Diabetes was defined by fasting blood sugar of at least 126 mg/dL or previous physician diagnosis [2]. The tetanus estimate measures antibodies, not vaccination coverage [3].","جدول ۱ نتایج آزمون کوتاه وضعیت ذهنی و آزمون شش‌سؤالی اختلال شناختی را گزارش می‌کند [۱]. معیار دیابت، قند خون ناشتا دست‌کم ۱۲۶ میلی‌گرم در دسی‌لیتر یا تشخیص قبلی پزشک بود [۲]. برآورد کزاز به سنجش پادتن مربوط است و پوشش واکسیناسیون را نشان نمی‌دهد [۳]."))
    para(tr("Sources and verification links","منابع و پیوندهای بررسی"),2)
    for i,(aid,desc) in enumerate([
        ("ART-014","Ramezani Kashal et al. (2024). Cognitive impairment and anthropometric indices. Table 1."),
        ("ART-011","Darabi et al. (2026). Dairy intake and type 2 diabetes. Methods and Table 1."),
        ("ART-063","Ebrahimzade et al. (2022). Tetanus immunity in Birjand. J Birjand Univ Med Sci. 29(1), p. 73.")],1):
        para(f"[{i}] {aid}   {desc}",ltr=True,size=11)
        url="https://doi.org/"+articles[aid]["doi"]
        para(url,ltr=True,size=10,url=url)

    para(tr("[4] WHO. Integrated care for older people (ICOPE), 2nd ed. Person-centred care.","[۴] سازمان جهانی بهداشت. راهنمای مراقبت یکپارچه سالمندان، ویرایش دوم. چارچوب مراقبت فردمحور."),url="https://www.who.int/publications/i/item/9789240103726")
    para(tr("[5] EHRC. Birjand evidence dashboard, Methods and study register, 26 December 2026.","[۵] مرکز تحقیقات سلامت سالمندان. روش‌شناسی و فهرست مطالعات بیرجند، ۲۶ دسامبر ۲۰۲۶."),url=site+"#g=methods")
    para(tr("[6] Finding review log (CSV)  •  F-0077, F-0078, F-0037, F-0301","[۶] گزارش بررسی تک‌تک یافته‌ها و دلایل اصلاح یا حذف آن‌ها"),url=site+"downloads/finding_review.csv")
    doc.save(out/("Birjand-"+tr("EN","FA")+".docx"))

if __name__ == "__main__":
    for persian in (True,False):
        build(persian, ministry=True)
