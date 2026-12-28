#!/usr/bin/env python3
"""Public TED search API (EU Publications Office). Candidate notices, not contracts.
No login or API key. Use legal entity identifiers, never private data."""
import argparse, datetime as dt, json, re, sys
from urllib.request import Request
from .network import urlopen

API="https://api.ted.europa.eu/v3/notices/search"
DOCS="https://docs.ted.europa.eu/api/latest/search.html"
FIELDS=["publication-number","publication-date","winner-name","winner-identifier","buyer-name","buyer-identifier","notice-title"]
def query_body(name,tax_id,since,role):
    # The identifier field uses =; the name field supports ~ (text search).
    prefix="winner" if role=="winner" else "buyer"
    root=re.sub(r"\D","",tax_id)[:8]
    if not re.fullmatch(r"\d{8}",root):raise ValueError("Hibás törzsszám")
    safe=lambda s:s.replace("\\","\\\\").replace('"','\\"')
    terms=[f'{prefix}-identifier = "{root}"']
    # TED may store full tax identifiers, national or HU-prefixed forms.
    for value in [tax_id,"HU"+root]:
        if value!=root: terms.append(f'{prefix}-identifier = "{safe(value)}"')
    terms.append(f'{prefix}-name ~ "{safe(name)}"')
    return "("+" OR ".join(terms)+f") AND publication-date >= {since.replace('-','')}"
def strings(v):
    if isinstance(v,str): yield v
    elif isinstance(v,list):
        for x in v: yield from strings(x)
    elif isinstance(v,dict):
        for x in v.values(): yield from strings(x)

def summarize(raw,root,role,limit):
    if raw.get("timedOut") is not False or not isinstance(raw.get("notices"),list) or not isinstance(raw.get("totalNoticeCount"),int):
        raise ValueError("TED válasz hibás vagy időtúllépés")
    total=raw["totalNoticeCount"]; notices=raw["notices"]
    if total<0 or len(notices)>total or (total and not notices):
        raise ValueError("TED találatszám és találatok eltérnek")
    out=[]
    for n in notices:
        ids=list(strings(n.get(role+"-identifier")))
        exact=any(re.fullmatch(r"(?:HU)?"+root+r"(?:-?\d-?\d{2})?",x.strip(),re.I) for x in ids)
        number=n.get("publication-number")
        if not isinstance(number,str) or not re.fullmatch(r"\d+-\d{4}",number):
            raise ValueError("Nem értelmezhető publikációazonosító")
        out.append({"publication_number":number,"publication_date":n.get("publication-date"),
                    "tax_id_matches_notice":exact,
                    "winner_names":list(strings(n.get("winner-name"))),
                    "buyer_names":list(strings(n.get("buyer-name"))),
                    "title":list(strings(n.get("notice-title"))),
                    "source_url":"https://ted.europa.eu/hu/notice/"+number+"/html"})
    return {"status":"talalat_jelolt" if total else "nincs_talalat","total_notices":total,"returned_notices":len(out),
            "truncated":total>len(out),"notices":out,
            "scope":"TED közzétett hirdetmények, nem a teljes magyar közbeszerzés. Találat nem egyenlő nyertes szerződéssel; név és adószám azonosítás, szerep, rész, módosítás és szerződéses összeg ellenőrzendő."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("name");p.add_argument("tax_id")
    p.add_argument("--since",default=str(dt.date.today().replace(year=dt.date.today().year-3,month=1,day=1)))
    p.add_argument("--role",choices=["winner","buyer"],default="winner");p.add_argument("--limit",type=int,default=25)
    a=p.parse_args()
    root=re.sub(r"\D","",a.tax_id)[:8];limit=a.limit
    if not a.name.strip() or not re.fullmatch(r"\d{8}(?:-?\d-?\d{2})?",a.tax_id) or not 1<=limit<=50:
        p.error("Cégnév, adószám és 1–50 közötti limit szükséges")
    dt.date.fromisoformat(a.since)
    q=query_body(a.name,a.tax_id,a.since,a.role)
    result={"source_url":API,"documentation":DOCS,"checked_at":dt.datetime.now(dt.timezone.utc).isoformat(),
            "role":a.role,"since":a.since,"query":q}
    try:
        request=Request(API,data=json.dumps({"query":q,"fields":FIELDS,"page":1,"limit":limit,"paginationMode":"PAGE_NUMBER"}).encode(),
                        headers={"Content-Type":"application/json","Accept":"application/json"},method="POST")
        with urlopen(request,timeout=25) as response: raw=json.load(response)
        result.update(summarize(raw,root,a.role,limit))
    except Exception as e: result.update(status="nem_ertekelheto",reason=str(e))
    print(json.dumps(result,ensure_ascii=False,indent=2));return 2 if result["status"]=="nem_ertekelheto" else 0
if __name__=="__main__":sys.exit(main())
