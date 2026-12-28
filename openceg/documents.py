"""Local imports of user-obtained official company records. No network requests.

A file is not an authenticated official record merely because it looks like one.
Only supported, unambiguous fields are returned. Personal identifiers are excluded.
"""
from __future__ import annotations
import datetime as dt, hashlib, io, re
from pypdf import PdfReader

MAX_PDF=12*1024*1024
REGISTRY_URL="https://cegportal.im.gov.hu/frontend/ceginformacio/ceg"
ACCOUNTS_URL="https://e-beszamolo.im.gov.hu/oldal/kezdolap/"
MONTHS={m:i for i,m in enumerate("január február március április május június július augusztus szeptember október november december".split(),1)}
DATE=r"(20\d{2})\.\s*([a-záéíóöőúüű]+)\s+(\d{1,2})\."
TAX=r"\d{8}-\d-\d{2}"
REG=r"\d{2}-\d{2}-\d{6,7}"
def to_date(m):
    return dt.date(int(m[0]),MONTHS[m[1].lower()],int(m[2]))
def pdf_pages(raw,layout):
    if not isinstance(raw,bytes) or len(raw)>MAX_PDF or not raw.startswith(b"%PDF"):raise ValueError("Legfeljebb 12 MiB méretű, olvasható PDF szükséges.")
    r=PdfReader(io.BytesIO(raw))
    if r.is_encrypted or not 1<=len(r.pages)<=150:raise ValueError("Titkosított vagy nem támogatott PDF.")
    return [p.extract_text(extraction_mode="layout") if layout else p.extract_text() for p in r.pages]
def identity_matches(tax,reg,expected_tax,expected_reg):
    if not re.fullmatch(TAX,tax) or (expected_tax and tax[:8]!=expected_tax[:8]):raise ValueError("A dokumentum adószáma nem egyezik a kiválasztott cégével.")
    if len(expected_tax)==13 and tax!=expected_tax and not (expected_reg and reg==expected_reg):raise ValueError("Az adószám teljes alakja eltér. Add meg az egyező cégjegyzékszámot a korábbi státuszú irat elfogadásához.")
    if expected_reg and reg!=expected_reg:raise ValueError("A dokumentum cégjegyzékszáma eltér a kiválasztott cégétől.")
def amount_on_page(page, pattern, required=True):
    header=[l.find("Tárgyévi adatok") for l in page.splitlines() if "Tárgyévi adatok" in l]
    if not header:raise ValueError("Nem azonosítható a tárgyévi oszlop.")
    candidates=[]
    for line in page.splitlines():
        if not re.match(r"^\s*\d{1,4}\.\s+",line):continue
        cols=re.split(r"\s{2,}",line.strip())
        # Sorszám, megnevezés, előző/korrekció (ha van), tárgyév.
        if len(cols)<3 or not re.fullmatch(pattern,cols[1],re.I):continue
        value=cols[-1].strip().replace("−","-").replace("\u00a0"," ").replace("\u202f"," ")
        if len(line.rstrip())<min(header) or not re.fullmatch(r"-?\d+(?: \d{3})*",value):
            raise ValueError("Hiányzó vagy nem egyértelmű tárgyévi érték: "+cols[1])
        candidates.append((int(value.replace(" ","")),line.strip()))
    if len(candidates)!=1:
        if not required and not candidates:return None
        raise ValueError("Nem egyértelmű tételsor: "+pattern)
    return candidates[0]
