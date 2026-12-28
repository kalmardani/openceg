#!/usr/bin/env python3
"""Read NAV's published quarterly XLS by exact corporate tax number.
Only matching rows are returned, not the complete list. No CAPTCHA or hidden API."""
from __future__ import annotations
import argparse, calendar, datetime as dt, hashlib, io, json, re, sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.request import Request
from .network import urlopen

sys.path.insert(0, str(Path(__file__).parent / "vendor"))
import xlrd
PAGE = "https://nav.gov.hu/kozadat/egyedi_kozzeteteli_lista/3.-nagy-osszegu-adohiannyal-erintett-adozok"
MAX = 10 * 1024 * 1024

def tax_root(value):
    if isinstance(value, float) and value.is_integer():
        value = str(int(value))
    s = re.sub(r"\s+", "", str(value)).strip()
    m = re.fullmatch(r"(\d{8})(?:-?\d-?\d{2})?", s)
    return m.group(1) if m else None

def download(url):
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in {"nav.gov.hu","www.nav.gov.hu"}:
        raise ValueError("Nem engedélyezett NAV-forrás")
    req = Request(url, headers={"User-Agent":"OpenCeg/0.1 public records reader"})
    with urlopen(req, timeout=25) as res:
        if urlparse(res.geturl()).hostname not in {"nav.gov.hu","www.nav.gov.hu"}:
            raise ValueError("Nem NAV-forrásra irányított át")
        out = res.read(MAX+1)
    if len(out) > MAX: raise ValueError("Túl nagy forrásfájl")
    return out

class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            h = dict(attrs).get("href","")
            if "nagy-osszegu-adohianyosok" in h and "/pfile/file" in h:
                self.links.append(urljoin(PAGE,h))

def source_date(sheet_name):
    m = re.search(r"(20\d{2})\s*\.\s*(IV|III|II|I)\s*\.", sheet_name, re.I)
    if not m: raise ValueError("Nem azonosítható a negyedév: "+sheet_name)
    month = {"I":3,"II":6,"III":9,"IV":12}[m[2].upper()]
    y=int(m[1]); return str(dt.date(y,month,calendar.monthrange(y,month)[1]))

def expected_quarter(today):
    # The preceding quarter must be published no later than 30 days after close.
    y=today.year
    ends=sorted((dt.date(year,m,calendar.monthrange(year,m)[1])
                 for year in (y-1,y) for m in (3,6,9,12)),reverse=True)
    return next(end for end in ends if end+dt.timedelta(days=30)<=today)

def inspect(raw, root):
    if not raw.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        raise ValueError("Nem valódi XLS, lehetséges hibaoldal")
    wb=xlrd.open_workbook(file_contents=raw)
    found=[]; rows=0; dates=set(); unmapped=0
    for sh in wb.sheets():
        if not sh.nrows: continue
        head=[str(x).strip().lower() for x in sh.row_values(0)]
        if "adószám" not in head or not any("adóhiány összege" in h for h in head):
            raise ValueError("Váratlan oszlopszerkezet")
        idx=head.index("adószám")
        name_idx=next((i for i,h in enumerate(head) if "név" in h),None)
        amt_idx=next(i for i,h in enumerate(head) if "adóhiány összege" in h)
        sanction_idx=next((i for i,h in enumerate(head) if "jogkövetkezmények összege" in h),None)
        dates.add(source_date(sh.name))
        for r in range(1,sh.nrows):
            row=sh.row_values(r)
            if not any(str(x).strip() for x in row): continue
            rows+=1
            ident=tax_root(row[idx])
            if ident is None:
                # Blank identifiers / personal entries may be legitimately present;
                # do not infer absence for a record with missing identifier.
                unmapped+=1
                continue
            if ident==root:
                found.append({"name":str(row[name_idx]) if name_idx is not None else None,
                              "tax_id":str(row[idx]),"assessed_tax_deficit_huf":row[amt_idx],
                              "assessed_consequences_huf":row[sanction_idx] if sanction_idx is not None else None,
                              "sheet":sh.name,"row":r+1})
    if rows==0 or len(dates)!=1: raise ValueError("Üres vagy kevert negyedéves munkafüzet")
    return {"status":"talalat" if found else "nincs_talalat" if unmapped==0 else "reszleges",
            "as_of":dates.pop(),"rows_checked":rows,"unmapped_rows":unmapped,"matches":found}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("tax_id")
    ap.add_argument("--file",type=Path,help="Korábban hivatalos NAV-oldalról letöltött fájl")
    ap.add_argument("--source-url",help="A --file hivatalos letöltési URL-je")
    a=ap.parse_args()
    root=tax_root(a.tax_id)
    if not root: ap.error("8-jegyű vállalati törzsszám vagy teljes adószám szükséges")
    result={"check":"nav_adohiany_negyedeves","tax_root":root,"source_page":PAGE,
            "checked_at":dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        if a.file:
            raw=a.file.read_bytes(); result["download_url"]=a.source_url or None
            if not a.source_url or urlparse(a.source_url).hostname not in {"nav.gov.hu","www.nav.gov.hu"}:
                raise ValueError("A helyi XLS hivatalos NAV-forrását meg kell adni")
        else:
            parser=Links(); parser.feed(download(PAGE).decode("utf-8",errors="replace"))
            links=list(dict.fromkeys(parser.links))
            if len(links)!=1: raise ValueError("Nem azonosítható egyértelműen az aktuális XLS-link")
            result["download_url"]=links[0]; raw=download(links[0])
        result["sha256"]=hashlib.sha256(raw).hexdigest()
        result.update(inspect(raw,root))
        if dt.date.fromisoformat(result["as_of"]) < expected_quarter(dt.date.today()):
            result["reason"]="A közzététel elavult a várható negyedévhez képest"
            result["status"]="reszleges"
        result["scope"]="Az adott negyedév közzétett nagy összegű adóhiány-listája, nem teljes NAV-tartozás vagy folyamatban lévő eljárás."
    except Exception as e:
        result.update(status="nem_ertekelheto",reason=str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 2 if result["status"]=="nem_ertekelheto" else 0
if __name__=="__main__": sys.exit(main())
