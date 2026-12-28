"""Read the officially published corporate 180-day tax arrears PDF in memory."""
from __future__ import annotations
import datetime as dt, hashlib, io, re
from html.parser import HTMLParser
from urllib.parse import urljoin
from pypdf import PdfReader
from .nav import download, expected_quarter
PAGE="https://nav.gov.hu/adatbazisok/adoslista/hiany_hatralek_1201188187115/adotartozasrendelkezoadozoknem/nemmagan180"
MONTHS={m:i for i,m in enumerate("JANUÁR FEBRUÁR MÁRCIUS ÁPRILIS MÁJUS JÚNIUS JÚLIUS AUGUSZTUS SZEPTEMBER OKTÓBER NOVEMBER DECEMBER".split(),1)}
class Links(HTMLParser):
    def __init__(self): super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        h=dict(attrs).get("href","")
        if tag=="a" and "/pfile/file" in h and "180_napon_keresztul_adohatralekos_nem_maganszemelyek" in h:
            self.links.append(urljoin(PAGE,h))
def parse_pages(pages,root):
    if not pages: raise ValueError("Üres PDF")
    title=pages[0].upper()
    if "180 NAPON" not in title or "100 MILLIÓ" not in title or "NEM MAGÁNSZEMÉLY" not in title or "ADÓSZÁM" not in title:
        raise ValueError("Váratlan NAV PDF fejléc")
    date=re.search(r"(20\d{2})\.\s*([A-ZÁÉÍÓÖŐÚÜŰ]+)\s+(\d{1,2})-I ÁLLAPOT",title)
    if not date or date[2] not in MONTHS: raise ValueError("A lista dátuma nem értelmezhető")
    as_of=dt.date(int(date[1]),MONTHS[date[2]],int(date[3]))
    seq=[];matches=[];unmapped=0
    for i,page in enumerate(pages,1):
        if not page.strip(): raise ValueError("Nem olvasható PDF-oldal")
        for line in page.splitlines():
            tail=re.search(r"\s{2,}(\d{8})\s*$",line)
            row=re.match(r"^\s*(\d+)\s+.+?\s{2,}(\d{8})\s*$",line)
            if tail and not row: unmapped+=1
            if not row: continue
            n=int(row[1]);seq.append(n)
            if row[2]==root:matches.append({"tax_id":root,"page":i,"row":n})
    if not seq or seq!=list(range(1,len(seq)+1)) or unmapped:
        raise ValueError("Hiányos vagy megváltozott PDF-táblázat; kézi ellenőrzés szükséges.")
    status="talalat" if matches else "nincs_talalat"
    reason=None
    if as_of < expected_quarter(dt.date.today()):
        status="reszleges";reason="Elavult negyedéves adat."
    return {"status":status,"as_of":str(as_of),"matches":matches,"rows_checked":len(seq),"reason":reason}
def check(tax):
    p=Links();p.feed(download(PAGE).decode("utf-8",errors="replace"))
    links=list(dict.fromkeys(p.links))
    if len(links)!=1:raise ValueError("A NAV aktuális PDF-je nem azonosítható.")
    raw=download(links[0])
    if not raw.startswith(b"%PDF"):raise ValueError("Nem PDF válasz.")
    pdf=PdfReader(io.BytesIO(raw))
    if not 1<=len(pdf.pages)<=250:raise ValueError("Váratlan PDF-oldalszám.")
    result=parse_pages([x.extract_text(extraction_mode="layout") for x in pdf.pages],tax[:8])
    return {**result,"source_url":links[0],"source_page":PAGE,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),"sha256":hashlib.sha256(raw).hexdigest(),"scope":"180 napon keresztüli, 100 millió Ft-ot meghaladó adótartozás nem magánszemélyeknél az adott negyedévben. A nulla találat nem igazolja a köztartozásmentességet."}
