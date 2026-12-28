"use strict";
const $=id=>document.getElementById(id);
const labels={nem_konfiguralt:"Opcionális · nincs beállítva",igazolt:"Azonosított adat",talalat:"Találat",talalat_jelolt:"Találatjelöltek",nincs_talalat:"Nincs találat a forrásban",reszleges:"Részleges",nem_ertekelheto:"Nem ellenőrzött"};
const names={cordis:"CORDIS · EU kutatási támogatások",nav_employment:"NAV · Be nem jelentett foglalkoztatás",nav_labour:"NAV · Munkaügyi kapcsolatok",nav_taxpayer:"NAV · Belföldi adózó (opcionális API)",vies:"VIES · Közösségi adószám",nav:"NAV · Nagy adóhiány",nav_debt:"NAV · Tartós adótartozás",ted:"TED · Közbeszerzések",gleif:"GLEIF · LEI-azonosítás"};
let report=null;let initialCompany=null;
function el(tag,text,cls){const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x}
function add(parent,tag,text,cls){const x=el(tag,text,cls);parent.append(x);return x}
function url(value){try{const u=new URL(value);return u.protocol==="https:"?u.href:null}catch{return null}}
function link(p,title,href){if(!url(href))return;const a=add(p,"a",title,"resultlink");a.href=url(href);a.target="_blank";a.rel="noopener noreferrer";}
function note(msg,error=false){$("notice").textContent=msg;$("notice").className=error?"error":""}
function badge(p,status){return add(p,"span",labels[status]||status,"badge "+(["talalat","talalat_jelolt","reszleges"].includes(status)?"warn":status==="igazolt"?"ok":status==="nem_ertekelheto"?"bad":""))}
function metric(p,value,title){const m=add(p,"div",undefined,"metric");add(m,"strong",String(value));add(m,"span",title)}
async function request(path,params){const r=await fetch(path,params);const d=await r.json();if(!r.ok)throw Error(d.error||"Sikertelen lekérdezés");return d}
function busy(on){$("run").disabled=on;$("find").disabled=on;$("demo").disabled=on}
$("check").addEventListener("submit",async e=>{
 e.preventDefault();busy(true);$("candidates").replaceChildren();note("Nyilvános források és a beállított opcionális NAV API ellenőrzése…");
 try{if(documentImports.some(x=>!matchingDoc(x,{tax_id:$("tax").value.trim(),registration_number:$("reg").value.trim()})))throw Error("A betöltött iratok másik céghez tartoznak. Távolítsd el őket.");const d=await request("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:$("name").value,tax_id:$("tax").value,registration_number:$("reg").value})});render(d);applyDocuments();note("Jelentés elkészült. Az elérhetetlen vagy hiányos források külön jelölve.")}
 catch(e){note(e.message,true)}finally{busy(false)}
});
$("find").onclick=async()=>{
 const q=$("name").value.trim();if(q.length<2){note("Adj meg legalább két karaktert.",true);return}
 busy(true);note("Keresés a GLEIF nyilvános LEI-adatbázisában…");$("candidates").replaceChildren();
 try{const d=await request("/api/search?name="+encodeURIComponent(q));note(d.entries.length+" jelölt. A LEI-adatbázis nem teljes magyar cégjegyzék.");
 for(const candidate of d.entries){const r=add($("candidates"),"div",undefined,"candidate");const l=add(r,"div");add(l,"strong",candidate.name);add(l,"p",[candidate.registration_number,candidate.lei,candidate.lei_status].filter(Boolean).join(" · "),"small");link(l,"GLEIF rekord",candidate.source_url);const b=add(r,"button","Kiválasztás","secondary");b.onclick=()=>{$("name").value=candidate.name;$("reg").value=candidate.registration_number||"";$("candidates").replaceChildren();note("A név és cégjegyzékszám betöltve. Add meg a cég adószámát.");$("tax").focus()}}
 }catch(e){note(e.message,true)}finally{busy(false)}
};
function render(d){
 report=d;initialCompany={...d.company};$("report").hidden=false;$("company").textContent=d.company.name;$("meta").textContent=[d.company.tax_id,d.company.registration_number,d.demo?"FIKTÍV MINTA":new Date(d.checked_at).toLocaleString("hu-HU"),"Azonosítás: megadott adatok"].filter(Boolean).join(" · ");
 $("disclaimer").textContent=d.disclaimer;$("overview").replaceChildren();$("checks").replaceChildren();
 const vals=Object.values(d.checks).filter(v=>v.status!=="nem_konfiguralt");
 metric($("overview"),vals.filter(v=>v.status!=="nem_ertekelheto").length+"/"+vals.length,"Elérhető automatikus forrás");
 metric($("overview"),vals.filter(v=>["reszleges","nem_ertekelheto"].includes(v.status)).length,"Hiányos vagy nem elérhető automatikus forrás");
 metric($("overview"),d.manual_checks.length,"Kézi hatósági ellenőrzés");
 for(const [key,c] of Object.entries(d.checks)){
  const p=add($("checks"),"article",undefined,"checkcard");badge(p,c.status);add(p,"h3",names[key]||key);
  if(c.reason)add(p,"p",c.reason,"error");
  if(c.as_of)add(p,"p","Adatállapot: "+c.as_of);
  if(c.valid_domestic_tax!==undefined)add(p,"p",c.tax_root+" · "+(c.valid_domestic_tax?"Érvényes belföldi adószám":"Nem igazolt érvényes belföldi adószám"));
  if(c.official_name)add(p,"p","NAV szerinti név: "+c.official_name);
  if(c.full_tax_id)add(p,"p","NAV szerinti adószám: "+c.full_tax_id);
  if(c.registered_office)add(p,"p","NAV szerinti cím: "+c.registered_office);
  if(c.valid_eu_vat!==undefined)add(p,"p",c.vat_number+" · "+(c.valid_eu_vat?"Érvényes közösségi adószám":"Nem szerepel érvényesként a VIES-ben"));
  if(c.rows_checked!==undefined)add(p,"p",c.rows_checked+" rekord átvizsgálva · "+(c.matches||[]).length+" egyezés.");
  if(key==="cordis"&&c.total_matches!==undefined)add(p,"p",c.total_matches+" részvételi rekord; megjelenítve: "+(c.matches||[]).length+(c.truncated?" (részlista)":""));
  if(key==="cordis")for(const dataset of c.datasets||[])add(p,"p",dataset.program+" · "+dataset.as_of+" · "+dataset.rows+" magyar részvételi rekord","small");
  if(key==="cordis")for(const m of c.matches||[]){const r=add(p,"div",undefined,"item");add(r,"strong",m.acronym+" · "+m.title);add(r,"p",m.official_name+" · "+m.match_type+" · "+m.role);add(r,"p","EU-hozzájárulás (részvételi adat, EUR): "+(m.net_ec_contribution_eur??m.ec_contribution_eur??"nincs adat"));link(r,"CORDIS projekt ↗",m.source_url)}
  if(key!=="cordis")for(const m of c.matches||[]){const r=add(p,"div",undefined,"item");add(r,"strong",m.name||"Adószám-egyezés");add(r,"p",m.assessed_tax_deficit_huf!==undefined?"Megállapított adóhiány: "+String(m.assessed_tax_deficit_huf)+" Ft":m.publication_date?"Adószám-egyezés · közzététel: "+m.publication_date+" · "+m.row+". Excel-sor":"Adószám-egyezés a "+m.page+". oldalon, "+m.row+". sorban.")}
  if(c.total_notices!==undefined)add(p,"p",c.total_notices+" hirdetményjelölt; megjelenítve: "+c.returned_notices+(c.truncated?" (nem teljes lista)":""));
  for(const n of c.notices||[]){const r=add(p,"div",undefined,"item");add(r,"strong",n.publication_number+(n.tax_id_matches_notice?" · azonosító szerepel":" · névjelölt"));add(r,"p",(n.title||[]).join(" / ").slice(0,220));link(r,"Hirdetmény ↗",n.source_url)}
  for(const n of c.entries||[]){const r=add(p,"div",undefined,"item");add(r,"strong",n.name);add(r,"p",[n.registration_number,n.lei_status].filter(Boolean).join(" · "));link(r,"LEI rekord ↗",n.source_url)}
  if(c.selected)add(p,"p","Cégnév és cégjegyzékszám egyezik a LEI-rekorddal.");
  if(c.scope)add(p,"p",c.scope,"small");
  link(p,"Hivatalos forrás ↗",c.source_url);if(c.source_page)link(p,"Közzétételi oldal ↗",c.source_page);
  if(c.checked_at)add(p,"p","Lekérdezés: "+new Date(c.checked_at).toLocaleString("hu-HU"),"small");
  const details=add(p,"details");add(details,"summary","Bizonyíték / nyers kivonat");add(details,"pre",JSON.stringify(c,null,2))
 }
 $("fin").tBodies[0].replaceChildren();$("rel").tBodies[0].replaceChildren();$("financial").replaceChildren();addFinance();addFinance();addFinance();
 $("manual").replaceChildren();for(const check of d.manual_checks){const row=add($("manual"),"div",undefined,"manualrow");row.dataset.id=check.id;
 const first=add(row,"div");add(first,"strong",check.label);link(first,"Megnyitás ↗",check.source_url);
 const sel=add(row,"select");sel.setAttribute("aria-label",check.label+" állapota");for(const [v,t] of [["nem_ertekelheto","Nincs ellenőrizve"],["talalat","Találat"],["nincs_talalat","Nincs találat"],["reszleges","Részleges"],["igazolt","Adat megerősítve"],["importalt_dokumentum","PDF importálva (nem hitelesítve)"]]){const o=add(sel,"option",t);o.value=v}
 const inp=add(row,"input");inp.placeholder="Bizonyíték / dátum / hivatkozás";inp.setAttribute("aria-label",check.label+" bizonyítéka")
 }
 drawNetwork();
 $("report").scrollIntoView({behavior:"smooth"})
}
function cell(row,type,placeholder,label){const td=add(row,"td"),i=add(td,"input");i.type=type;i.placeholder=placeholder;i.setAttribute("aria-label",label);return i}
function removeBtn(row){const b=add(add(row,"td"),"button","×","remove");b.setAttribute("aria-label","Sor törlése");b.onclick=()=>{row.remove();drawNetwork();$("financial").replaceChildren()}}
function addFinance(){const row=add($("fin").tBodies[0],"tr");cell(row,"number","2025","Év");cell(row,"number","120000000","Nettó árbevétel");cell(row,"number","12000000","Adózott eredmény");cell(row,"number","50000000","Saját tőke");cell(row,"url","https://…","Beszámoló forrása");removeBtn(row)}
function addRelation(){const row=add($("rel").tBodies[0],"tr");cell(row,"text","Cég neve","Kapcsolt cég");const s=add(add(row,"td"),"select");s.setAttribute("aria-label","Kapcsolat típusa");for(const label of ["Tulajdonos","Leányvállalat","Közvetlen anyavállalat","Egyéb igazolt kapcsolat"])add(s,"option",label);cell(row,"url","https://…","Kapcsolat forrása");removeBtn(row);row.addEventListener("input",drawNetwork)}
$("addyear").onclick=addFinance;$("addrel").onclick=addRelation;
function financialRows(){const rows=[];for(const row of $("fin").tBodies[0].rows){const v=[...row.querySelectorAll("input")].map(x=>x.value.trim());if(v.every(x=>!x))continue;
 const [year,rev,profit,equity,source]=v;
 if(!/^\d{4}$/.test(year)||Number(year)<1900||Number(year)>new Date().getFullYear()||!rev||!profit||!equity||!url(source))throw Error("Minden kitöltött évhez érvényes évszám, három összeg (0 is lehet) és HTTPS-forrás szükséges.");
 const values=[rev,profit,equity].map(Number);if(values.some(x=>!Number.isSafeInteger(x))||values[0]<0)throw Error("Egész forintösszegeket adj meg, az árbevétel nem lehet negatív.");
 const doc=documentImports.find(x=>x.sha256===row.dataset.importHash&&x.year===Number(year)&&x.net_revenue_huf===values[0]&&x.profit_huf===values[1]&&x.equity_huf===values[2]&&x.source_url===url(source));
 rows.push(doc?{year:doc.year,net_revenue_huf:doc.net_revenue_huf,profit_huf:doc.profit_huf,equity_huf:doc.equity_huf,assets_huf:doc.assets_huf,liabilities_huf:doc.liabilities_huf,source_url:doc.source_url,status:"importalt_dokumentum",sha256:doc.sha256,evidence:doc.evidence,period_start:doc.period_start,period_end:doc.period_end}:{year:Number(year),net_revenue_huf:values[0],profit_huf:values[1],equity_huf:values[2],source_url:url(source),status:"user_supplied"});
 }
 if(new Set(rows.map(x=>x.year)).size!==rows.length)throw Error("Egy év csak egyszer szerepelhet.");
 return rows.sort((a,b)=>a.year-b.year)}
const huf=n=>new Intl.NumberFormat("hu-HU").format(n)+" Ft";
function calculate(){const p=$("financial");p.replaceChildren();const rows=financialRows();if(!rows.length)return rows;
 const latest=rows[rows.length-1],prev=rows[rows.length-2];const m=add(p,"div",undefined,"trend");metric(m,huf(latest.net_revenue_huf),"Legutóbbi árbevétel");metric(m,huf(latest.profit_huf),"Legutóbbi adózott eredmény");
 metric(m,latest.net_revenue_huf>0?(100*latest.profit_huf/latest.net_revenue_huf).toFixed(1)+"%":"—","Nyereséghányad");
 if(prev&&prev.year===latest.year-1&&prev.net_revenue_huf>0)add(p,"p","Éves árbevétel-változás: "+(100*(latest.net_revenue_huf-prev.net_revenue_huf)/prev.net_revenue_huf).toFixed(1)+"%");
 if(latest.equity_huf<0)add(p,"p","Figyelem: negatív saját tőke a megadott adatok szerint.","error");
 if(rows.filter(x=>x.profit_huf<0).length)add(p,"p","Veszteséges évek: "+rows.filter(x=>x.profit_huf<0).map(x=>x.year).join(", "),"error");
 const max=Math.max(1,...rows.map(x=>x.net_revenue_huf));add(p,"h3","Árbevétel alakulása");for(const y of rows){const r=add(p,"div",undefined,"barrow");add(r,"span",y.year);const v=add(r,"div");const b=add(v,"progress");b.max=max;b.value=y.net_revenue_huf;b.setAttribute("aria-label",huf(y.net_revenue_huf));add(v,"span",huf(y.net_revenue_huf)+" · eredmény: "+huf(y.profit_huf),"small")}
 return rows
}
$("calc").onclick=()=>{try{calculate()}catch(e){add($("financial"),"p",e.message,"error")}};
function relations(strict=false){const out=[];for(const row of $("rel").tBodies[0].rows){const [name,source]=[...row.querySelectorAll("input")].map(e=>e.value.trim());if(!name&&!source)continue;if(!name||!url(source)){if(strict)throw Error("A kapcsolt szervezet neve és HTTPS-forrása kötelező.");continue}out.push({name,kind:row.querySelector("select").value,source_url:url(source),status:"user_supplied"})}return out}
function drawNetwork(){const p=$("network");p.replaceChildren();if(!report)return;add(p,"div",report.company.name,"node");for(const r of report.checks.gleif?.relationships||[]){const n=r.entity?.name||r.exception||"Nem ellenőrizhető";const x=add(p,"div",undefined,"item");add(x,"span","↳ "+(r.role==="direct-parent"?"Közvetlen":"Végső")+" konszolidáló anyavállalat: "+n);link(x,"GLEIF forrás",r.source_url)}
 for(const doc of documentImports.filter(x=>x.kind==="registry"&&matchingDoc(x,report.company))){for(const n of doc.corporate_member_candidates||[]){const x=add(p,"div",undefined,"item");add(x,"span","↳ Jogi személy tagjelölt a kivonatból: "+n);link(x,"Cégjegyzék",doc.source_url)}}
 for(const r of relations()){const x=add(p,"div",undefined,"item");add(x,"span","↳ "+r.kind+": "+r.name+" (felhasználói adat)");link(x,"Forrás",r.source_url)}}
function completeReport(){const financials=calculate();const manual_checks=report.manual_checks.map(c=>{const row=[...$("manual").children].find(x=>x.dataset.id===c.id);const status=row.querySelector("select").value,evidence=row.querySelector("input").value.trim();if(status!=="nem_ertekelheto"&&!evidence)throw Error(c.label+": jelölj meg bizonyítékot!");return {...c,status,evidence,verification:"user_supplied",recorded_at:new Date().toISOString()}});return {...report,financials,corporate_relationships:relations(true),manual_checks,official_document_imports:documentImports.filter(x=>matchingDoc(x,report.company))}}
$("download").onclick=()=>{try{const data=completeReport();const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json;charset=utf-8"}));const a=el("a");a.href=u;a.download="OpenCeg-"+(data.demo?"DEMO":data.company.tax_id.slice(0,8))+".json";a.click();setTimeout(()=>URL.revokeObjectURL(u),500)}catch(e){alert(e.message)}};
$("print").onclick=()=>{try{completeReport();window.print()}catch(e){alert(e.message)}};
$("demo").onclick=()=>{
if(documentImports.length){note("A fiktív példához előbb távolítsd el az importált iratokat.",true);return}
const checked_at=new Date().toISOString();render({schema_version:1,demo:true,company:{name:"Fiktív Minta Kft.",tax_id:"DEMO",registration_number:"",identity_status:"fictional"},checked_at,checks:{cordis:{status:"nem_konfiguralt",reason:"Fiktív példa."},nav_employment:{status:"nem_ertekelheto",reason:"Fiktív példa."},nav_labour:{status:"nem_ertekelheto",reason:"Fiktív példa."},nav_taxpayer:{status:"nem_konfiguralt",reason:"Opcionális NAV technikai fiók nincs megadva."},vies:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},nav:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},nav_debt:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},ted:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},gleif:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."}},manual_checks:[{id:"registry",label:"Cégjegyzék",source_url:"https://www.e-cegjegyzek.hu/",status:"nem_ertekelheto"},{id:"accounts",label:"Beszámoló",source_url:"https://e-beszamolo.im.gov.hu/",status:"nem_ertekelheto"}],disclaimer:"Kizárólag fiktív bemutató, nem egy valós társaság adatai."});
const demo=[[2023,95000000,-4000000,15000000],[2024,108000000,2000000,17000000],[2025,131000000,7000000,24000000]];
[...$("fin").tBodies[0].rows].forEach((r,i)=>[...r.querySelectorAll("input")].forEach((x,j)=>x.value=j===4?"https://example.com/fictional":demo[i][j]));calculate();note("Fiktív minta: nincs külső lekérdezés, a pénzügyek kitaláltak.")
};

// User-initiated official document capture: bytes stay on the loopback server.
let documentImports=[];
const importStatus=(text,error=false)=>{$("importnotice").textContent=text;$("importnotice").className=error?"error":""};
function registryLink(){
 const reg=$("reg").value.trim();
 $("registrylink").href=/^\d{2}-\d{2}-\d{6,7}$/.test(reg)?"https://cegportal.im.gov.hu/frontend/ceginformacio/ceg/"+reg.replaceAll("-",""):"https://cegportal.im.gov.hu/frontend/ceginformacio/ceg";
}
$("reg").addEventListener("input",registryLink);
for(const [button,field] of [["copytax","tax"],["copyreg","reg"]]){
 $(button).onclick=async()=>{const v=$(field).value.trim();if(!v){importStatus("Előbb add meg az azonosítót.",true);return}try{await navigator.clipboard.writeText(field==="tax"?v.slice(0,8):v);importStatus("Az azonosító a vágólapon van.")}catch{importStatus("Másold ki a mezőből az azonosítót.",true)}}
}
function fileBase64(file){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(String(r.result).split(",")[1]);r.onerror=()=>reject(Error("Nem sikerült beolvasni a fájlt."));r.readAsDataURL(file)})}
function matchingDoc(d,company){
 return d.company.tax_id.slice(0,8)===company.tax_id.slice(0,8)&&(!company.registration_number||d.company.registration_number===company.registration_number)
}
function showImports(){
 const p=$("imported");p.replaceChildren();
 for(const d of documentImports){
  const card=add(p,"div",undefined,"imported-card");add(card,"strong",(d.kind==="accounts"?d.year+" · Éves beszámoló":"Tárolt cégkivonat · "+(d.as_of||"dátum ismeretlen"))+" · "+d.company.name);add(card,"p",d.company.tax_id+" / "+d.company.registration_number,"small");
  if(d.kind==="accounts"){add(card,"p","Nettó árbevétel: "+huf(d.net_revenue_huf)+" · adózott eredmény: "+huf(d.profit_huf)+" · saját tőke: "+huf(d.equity_huf));if(d.assets_huf!==undefined)add(card,"p","Eszközök összesen: "+huf(d.assets_huf)+(d.liabilities_huf!==undefined?" · kötelezettségek: "+huf(d.liabilities_huf):""))}
  else{add(card,"p","Székhely: "+(d.company.registered_office||"nincs kiolvasva"));if(d.registered_capital)add(card,"p","Jegyzett tőke: "+new Intl.NumberFormat("hu-HU").format(d.registered_capital.amount)+" "+d.registered_capital.currency);if(d.tax_status)add(card,"p","A kivonatban szereplő adószámstátusz: "+d.tax_status);if(d.corporate_member_candidates?.length)add(card,"p","Jogi személy tagok jelöltjei: "+d.corporate_member_candidates.join(", "))}
  if(d.tax_suffix_changed)add(card,"p","Az adószám végződése eltér a jelenlegi megadott adószámtól; a cégjegyzékszám egyezik.","error")
  add(card,"p","Felhasználói PDF-import, nem hitelesítve. SHA-256: "+d.sha256.slice(0,16)+"…","small");
  const b=add(card,"button","Import eltávolítása","secondary");b.onclick=()=>{documentImports=documentImports.filter(x=>x.sha256!==d.sha256);for(const r of [...$("fin").tBodies[0].rows])if(r.dataset.importHash===d.sha256)r.remove();showImports();applyDocuments();drawNetwork();try{calculate()}catch{}};
 }
}
function applyDocuments(){
 if(!report||report.demo)return;
 for(const d of documentImports.filter(x=>matchingDoc(x,report.company))){
  if(d.kind!=="accounts")continue;
  const occupied=[...$("fin").tBodies[0].rows].find(r=>r.querySelector("input")?.value===String(d.year));
  if(occupied&&occupied.dataset.importHash!==d.sha256)continue;
  if(occupied)continue;
  let row=[...$("fin").tBodies[0].rows].find(r=>[...r.querySelectorAll("input")].every(x=>!x.value));
  if(!row){addFinance();row=$("fin").tBodies[0].lastElementChild}
  [...row.querySelectorAll("input")].forEach((x,i)=>x.value=[d.year,d.net_revenue_huf,d.profit_huf,d.equity_huf,d.source_url][i]);row.dataset.importHash=d.sha256;
 }
 const matched=documentImports.filter(x=>matchingDoc(x,initialCompany||report.company));
 const registry=matched.find(x=>x.kind==="registry");
 if(registry){
  $("company").textContent=registry.company.name;report.company={...initialCompany,name:registry.company.name,registration_number:registry.company.registration_number,identity_status:"user_supplied_registry_pdf",registered_office:registry.company.registered_office};$("meta").textContent=[registry.company.tax_id,registry.company.registration_number,"Kivonat adatállapota: "+(registry.as_of||"ismeretlen"),"Felhasználó által importált PDF"].join(" · ");
 }else{
  report.company={...initialCompany};$("company").textContent=report.company.name;
  $("meta").textContent=[report.company.tax_id,report.company.registration_number,new Date(report.checked_at).toLocaleString("hu-HU"),"Azonosítás: megadott adatok"].filter(Boolean).join(" · ");
 }
 for(const kind of ["registry","accounts"]){
  const row=[...$("manual").children].find(x=>x.dataset.id===kind);if(!row)continue;
  const docs=matched.filter(x=>x.kind===kind),sel=row.querySelector("select"),inp=row.querySelector("input");
  if(docs.length&&(["nem_ertekelheto","importalt_dokumentum"].includes(sel.value))){sel.value="importalt_dokumentum";inp.value=docs.map(d=>(d.year||d.as_of||"dátum nélkül")+" PDF SHA-256 "+d.sha256.slice(0,16)).join("; ");}
  else if(!docs.length&&sel.value==="importalt_dokumentum"){sel.value="nem_ertekelheto";inp.value="";}
 }
 drawNetwork();try{calculate()}catch{}
}
$("importform").addEventListener("submit",async e=>{
 e.preventDefault();const f=$("pdf").files[0];if(!f||f.size>12*1024*1024){importStatus("Legfeljebb 12 MiB-os PDF szükséges.",true);return}
 if(report?.demo){importStatus("Éles dokumentumhoz előbb indíts új valós átvilágítást, vagy frissítsd az oldalt.",true);return}
 $("importbtn").disabled=true;importStatus("PDF helyi feldolgozása…");
 try{
 const expected=report?.company||{tax_id:$("tax").value.trim(),registration_number:$("reg").value.trim()};
 const d=await request("/api/import",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({kind:$("doctype").value,pdf:await fileBase64(f),tax_id:expected.tax_id||"",registration_number:expected.registration_number||""})});
 if(documentImports.some(x=>!matchingDoc(d,x.company)))throw Error("Másik cég dokumentumai vannak betöltve. Távolítsd el őket vagy indíts új munkamenetet.");
 const old=documentImports.find(x=>x.kind===d.kind&&(d.kind==="registry"||x.year===d.year));
 if(old&&old.sha256!==d.sha256){throw Error("Már van ilyen típusú vagy évű import. Ellenőrizd, melyik kiadás a helyes, és távolítsd el a korábbit.");}
 if(!old)documentImports.push(d);
 if(!report){$("name").value=d.company.name;$("tax").value=d.company.tax_id;$("reg").value=d.company.registration_number;registryLink()}
 showImports();applyDocuments();$("pdf").value="";importStatus(report?"A PDF feldolgozva. Az importált mezők és forrásbizonyítékok a jelentésben szerepelnek.":"A PDF feldolgozva. A cégazonosítók kitöltve; indíthatod az átvilágítást.");
 }catch(e){importStatus(e.message,true)}finally{$("importbtn").disabled=false}
});

