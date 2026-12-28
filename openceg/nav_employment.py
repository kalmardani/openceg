"""Official public employment compliance XLSX disclosures.

Only exact corporate tax-id matches are returned; personal tax identifiers and
addresses are excluded. Unknown/malformed identifiers prevent a blanket negative.
"""
import datetime as dt,hashlib,io,re,zipfile
from html.parser import HTMLParser
from urllib.parse import urljoin
from openpyxl import load_workbook
from .nav import download
PAGE="https://nav.gov.hu/adatbazisok/benemjelentett"
LINKS={
 "undeclared":"A_nem_rendezett_munkaugyi_kapcsolatokkal_rendelkezo_adozok_listaja",
 "unsettled":"Nem_rendezett_mu.kapcs.rend.adozok_regi_rend.szerinti"}
SCOPE={
 "undeclared":"NAV közzétett be nem jelentett foglalkoztatás listája, az adott közzététel időállapota. Nem automatikus cégminősítés.",
 "unsettled":"NAV közzétett rendezett munkaügyi kapcsolatok követelményének nem megfelelő adózók listája. Nem általános megfelelőségi igazolás."}
class Links(HTMLParser):
    def __init__(self,kind):super().__init__();self.kind=kind;self.links=[]
    def handle_starttag(self,t,a):
        href=dict(a).get("href","")
        if t=="a" and "/pfile/file" in href and LINKS[self.kind] in href:self.links.append(urljoin(PAGE,href))
def normalize(v):return re.sub(r"\s+"," ",str(v or "")).strip().casefold()
def safe_xlsx(raw):
    if not raw.startswith(b"PK") or len(raw)>10*1024*1024:raise ValueError("Nem támogatott NAV XLSX.")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist())>1000 or sum(i.file_size for i in z.infolist())>80*1024*1024:raise ValueError("Váratlanul nagy munkafüzet.")
    return load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False)
def inspect(raw,tax,kind):
    wb=safe_xlsx(raw)
    try:
        if len(wb.sheetnames)!=1:raise ValueError("Váratlan munkalapszám.")
        sh=wb.active
        label="BNAF" if kind=="undeclared" else "NRMK"
        if label not in sh.title or not re.search(r"20\d{2}\.\d{1,2}\.h\.",sh.title):raise ValueError("Nem azonosítható a listatípus és a közzétételi hónap.")
        rows=sh.iter_rows(values_only=True);h=next(rows)
        expected=["sorszám","adózó neve","székhely (lakcím)","adószám (adóazonosító jel)","jogsértést megállapító határozat kelte"]
        if [normalize(x) for x in h[:5]]!=expected or normalize(h[6])!="közzététel napja":raise ValueError("Váratlan fejléc.")
        seq=[];matches=[];missing=0;private=0;dates=[]
        for row in rows:
            if not any(v is not None for v in row):continue
            if not isinstance(row[0],int):raise ValueError("Érvénytelen sorazonosító.")
            seq.append(row[0])
            key=re.sub(r"\s","",str(row[3] or ""))
            date=row[6]
            if isinstance(date,(dt.date,dt.datetime)):dates.append(date.date() if isinstance(date,dt.datetime) else date)
            else:missing+=1
            if re.fullmatch(r"\d{10}",key):private+=1;continue
            if not re.fullmatch(r"\d{8}-\d-\d{2}",key):missing+=1;continue
            if key[:8]==tax[:8]:
                def dv(v):return str(v.date() if isinstance(v,dt.datetime) else v) if isinstance(v,(dt.date,dt.datetime)) else None
                matches.append({"tax_id":key,"row":row[0]+1,"decision_date":dv(row[4]),"final_date":dv(row[5]),"publication_date":dv(date)})
        if not seq or seq!=list(range(1,len(seq)+1)) or not dates:raise ValueError("A lista hiányos vagy üres.")
        as_of=max(dates)
        reason=None
        status="talalat" if matches else "nincs_talalat"
        if (dt.date.today()-as_of).days>45:
            status="reszleges";reason="A lista publikációs dátuma több mint 45 napos."
        elif missing and not matches:
            status="reszleges";reason="A listában nem értelmezhető azonosítók vagy dátumok is vannak."
        return {"status":status,"matches":matches,"rows_checked":len(seq),"personal_id_rows_excluded":private,"unmapped_items":missing,"as_of":str(as_of),"reason":reason}
    finally:wb.close()
def check(tax,kind):
    parser=Links(kind);parser.feed(download(PAGE).decode("utf8",errors="replace"))
    links=list(dict.fromkeys(parser.links))
    if len(links)!=1:raise ValueError("A NAV aktuális közzétételi fájlja nem azonosítható.")
    raw=download(links[0])
    return {**inspect(raw,tax,kind),"source_url":links[0],"source_page":PAGE,"scope":SCOPE[kind],"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"sha256":hashlib.sha256(raw).hexdigest()}