def account_pages(pages,tax,reg=""):
    statements={}
    for i,p in enumerate(pages,1):
        kind="balance" if re.search(r"(?m)^\s*MÉRLEGE[,\s]",p) else "income" if re.search(r"(?m)^\s*EREDMÉNYKIMUTATÁSA[,\s]",p) else None
        if not kind:continue
        taxm=re.search(r"Adószám(?:a)?:\s*("+TAX+")",p)
        regm=re.search(r"Nyilvántartási szám(?:a)?:\s*("+REG+")",p)
        period=re.search(DATE+r"\s*[-–]\s*"+DATE+r"\s*(?:időszakra)",p,re.I)
        currency=re.search(r"Pénznem:\s*([A-Z]{3})",p)
        unit=re.search(r"Pénzegység:\s*(ezer|millió|egy|forint|egység)\b",p,re.I)
        name=re.search(r"A cég elnevezése:\s*(.+?)\s{2,}Pénznem:",p)
        if not all([taxm,regm,period,currency,unit,name]):raise ValueError("Hiányzó beszámolóazonosító, időszak vagy mértékegység.")
        identity_matches(taxm[1],regm[1],tax,reg)
        if currency[1]!="HUF":raise ValueError("Nem HUF pénznem; külön devizaelemzés szükséges.")
        if re.search(r"konszolidált|összevont",p[:p.find("Sorszám") if "Sorszám" in p else 600],re.I):raise ValueError("Konszolidált beszámoló nem keverhető egyedi beszámolóval.")
        start=to_date(period.groups()[:3]);end=to_date(period.groups()[3:])
        if start!=dt.date(end.year,1,1) or end!=dt.date(end.year,12,31):raise ValueError("Eltérő üzleti év; a naptári éves trendelemzésbe nem importálható automatikusan.")
        multiplier={"ezer":1000,"millió":1000000,"egy":1,"forint":1,"egység":1}[unit[1].lower()]
        fields={"equity_huf":r"(?:[A-Z]\.\s*)?Saját tőke","assets_huf":r"(?:\d+\.\s*)?Eszközök(?:\s*\(aktívák\))?\s+összesen","liabilities_huf":r"(?:[A-Z]\.\s*)?Kötelezettségek","balance_profit_huf":r"(?:[IVX]+\.\s*)?Adózott eredmény"} if kind=="balance" else {"net_revenue_huf":r"(?:[IVX]+\.\s*)?Értékesítés nettó árbevétele","profit_huf":r"(?:[A-Z]\.\s*)?Adózott eredmény"}
        values={};evidence={}
        for field,pat in fields.items():
            a=amount_on_page(p,pat,required=False)
            if a:values[field]=a[0]*multiplier;evidence[field]={"page":i,"row":a[1]}
        record={"tax":taxm[1],"reg":regm[1],"name":name[1].strip(),"start":str(start),"end":str(end),"source_unit":unit[1],"values":values,"evidence":evidence}
        if kind in statements:
            existing=statements[kind]
            if any(existing[k]!=record[k] for k in ("tax","reg","name","start","end","source_unit")) or set(existing["values"])&set(values):
                raise ValueError("Eltérő vagy ismétlődő kimutatás; kézi ellenőrzés szükséges.")
            existing["values"].update(values);existing["evidence"].update(evidence)
        else:statements[kind]=record
    if set(statements)!={"balance","income"}:raise ValueError("A PDF-ben nem található egyértelmű mérleg és eredménykimutatás.")
    a,b=statements["balance"],statements["income"]
    if any(a[k]!=b[k] for k in ("tax","reg","name","start","end","source_unit")):raise ValueError("A két kimutatás azonosítói vagy mértékegysége eltérnek.")
    data={**a["values"],**b["values"]}
    if not {"equity_huf","balance_profit_huf","net_revenue_huf","profit_huf"}<=set(data):raise ValueError("Hiányzó tárgyévi mérleg- vagy eredménykimutatási tétel.")
    if data.pop("balance_profit_huf")!=data["profit_huf"]:raise ValueError("Az adózott eredmény eltér a két kimutatásban.")
    if data["net_revenue_huf"]<0:raise ValueError("Negatív árbevétel; kézi ellenőrzés szükséges.")
    return {"kind":"accounts","company":{"name":a["name"],"tax_id":a["tax"],"registration_number":a["reg"]},"year":int(a["end"][:4]),"period_start":a["start"],"period_end":a["end"],"source_unit":a["source_unit"],"scope":"Egyedi, naptári éves, HUF beszámoló; nem hitelesítés.",**data,"evidence":{**a["evidence"],**b["evidence"]},"source_url":ACCOUNTS_URL,"status":"importalt_dokumentum"}