// Local portfolio: snapshots never leave the computer.
let savedSnapshots=[];
let chosenSnapshots=new Set();
function portfolioNote(text,error=false){const n=el("p",text,error?"error":"small");$("portfolioitems").prepend(n)}
async function loadPortfolio(){
 try{const d=await request("/api/portfolio");savedSnapshots=d.snapshots||[];renderPortfolio()}
 catch(e){$("portfolioitems").replaceChildren(el("p",e.message,"error"))}
}
function renderPortfolio(){
 const p=$("portfolioitems");p.replaceChildren();const query=$("portfolioquery").value.toLocaleLowerCase("hu-HU").trim();
 const visible=savedSnapshots.filter(x=>!query||(x.name+" "+x.tax_root).toLocaleLowerCase("hu-HU").includes(query));
 if(!visible.length){add(p,"p",savedSnapshots.length?"Nincs egyező mentett jelentés.":"Még nincs mentett cégjelentés.","small");return}
 const grouped=new Map();
 for(const s of visible){if(!grouped.has(s.tax_root))grouped.set(s.tax_root,[]);grouped.get(s.tax_root).push(s)}
 const list=add(p,"div",undefined,"portfolio-list");
 for(const [root,records] of grouped){
  const row=add(list,"div",undefined,"portfolio-row"),l=add(row,"div");
  add(l,"strong",records[0].name);add(l,"p",root+" · "+records.length+" mentett állapot · legutóbb "+new Date(records[0].saved_at).toLocaleString("hu-HU"),"small");
  const buttons=add(row,"div");const load=add(buttons,"button","Megnyitás","secondary");load.onclick=()=>openSnapshot(records[0].id);
  const details=add(l,"details");add(details,"summary","Mentési előzmények");
  for(const r of records){const item=add(details,"div",undefined,"portfolio-select");const check=add(item,"input");check.type="checkbox";check.checked=chosenSnapshots.has(r.id);check.setAttribute("aria-label","Összehasonlítás: "+new Date(r.saved_at).toLocaleString("hu-HU"));check.onchange=()=>{if(check.checked){if(chosenSnapshots.size===2){check.checked=false;portfolioNote("Egyszerre pontosan két jelentés hasonlítható össze.",true);return}chosenSnapshots.add(r.id)}else chosenSnapshots.delete(r.id);renderCompareButton()};add(item,"span",new Date(r.checked_at).toLocaleString("hu-HU"),"small");const b=add(item,"button","Megnyitás","textbtn");b.onclick=()=>openSnapshot(r.id)}
 }
 renderCompareButton()
}
function renderCompareButton(){
 const old=$("portfoliocompare");old.replaceChildren();if(!chosenSnapshots.size)return;
 const b=add(old,"button","Kiválasztott két állapot összevetése","secondary");b.disabled=chosenSnapshots.size!==2;b.onclick=compareSelected;
 const reset=add(old,"button","Kijelölés törlése","textbtn");reset.onclick=()=>{chosenSnapshots.clear();renderPortfolio()}
}
const changeLabels={status:"Forrás állapota",as_of:"Adatállapot",total_notices:"Hirdetményjelöltek",total_matches:"Projektjelöltek",valid_eu_vat:"Közösségi adószám",valid_domestic_tax:"Belföldi adószám",official_name:"Hivatalos név",net_revenue_huf:"Nettó árbevétel",profit_huf:"Adózott eredmény",equity_huf:"Saját tőke",assets_huf:"Eszközök",liabilities_huf:"Kötelezettségek"};
const displayValue=v=>v===null||v===undefined?"nincs adat":typeof v==="boolean"?(v?"igen":"nem"):labels[v]||String(v);
async function compareSelected(){
 const selected=savedSnapshots.filter(x=>chosenSnapshots.has(x.id)).sort((a,b)=>a.saved_at.localeCompare(b.saved_at));
 if(selected.length!==2)return;
 try{
  const d=await request("/api/compare",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({first:selected[0].id,second:selected[1].id})});
  const p=$("portfoliocompare");renderCompareButton();const box=add(p,"div",undefined,"portfolio-diff");
  if(d.comparison_type==="companies"){
   add(box,"h3",d.first.name+" / "+d.second.name);
   if(!d.common_years.length)add(box,"p","Nincs közös beszámolói év a két mentett jelentésben.");
   const table=add(add(box,"div",undefined,"tablewrap"),"table"),head=add(add(table,"thead"),"tr");
   ["Év / mutató",d.first.name,d.second.name].forEach(x=>add(head,"th",x));
   const body=add(table,"tbody");
   for(const f of d.financials){const r=add(body,"tr");add(r,"td",f.year+" · "+(changeLabels[f.field]||f.field));const a=add(r,"td",f.first==null?"—":huf(f.first));const b=add(r,"td",f.second==null?"—":huf(f.second));if(f.first_source)link(a,"Forrás",f.first_source);if(f.second_source)link(b,"Forrás",f.second_source)}
   add(box,"p",d.scope,"small");return;
  }
  add(box,"h3",d.company+" · Változások");
  add(box,"p",new Date(d.before).toLocaleString("hu-HU")+" → "+new Date(d.after).toLocaleString("hu-HU"),"small");
  const l=add(box,"ul");for(const src of d.sources)for(const [k,v] of Object.entries(src.changes))add(l,"li",(names[src.source]||src.source)+" · "+(changeLabels[k]||k)+": "+displayValue(v.before)+" → "+displayValue(v.after));
  for(const f of d.financials)add(l,"li",f.year+" · "+(changeLabels[f.field]||f.field)+": "+(f.before==null?"nincs adat":huf(f.before))+" → "+(f.after==null?"nincs adat":huf(f.after)));
  if(!d.sources.length&&!d.financials.length)add(box,"p","A vizsgált mezőkben nincs eltérés.");
  add(box,"p",d.scope,"small")
 }catch(e){const p=$("portfoliocompare");renderCompareButton();add(p,"p",e.message,"error")}
}
async function openSnapshot(id){
 if(report&&!confirm("Megnyitod a mentett állapotot? A jelenlegi nem mentett változtatások elveszhetnek."))return;
 try{
  const s=await request("/api/snapshot?id="+encodeURIComponent(id)),d=s.report;
  documentImports=d.official_document_imports||[];
  $("name").value=d.company.name;$("tax").value=d.company.tax_id;$("reg").value=d.company.registration_number||"";registryLink();
  render(d);showImports();applyDocuments();
  $("fin").tBodies[0].replaceChildren();
  for(const f of d.financials||[]){addFinance();const row=$("fin").tBodies[0].lastElementChild;[...row.querySelectorAll("input")].forEach((x,i)=>x.value=[f.year,f.net_revenue_huf,f.profit_huf,f.equity_huf,f.source_url][i]??"");if(f.sha256)row.dataset.importHash=f.sha256}
  if(!$("fin").tBodies[0].rows.length)addFinance();
  $("rel").tBodies[0].replaceChildren();for(const r of d.corporate_relationships||[]){addRelation();const row=$("rel").tBodies[0].lastElementChild;const inputs=row.querySelectorAll("input");inputs[0].value=r.name;inputs[1].value=r.source_url;row.querySelector("select").value=r.kind}
  for(const c of d.manual_checks||[]){const row=[...$("manual").children].find(x=>x.dataset.id===c.id);if(row){row.querySelector("select").value=c.status;row.querySelector("input").value=c.evidence||""}}
  $("meta").textContent+=" · Mentett állapot ("+new Date(s.saved_at).toLocaleString("hu-HU")+") — nem friss lekérdezés";
  drawNetwork();calculate();note("Mentett állapot megnyitva. Az Átvilágítás indítása gomb új, élő lekérdezést végez.")
 }catch(e){portfolioNote(e.message,true)}
}
$("save").onclick=async()=>{
 if(!report||report.demo){note("Fiktív minta nem menthető.",true);return}
 $("save").disabled=true;try{
  const d=await request("/api/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({report:completeReport()})});
  note("Jelentés helyben elmentve: "+new Date(d.saved_at).toLocaleString("hu-HU"));await loadPortfolio();alert("Az átvilágítás elmentve a saját gépedre.")
 }catch(e){alert(e.message)}finally{$("save").disabled=false}
};
$("portfolioquery").addEventListener("input",renderPortfolio);
loadPortfolio();
$("cordisrefresh").onclick=async()=>{
 if(!confirm("Letöltöd vagy frissíted a két hivatalos CORDIS adatállományt? Körülbelül 100 MB internetforgalom, az index a saját gépeden marad."))return;
 try{await request("/api/cordis-refresh",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});pollCordis()}catch(e){$("cordisstatus").textContent=e.message}
};
let cordisTimer=null;
async function pollCordis(){
 if(cordisTimer)clearTimeout(cordisTimer);
 try{
  const d=await request("/api/cordis-status");
  $("cordisrefresh").disabled=d.status==="running";
  $("cordisstatus").textContent=d.message||(d.available?"A helyi CORDIS-index rendelkezésre áll.":"Még nincs helyi CORDIS-index; a többi lekérdezés használható.");
  if(d.status==="running")cordisTimer=setTimeout(pollCordis,2500);
 }catch(e){$("cordisstatus").textContent="Az index állapota nem ellenőrizhető."}
}
pollCordis();
$("stopapp").onclick=async()=>{
 if(!confirm("Bezárod az OpenCéget? A nem mentett jelentés elveszhet."))return;
 try{await request("/api/stop",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});document.body.replaceChildren(el("p","Az OpenCég bezárult. Ezt a böngészőlapot bezárhatod."))}
 catch(e){alert(e.message)}
};
$("newcompany").onclick=()=>{
 if((report||documentImports.length)&&!confirm("Új céget kezdesz? A nem mentett adatok elveszhetnek; a korábbi mentések megmaradnak."))return;
 report=null;initialCompany=null;documentImports=[];showImports();$("report").hidden=true;
 for(const field of ["name","tax","reg"])$(field).value="";
 $("candidates").replaceChildren();registryLink();note("Új átvilágítás indítható.");$("name").focus()
};

