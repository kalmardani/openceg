"use strict";
const $=id=>document.getElementById(id);
const labels={igazolt:"Azonosított adat",talalat:"Találat",talalat_jelolt:"Találatjelöltek",nincs_talalat:"Nincs találat a forrásban",reszleges:"Részleges",nem_ertekelheto:"Nem ellenőrzött"};
const names={nav:"NAV · Nagy adóhiány",nav_debt:"NAV · Tartós adótartozás",ted:"TED · Közbeszerzések",gleif:"GLEIF · LEI-azonosítás"};
let report=null;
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
 e.preventDefault();busy(true);$("candidates").replaceChildren();note("Négy nyilvános lekérdezés folyamatban…");
 try{const d=await request("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:$("name").value,tax_id:$("tax").value,registration_number:$("reg").value})});render(d);note("Jelentés elkészült. Az elérhetetlen vagy hiányos források külön jelölve.")}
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
 report=d;$("report").hidden=false;$("company").textContent=d.company.name;$("meta").textContent=[d.company.tax_id,d.company.registration_number,d.demo?"FIKTÍV MINTA":new Date(d.checked_at).toLocaleString("hu-HU"),"Azonosítás: megadott adatok"].filter(Boolean).join(" · ");
 $("disclaimer").textContent=d.disclaimer;$("overview").replaceChildren();$("checks").replaceChildren();
 const vals=Object.values(d.checks);
 metric($("overview"),vals.filter(v=>v.status!=="nem_ertekelheto").length+"/"+vals.length,"Elérhető automatikus forrás");
 metric($("overview"),vals.filter(v=>["reszleges","nem_ertekelheto"].includes(v.status)).length,"Hiányos vagy nem elérhető automatikus forrás");
 metric($("overview"),d.manual_checks.length,"Kézi hatósági ellenőrzés");
 for(const [key,c] of Object.entries(d.checks)){
  const p=add($("checks"),"article",undefined,"checkcard");badge(p,c.status);add(p,"h3",names[key]||key);
  if(c.reason)add(p,"p",c.reason,"error");
  if(c.as_of)add(p,"p","Adatállapot: "+c.as_of);
  if(c.rows_checked!==undefined)add(p,"p",c.rows_checked+" rekord átvizsgálva · "+(c.matches||[]).length+" egyezés.");
  for(const m of c.matches||[]){const r=add(p,"div",undefined,"item");add(r,"strong",m.name||"Adószám-egyezés");add(r,"p",m.assessed_tax_deficit_huf!==undefined?"Megállapított adóhiány: "+String(m.assessed_tax_deficit_huf)+" Ft":"Adószám-egyezés a "+m.page+". oldalon, "+m.row+". sorban.")}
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
 const sel=add(row,"select");sel.setAttribute("aria-label",check.label+" állapota");for(const [v,t] of [["nem_ertekelheto","Nincs ellenőrizve"],["talalat","Találat"],["nincs_talalat","Nincs találat"],["reszleges","Részleges"],["igazolt","Adat megerősítve"]]){const o=add(sel,"option",t);o.value=v}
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
 rows.push({year:Number(year),net_revenue_huf:values[0],profit_huf:values[1],equity_huf:values[2],source_url:url(source),status:"user_supplied"});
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
 for(const r of relations()){const x=add(p,"div",undefined,"item");add(x,"span","↳ "+r.kind+": "+r.name+" (felhasználói adat)");link(x,"Forrás",r.source_url)}}
function completeReport(){const financials=calculate();const manual_checks=report.manual_checks.map(c=>{const row=[...$("manual").children].find(x=>x.dataset.id===c.id);const status=row.querySelector("select").value,evidence=row.querySelector("input").value.trim();if(status!=="nem_ertekelheto"&&!evidence)throw Error(c.label+": jelölj meg bizonyítékot!");return {...c,status,evidence,verification:"user_supplied",recorded_at:new Date().toISOString()}});return {...report,financials,corporate_relationships:relations(true),manual_checks}}
$("download").onclick=()=>{try{const data=completeReport();const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json;charset=utf-8"}));const a=el("a");a.href=u;a.download="OpenCeg-"+(data.demo?"DEMO":data.company.tax_id.slice(0,8))+".json";a.click();setTimeout(()=>URL.revokeObjectURL(u),500)}catch(e){alert(e.message)}};
$("print").onclick=()=>{try{completeReport();window.print()}catch(e){alert(e.message)}};
$("demo").onclick=()=>{
const checked_at=new Date().toISOString();render({schema_version:1,demo:true,company:{name:"Fiktív Minta Kft.",tax_id:"DEMO",registration_number:"",identity_status:"fictional"},checked_at,checks:{nav:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},nav_debt:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},ted:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."},gleif:{status:"nem_ertekelheto",reason:"Fiktív példa, nincs élő lekérdezés."}},manual_checks:[{id:"registry",label:"Cégjegyzék",source_url:"https://www.e-cegjegyzek.hu/",status:"nem_ertekelheto"},{id:"accounts",label:"Beszámoló",source_url:"https://e-beszamolo.im.gov.hu/",status:"nem_ertekelheto"}],disclaimer:"Kizárólag fiktív bemutató, nem egy valós társaság adatai."});
const demo=[[2023,95000000,-4000000,15000000],[2024,108000000,2000000,17000000],[2025,131000000,7000000,24000000]];
[...$("fin").tBodies[0].rows].forEach((r,i)=>[...r.querySelectorAll("input")].forEach((x,j)=>x.value=j===4?"https://example.com/fictional":demo[i][j]));calculate();note("Fiktív minta: nincs külső lekérdezés, a pénzügyek kitaláltak.")
};