def registry_text(text,tax,reg=""):
    if not re.search(r"Tárolt\s+Cégkivonat",text,re.I):raise ValueError("Tárolt cégkivonat PDF vagy annak szövege szükséges.")
    first=text[:12000]
    ids=re.findall(r"Cégjegyzékszám:\s*("+REG+")",first)
    if not ids:raise ValueError("Nincs cégjegyzékszám.")
    ownreg=ids[0]
    # Only the document's own section 21, never an owner's tax number.
    taxm=re.search(r"(?m)^\s*21/\d+\.\s*Adószám:\s*("+TAX+")",text)
    if not taxm:taxm=re.search(r"(?i)\badószám:\s*("+TAX+")\)\s*cég",first)
    if not taxm:raise ValueError("A cég saját adószáma nem azonosítható.")
    own=taxm[1];identity_matches(own,ownreg,tax,reg)
    date=re.search(DATE+r"\s*napján hatályos",first,re.I)
    def field(n):
        m=re.search(rf"(?m)^\s*{n}/\d+\.\s+([^\n]+)",first)
        return m[1].strip() if m else None
    capital=re.search(r"(?m)^\s*Összesen\s+([\d \u00a0]+)\s+(HUF|EUR|USD)\s*$",text)
    state=re.search(r"Adószám státusza:\s*([^\n]+)",text)
    name=field(2)
    if not name:raise ValueError("A hivatalos cégnév nem azonosítható.")
    result={"kind":"registry","company":{"name":name,"short_name":field(3),"tax_id":own,"registration_number":ownreg,"registered_office":field(5)},"as_of":str(to_date(date.groups())) if date else None,"tax_status":state[1].strip() if state else None,"source_url":REGISTRY_URL,"status":"importalt_dokumentum",
            "scope":"Felhasználó által beszerzett, tájékoztató tárolt cégkivonat. Nem élő cégállapot vagy hiteles cégkivonat; a magánszemélyek adatait nem emeljük át."}
    if capital: result["registered_capital"]={"amount":int(re.sub(r"\s","",capital[1])),"currency":capital[2]}
    # Identify only clearly organizational member entries with a membership date.
    members=[]
    lines=text.splitlines()
    for i,line in enumerate(lines):
        if not re.match(r"^\s*A tagsági jogviszony kezdete:",line):continue
        for prev in reversed(lines[max(0,i-6):i]):
            m=re.match(r"^\s*\d+/\d+\.\s+(.+)$",prev)
            if not m:continue
            n=m[1].strip()
            if re.search(r"(?:Kft\.?|Zrt\.?|Nyrt\.?|Bt\.?|Önkormányzat(?:a)?|Korlátolt Felelősségű Társaság|Részvénytársaság|Betéti Társaság)\s*$",n,re.I) and n not in members:members.append(n)
            break
    result["corporate_member_candidates"]=members
    return result
def import_pdf(raw,kind,tax,reg=""):
    if kind=="accounts":r=account_pages(pdf_pages(raw,True),tax,reg)
    elif kind=="registry":r=registry_text("\n".join(pdf_pages(raw,False)),tax,reg)
    else:raise ValueError("Ismeretlen dokumentumtípus.")
    return {**r,"tax_suffix_changed":bool(tax and len(tax)==13 and r["company"]["tax_id"]!=tax),"sha256":hashlib.sha256(raw).hexdigest(),"imported_at":dt.datetime.now(dt.timezone.utc).isoformat(),"verification":"local_user_supplied_pdf_not_authenticated"}