async function localRegistry(){
 const q=$("registryquery").value.trim();
 try{
  const d=await request("/api/registry?q="+encodeURIComponent(q));
  const m=d.metadata;const box=$("registryresults");box.replaceChildren();
  $("registrystatus").textContent=m?m.source_name+" · "+m.count+" rekord · "+m.as_of+" · "+m.license+" · "+(m.coverage==="full"?"teljesnek jelölt":"részleges")+" (importált, nem függetlenül hitelesített)":"Nincs importált cégindex.";
  if(m)link(box,"Adatállomány forrása ↗",m.source_url);
  for(const c of d.entries){const row=add(box,"div",undefined,"candidate");const l=add(row,"div");add(l,"strong",c.name);add(l,"p",[c.registration_number,c.tax_id,c.status,c.registered_office].filter(Boolean).join(" · "),"small");const b=add(row,"button","Kiválasztás","secondary");b.onclick=()=>{$("name").value=c.name;$("reg").value=c.registration_number;$("tax").value=c.tax_id||"";note("Helyi adatállományból betöltve. Ellenőrizd az azonosítót.");$("tax").focus()}}
  if(q.length>=2&&m&&!d.entries.length)add(box,"p","Nincs találat ebben az importált állományban.","small");
 }catch(e){$("registrystatus").textContent=e.message}
}
let registryDelay;
$("registryquery").oninput=()=>{clearTimeout(registryDelay);registryDelay=setTimeout(localRegistry,250)};
$("registryimport").onclick=async()=>{
 const f=$("registryfile").files[0];if(!f){$("registrystatus").textContent="Válassz NDJSON állományt.";return}
 if(!confirm("Az állomány jogszerűen újrafelhasználható, és a metaadatai valósak? A sikeres teljes import lecseréli az előző indexet."))return;
 $("registryimport").disabled=true;$("registrystatus").textContent="Adatállomány validálása és indexelése…";
 try{await request("/api/registry-import",{method:"POST",headers:{"Content-Type":"application/x-ndjson"},body:f});await localRegistry()}catch(e){$("registrystatus").textContent=e.message}finally{$("registryimport").disabled=false}
};
localRegistry();
