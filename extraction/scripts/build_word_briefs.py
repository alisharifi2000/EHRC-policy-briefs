"""Build the two December 2026 Birjand decision briefs from the audited snapshot."""
import io
import json
from pathlib import Path

import matplotlib.pyplot as plt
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
    assert bench[key]["article_id"] == aid and bench[key]["value_pct"] == round(100*n/total,precision)

org = "مرکز تحقیقات سلامت سالمندان دانشگاه علوم پزشکی تهران"
eng = "Elderly Health Research Center, Tehran University of Medical Sciences"
navy,teal,ink = "163B56","00695F","203747"
site = "https://alisharifi2000.github.io/EHRC-policy-briefs/"

def tag(name, **attrs):
    e = OxmlElement("w:"+name)
    for k,v in attrs.items():
        e.set(qn("w:"+k),str(v))
    return e

def build(fa):
    def tr(en,ir):
        return ir if fa else en
    def num(s):
        return s.translate(str.maketrans("0123456789.%","۰۱۲۳۴۵۶۷۸۹٫٪")) if fa else s
    doc = Document()
    sec = doc.sections[0]
    sec.page_width,sec.page_height = Cm(21),Cm(29.7)
    sec.left_margin=sec.right_margin=Cm(2)
    sec.top_margin=sec.bottom_margin=Cm(2.1)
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
        f.space_before=Pt(6 if level==2 else 0)
        f.space_after=Pt(6)
        f.line_spacing=1.08
        if new: f.page_break_before=True
        r=p.add_run(s)
        font=("B Titr" if level else "B Nazanin") if rtl else "Calibri"
        r.font.name=font
        r.bold=bool(level)
        size=size or ({0:14,1:23,2:16} if rtl else {0:12,1:24,2:15})[level]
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
    para(tr("BIRJAND     /     HEALTHY AGEING                                      POLICY BRIEF     •     DEC 2026","خلاصه سیاستی     ◆     سلامت سالمندان بیرجند     |     دسامبر ۲۰۲۶"),p=sec.header.paragraphs[0],size=12 if fa else 10,color=teal)
    footer=para(tr(eng,org)+"      •      ",p=sec.footer.paragraphs[0],size=12 if fa else 10,color=navy)
    footer._p.append(tag("fldSimple",instr="PAGE"))
    para(doc.core_properties.title,1)
    para(tr("Decision for the district primary care team","تصمیم پیشنهادی برای مدیران شبکه بهداشت شهرستان"),2)
    para(tr("Pilot a follow-up register during routine visits. Record the older adult’s priorities, agree on the next step and name the person who will check that it happened. Start with cognition, diabetes care and vaccination history.","پیشنهاد می‌شود شبکه بهداشت بیرجند در ویزیت‌های معمول، ثبت و پیگیری مراقبت را به‌صورت آزمایشی اجرا کند. تیم مراقبت اولویت سالمند را بپرسد، درباره گام بعدی با او توافق کند و مسئول پیگیری را مشخص کند. نقطه آغاز، بررسی وضعیت شناختی، مراقبت دیابت و سابقه واکسیناسیون است."))
    para(tr("Cognitive screening depends on the instrument [1]","نتیجه غربالگری شناختی به ابزار سنجش بستگی دارد [۱]"),2)
    para(tr("Among the same 1,353 participants, the Mini-Mental State Examination (MMSE) classified 789 as impaired. The Six Item Cognitive Impairment Test (6-CIT) classified 869. These groups can overlap. The chart shows the percentage classified by each test.","در میان همان ۱۳۵۳ شرکت‌کننده، آزمون کوتاه وضعیت ذهنی (MMSE) در ۷۸۹ نفر و آزمون شش‌سؤالی اختلال شناختی (6-CIT) در ۸۶۹ نفر اختلال شناختی نشان داد. ممکن است افراد در هر دو گروه قرار گرفته باشند. نمودار درصد شناسایی با هر آزمون را نشان می‌دهد."))
    fig,ax=plt.subplots(figsize=(7,1.26))
    for y,label,v in [(1,"MMSE",58.3),(0,"6-CIT",64.2)]:
        ax.barh(y,100,height=.64,color="#E6EFEE")
        ax.barh(y,v,height=.64,color="#"+teal)
        ax.text(-2,y,label,ha="right",va="center",weight="bold",color="#"+navy)
        ax.text(v+2,y,f"{v}%",va="center",weight="bold",color="#"+navy)
    ax.set(xlim=(-14,100),ylim=(-.7,1.55))
    for x in (0,50,100):
        ax.text(x,-.64,str(x)+"%",ha="center",fontsize=9)
    ax.axis("off")
    fig.subplots_adjust(0.01,.04,.95,1)
    buf=io.BytesIO()
    fig.savefig(buf,format="png",dpi=220)
    plt.close(fig)
    pic=doc.add_picture(buf,width=Cm(16.6))
    pic._inline.docPr.set("descr",num("MMSE 58.3%   6-CIT 64.2% [1]"))
    para(tr("A positive screen alone cannot establish dementia. Agree on the tool and referral criteria before estimating the number of appointments needed.","نتیجه مثبت غربالگری به‌تنهایی برای تشخیص زوال عقل کافی نیست. پیش از برآورد تعداد نوبت‌های لازم، ابزار سنجش و معیار ارجاع را مشخص کنید."))
    para(tr("Type 2 diabetes     366 of 1,348  •  27.15% [2]","دیابت نوع دو     ۳۶۶ نفر از ۱۳۴۸ نفر  •  ۲۷٫۱۵٪ [۲]"),2)
    para(tr("At baseline, these participants met the study definition of type 2 diabetes. Ask when their care was last reviewed before ordering another assessment.","این افراد در شروع مطالعه معیار دیابت نوع دو را داشتند. پیش از درخواست ارزیابی مجدد، زمان آخرین بررسی مراقبت دیابت را از سالمند بپرسید."))
    para(tr("Lack of tetanus immunity     132 of 186  •  71% [3]","فقدان ایمنی در برابر کزاز     ۱۳۲ نفر از ۱۸۶ نفر  •  ۷۱٪ [۳]"),2)
    para(tr("In this small local study, 132 participants lacked protective antibodies. Review vaccination records. The result cannot establish how many residents need a booster.","در این نمونه کوچک محلی، ۱۳۲ نفر طبق سنجش پادتن، ایمنی محافظ نداشتند. سوابق واکسیناسیون را بررسی کنید. از این یافته نمی‌توان تعداد افراد نیازمند دوز یادآور در شهرستان را تعیین کرد."))

    para(tr("How to test the proposal","شیوه اجرای آزمایشی پیشنهاد"),1,new=True)
    para(tr("Why start with follow-up?","چرا از پیگیری شروع کنیم؟"),2)
    para(tr("The studies describe health needs but do not measure missed appointments or prove that a register will help. A pilot can establish where patients lose contact with care before the district invests in additional screening.","مطالعات وضعیت سلامت را توصیف می‌کنند. تعداد نوبت‌های از دست رفته و اثربخشی ثبت پیگیری در این مطالعات سنجیده نشده است. اجرای آزمایشی پیش از گسترش غربالگری نشان می‌دهد ارتباط سالمند با خدمات مراقبتی در کدام مرحله قطع می‌شود."))
    para(tr("Options for the district","گزینه‌های پیش روی شبکه بهداشت"),2)
    para(tr("Keeping current visits unchanged requires no new reporting but may leave referrals unresolved. A separate screening campaign could reach people who rarely attend, yet could overwhelm referral services. We propose testing follow-up in existing clinics first, with outreach for people who cannot attend.","ادامه روند فعلی نیازی به گزارش‌دهی تازه ندارد، اما ممکن است نتیجه ارجاع روشن نشود. کارزار جداگانه غربالگری می‌تواند به افراد کم‌مراجعه دسترسی پیدا کند، ولی ممکن است از ظرفیت مراکز ارجاع فراتر رود. پیشنهاد می‌شود ابتدا پیگیری در مراکز موجود و تماس با افراد ناتوان از مراجعه آزموده شود."))
    para(tr("Responsibilities at each visit [1–4]","مسئولیت‌ها در هر ویزیت [۱ تا ۴]"),2)
    for en,ir in [
        ("The nurse asks what matters most to the older adult. If cognition is a concern, document the instrument, language and any barriers to completing it. Arrange clinical review when indicated.","پرستار اولویت سالمند را می‌پرسد. در صورت نگرانی درباره شناخت، نام ابزار، زبان آزمون و موانع پاسخ‌گویی را ثبت می‌کند و در صورت نیاز برای ارزیابی بالینی وقت می‌گیرد."),
        ("The clinician checks the diabetes care plan and vaccination history. Use local protocols for clinical decisions. Mark missing records as unknown and assign someone to retrieve them.","پزشک برنامه مراقبت دیابت و سابقه واکسیناسیون را بررسی می‌کند. مبنای تصمیم بالینی، دستورالعمل محلی است. اگر سابقه در دسترس نیست، وضعیت را نامشخص ثبت و مسئول بازیابی آن را تعیین می‌کند."),
        ("With consent, the health worker agrees on a contact method and due date. Confirm whether the visit took place and record barriers such as transport or cost. Keep identifying details within the care team.","مراقب سلامت با رضایت سالمند، شیوه تماس و موعد پیگیری را تعیین می‌کند. سپس انجام مراجعه و موانعی مانند رفت‌وآمد یا هزینه را ثبت می‌کند. اطلاعات هویتی در اختیار تیم مراقبت می‌ماند.")]:
        para(tr(en,ir))
    para(tr("What would justify expansion?","چه زمانی گسترش برنامه موجه است؟"),2)
    para(tr("Compare completed referrals with all referrals due in the same period. Count unknown outcomes separately within that denominator. Also track staff time per visit, waiting time and the share of eligible people reached in rural and urban areas.","تعداد ارجاع‌های انجام‌شده را بر کل ارجاع‌هایی که موعدشان در همان دوره بوده تقسیم کنید. موارد با نتیجه نامشخص را جداگانه بشمارید و در مخرج نگه دارید. زمان کارکنان برای هر ویزیت، زمان انتظار و سهم افراد واجد شرایط تحت پوشش را به تفکیک شهر و روستا بسنجید."))
    para(tr("Compare with a baseline audit using the same definitions. Consider expansion only if completion improves without longer waits or wider access gaps. Otherwise address the bottleneck first. No costs or effects have been estimated.","نتایج را با بررسی پیش از اجرا و با تعریف یکسان مقایسه کنید. تنها در صورت بهبود تکمیل ارجاع، بدون افزایش انتظار یا شکاف دسترسی، گسترش برنامه را بررسی کنید. در غیر این صورت ابتدا مانع را برطرف کنید. هزینه و اثر برنامه هنوز برآورد نشده است."))
    para(tr("Evidence and sources","شواهد و منابع"),1,new=True)
    para(tr("How the evidence was selected [5]","روش انتخاب شواهد [۵]"),2)
    para(tr("The supplied list contained 68 DOI records. Merging 4 preprint pairs left 64 distinct studies. The cache held 43 full texts (including preprints), 19 abstracts alone and 2 metadata-only records. This is a targeted synthesis of the supplied material, not a systematic review.","فهرست ورودی شامل ۶۸ رکورد دارای شناسه دیجیتال بود. پس از ادغام ۴ جفت پیش‌چاپ و مقاله، ۶۴ مطالعه یکتا باقی ماند. برای ۴۳ مطالعه متن کامل (شامل پیش‌چاپ‌ها)، برای ۱۹ مطالعه فقط چکیده و برای ۲ مطالعه فقط فراداده در دسترس پروژه بود. این جمع‌بندی هدفمند از فهرست موجود است و مرور نظام‌مند محسوب نمی‌شود."))
    para(tr("We selected local studies with traceable counts and a possible follow-up action in primary care. The selection reflects editorial judgement. Participants may overlap across papers. Each percentage uses its own sample. These cross-sectional estimates cannot establish cause, current district prevalence or intervention benefit.","مطالعات محلی دارای تعداد قابل ردیابی و امکان پیگیری در مراقبت اولیه با قضاوت تدوینگران انتخاب شدند. افراد ممکن است در چند مقاله مشترک باشند. هر درصد به نمونه همان مطالعه مربوط است. از این برآوردهای مقطعی نمی‌توان رابطه علّی، شیوع فعلی در شهرستان یا اثربخشی مداخله را نتیجه گرفت."))
    fc=data["summary"]["finding_counts"]
    para(tr(
        f"AI reviewers checked {fc['reviewed']} extracted findings individually. They corrected {fc['corrected']}, retained {fc['unchanged']} unchanged and withheld {fc['excluded']}. Of {fc['unique_study_findings']} retained, {fc['abstract_evidence']} relied on abstracts alone. See the decision log [6].",
        num(f"دستیاران هوش مصنوعی {fc['reviewed']} یافته را جداگانه بررسی کردند. {fc['corrected']} مورد اصلاح شد، {fc['unchanged']} مورد بدون تغییر ماند و {fc['excluded']} مورد کنار گذاشته شد. از {fc['unique_study_findings']} یافته باقی‌مانده، {fc['abstract_evidence']} مورد فقط بر چکیده متکی بود [۶].")))
    para(tr("Reading the estimates","تفسیر برآوردها"),2)
    para(tr("Table 1 of the published article confirms both cognitive screening counts [1]. Diabetes was defined by fasting blood sugar of at least 126 mg/dL or previous physician diagnosis [2]. The tetanus estimate measures antibodies, not vaccination coverage [3].","جدول ۱ مقاله منتشرشده تعداد افراد در هر دو آزمون شناختی را تأیید می‌کند [۱]. معیار دیابت، قند خون ناشتا دست‌کم ۱۲۶ میلی‌گرم در دسی‌لیتر یا تشخیص قبلی پزشک بود [۲]. برآورد کزاز به سنجش پادتن مربوط است و پوشش واکسیناسیون را نشان نمی‌دهد [۳]."))
    para(tr("Sources and verification links","منابع و پیوندهای بررسی"),2)
    for i,(aid,desc) in enumerate([
        ("ART-014","Ramezani Kashal et al. (2024). Cognitive impairment and anthropometric indices. Table 1."),
        ("ART-011","Darabi et al. (2026). Dairy intake and type 2 diabetes in Iranian older adults. Methods and Table 1."),
        ("ART-063","Ebrahimzade et al. (2022). Tetanus immunity in Birjand. J Birjand Univ Med Sci. 29(1), p. 73.")],1):
        para(f"[{i}] {aid}   {desc}",ltr=True,size=11)
        url="https://doi.org/"+articles[aid]["doi"]
        para(url,ltr=True,size=10,url=url)

    para(tr("[4] WHO. Integrated care for older people (ICOPE), 2nd ed. Framework for person-centred care.","[۴] سازمان جهانی بهداشت. راهنمای مراقبت یکپارچه سالمندان، ویرایش دوم. چارچوب مراقبت فردمحور."),url="https://www.who.int/publications/i/item/9789240103726")
    para(tr("[5] EHRC. Birjand evidence dashboard, Methods and study register, 26 December 2026.","[۵] مرکز تحقیقات سلامت سالمندان. روش‌شناسی و فهرست مطالعات بیرجند، ۲۶ دسامبر ۲۰۲۶."),url=site+"#g=methods")
    para(tr("[6] Finding review log (CSV)  •  F-0077, F-0078, F-0037, F-0301","[۶] گزارش بررسی تک‌تک یافته‌ها و دلایل اصلاح یا حذف آن‌ها"),url=site+"downloads/finding_review.csv")
    doc.save(out/("Birjand-"+tr("EN","FA")+".docx"))

if __name__ == "__main__":
    for persian in (True,False):
        build(persian)
