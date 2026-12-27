/* Public-source adapter shared by the Flask app and hosted browser demo.
   Open data: Ayuntamiento de Madrid (CC BY 4.0). Cuban announcements: manually reviewed, never generated. */
(function(root){
"use strict";
const MADRID="https://datos.madrid.es/dataset/206974-0-agenda-eventos-culturales-100/resource/206974-4-agenda-eventos-culturales-100-csv/download/206974-4-agenda-eventos-culturales-100-csv.csv";
const norm=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
const pad=n=>String(n).padStart(2,"0");
const dayIn=(d,zone)=>{const p=new Intl.DateTimeFormat("en-CA",{timeZone:zone,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(d);return ["year","month","day"].map(k=>p.find(x=>x.type===k).value).join("-")};
function instant(day,hhmm,zone){
 if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!/^([01]\d|2[0-3]):[0-5]\d$/.test(hhmm))return null;
 const want=Date.parse(day+"T"+hhmm+":00Z");if(!Number.isFinite(want)||new Date(want).toISOString().slice(0,10)!==day)return null;
 let n=want;
 const fmt=new Intl.DateTimeFormat("en-CA",{timeZone:zone,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23"});
 for(let i=0;i<3;i++){let p=Object.fromEntries(fmt.formatToParts(new Date(n)).map(x=>[x.type,x.value]));let wall=Date.parse(p.year+"-"+p.month+"-"+p.day+"T"+p.hour+":"+p.minute+":00Z");if(wall===want)return new Date(n);n+=want-wall}
 return null;
}
function csvRecords(text){
 let rows=[],row=[],cell="",quoted=false;
 for(let i=0;i<text.length;i++){let c=text[i];if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++}else if(quoted||cell==="")quoted=!quoted;else cell+=c}
 else if(c===";"&&!quoted){row.push(cell);cell=""}else if((c==="\n"||c==="\r")&&!quoted){if(c==="\r"&&text[i+1]==="\n")i++;row.push(cell);rows.push(row);row=[];cell=""}else cell+=c}
 if(cell||row.length){row.push(cell);rows.push(row)}if(quoted||!rows.length)throw Error("CSV inválido");
 let headers=rows.shift().map(s=>s.replace(/^\uFEFF/,"").trim());if(!["ID-EVENTO","TITULO","FECHA","HORA","CONTENT-URL"].every(k=>headers.includes(k)))throw Error("Formato de datos municipal desconocido");
 return rows.filter(r=>r.length===headers.length).map(r=>Object.fromEntries(headers.map((k,i)=>[k,r[i].trim()])));
}
function safe(v){try{let u=new URL(v);if(u.protocol==="http:"&&/(^|\.)madrid\.es$/.test(u.hostname))u.protocol="https:";return u.protocol==="https:"&&!u.username&&!u.password?u.href:""}catch{return ""}}
function location(lat,lon){if(lat===""||lon===""||lat==null||lon==null)return {};let a=Number(lat),b=Number(lon);return Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a)<=90&&Math.abs(b)<=180?{latitude:a,longitude:b}:{}}
function type(t){t=norm(t);for(const [re,c] of [[/musica|conciert|coro/,"concerts"],[/teatro|danza|titeres|circo|performance/,"theater"],[/lectura|literario|cuentacuentos/,"literature"],[/exposicion|arte|cine/,"arts"],[/conferencia|coloquio/,"conferences"],[/deport/,"sports"],[/digital|tecnolog/,"technology"],[/navidad|fiesta|cabalgata/,"festivals"],[/gastronom/,"food"]])if(re.test(t))return c;return "other"}
function event({id,title,desc,cat,city,country,zone,date,time,endTime,endDate,venue,address,xy,url,source,sourceName,reviewed,price}){
 if(!id||!title||!venue||!safe(url))return null;
 let start=instant(date,time||"00:00",zone);if(!start)return null;
 let dateOnly=!time,end;
 if(dateOnly){let last=new Date((endDate||date)+"T00:00:00Z");if(!Number.isFinite(+last))return null;last.setUTCDate(last.getUTCDate()+1);end=instant(last.toISOString().slice(0,10),"00:00",zone)}
 else end=endTime?instant(endDate||date,endTime,zone):new Date(+start+2*3600000);
 if(!end||end<=start)return null;
 return {id,metadata:{source,source_name:sourceName,url:safe(url),reviewed_at:reviewed||"",estimated_end:!dateOnly&&!endTime,date_only:dateOnly,local_date:date,local_end_date:endDate||date,price:price||""},basic_info:{title:title.slice(0,300),description:desc},classification:{primary_category:cat,categories:[cat]},temporal_info:{start:start.toISOString(),end:end.toISOString(),timezone:zone,duration_minutes:(end-start)/60000},spatial_info:{area:{city,country},venue:{name:venue,address,location:xy||{}}}};
}
function madridEvents(text){
 const records=csvRecords(text),events=[];
 for(let r of records){
   // Only individually scheduled sessions: never interpret recurrence or opening hours as a specific performance.
   const date=r.FECHA.slice(0,10),endDate=r["FECHA-FIN"].slice(0,10);
   if(date!==endDate||!r.HORA||r["LARGA-DURACION"]==="1"||r["DIAS-SEMANA"]||r["DIAS-EXCLUIDOS"])continue;
   const e=event({id:"madrid-"+r["ID-EVENTO"]+"-"+date+"-"+r.HORA,title:r.TITULO,desc:"Actividad incluida en la agenda municipal. Consulta el anuncio original para confirmar disponibilidad y duración.",cat:type(r.TIPO),city:"Madrid",country:"ES",zone:"Europe/Madrid",date,time:r.HORA,venue:r["NOMBRE-INSTALACION"],address:[r["CLASE-VIAL-INSTALACION"],r["NOMBRE-VIA-INSTALACION"],r["NUM-INSTALACION"],r["BARRIO-INSTALACION"],r["DISTRITO-INSTALACION"]].filter(Boolean).join(" "),xy:location(r.LATITUD,r.LONGITUD),url:r["CONTENT-URL"],source:"madrid",sourceName:"Ayuntamiento de Madrid · CC BY 4.0",price:r.GRATUITO==="1"?"Gratis":r.PRECIO});if(e)events.push(e)
 }return [...new Map(events.map(e=>[e.id,e])).values()]
}
function cubaEvents(rows){return rows.map(r=>event({id:"cu-"+r.id,title:r.title,desc:"Actividad anunciada públicamente. Confirma el programa y disponibilidad antes de asistir.",cat:r.category,city:"La Habana",country:"CU",zone:"America/Havana",date:r.date,time:r.time,endTime:r.end_time,endDate:r.end_date,venue:r.venue,address:r.address,xy:location(r.latitude,r.longitude),url:r.url,source:"cuba_curated",sourceName:r.source_name,reviewed:r.reviewed})).filter(Boolean)}
function km(a,b,c,d){let rad=Math.PI/180,h=Math.sin((c-a)*rad/2)**2+Math.cos(a*rad)*Math.cos(c*rad)*Math.sin((d-b)*rad/2)**2;return 12742*Math.asin(Math.sqrt(Math.min(1,h)))}
function selectSource(q){let city=norm(q.ciudad),country=String(q.pais||"").toUpperCase(),has=q.lat!=null&&q.lon!=null&&Number.isFinite(+q.lat)&&Number.isFinite(+q.lon),radius=Number(q.radius)||25;
 if(has){if((!country||country==="ES")&&km(+q.lat,+q.lon,40.4168,-3.7038)<=radius+20)return "madrid";if((!country||country==="CU")&&km(+q.lat,+q.lon,23.1136,-82.3666)<=radius+15)return "cuba";return ""}
 if((!country||country==="ES")&&city==="madrid")return "madrid";if((!country||country==="CU")&&["la habana","habana","havana"].includes(city))return "cuba";return ""
}
function matching(events,q,now=new Date()){
 const geo=q.lat!=null&&q.lon!=null&&Number.isFinite(+q.lat)&&Number.isFinite(+q.lon);
 return events.filter(e=>{let t=e.temporal_info, m=e.metadata,v=e.spatial_info.venue,zone=t.timezone,from=q.desde||dayIn(now,zone),to=q.hasta||"9999-12-31";if(m.local_end_date<from||m.local_date>to||Date.parse(t.end)<=+now)return false;
 if(geo){let p=v.location;if(p.latitude==null||p.longitude==null||km(+q.lat,+q.lon,p.latitude,p.longitude)>Number(q.radius||25))return false}
 return true}).sort((a,b)=>Date.parse(a.temporal_info.start)-Date.parse(b.temporal_info.start))
}
let cached=null,pending=null;
async function municipal(fetcher){
 if(cached&&Date.now()-cached.at<600000)return {events:cached.events,status:"cached"};
 if(!pending)pending=(async()=>{try{let r=await fetcher(MADRID,{credentials:"omit",referrerPolicy:"no-referrer",signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error("HTTP "+r.status);let raw=await r.arrayBuffer();if(raw.byteLength>5000000)throw Error("Archivo demasiado grande");let text;try{text=new TextDecoder("utf-8",{fatal:true}).decode(raw)}catch{text=new TextDecoder("windows-1252").decode(raw)};let events=madridEvents(text);cached={at:Date.now(),events};return {events,status:"live"}}catch(e){if(cached)return {events:cached.events,status:"stale"};throw e}finally{pending=null}})();
 return pending
}
async function discover(q,fetcher){
 let source=selectSource(q);if(!source)return null;
 if(source==="cuba"){try{let r=await fetcher("/static/cuba-announcements.json",{cache:"no-cache"});if(!r.ok)throw Error();let events=matching(cubaEvents(await r.json()),q);return {status:"curated",eventos:events,message:"La Habana · anuncios revisados el 27/12/2026, no consulta en vivo. Confirma con la fuente."+(q.lat!=null?" Solo se muestran anuncios con coordenadas publicadas dentro del radio. Busca por ciudad para ver los demás.":"")}}catch{return {status:"unavailable",eventos:[],message:"No se pudo cargar la cartelera revisada de La Habana."}}}
 try{let r=await municipal(fetcher);return {status:r.status,eventos:matching(r.events,q),message:"Madrid · agenda oficial del Ayuntamiento (CC BY 4.0). "+(r.status==="stale"?"Copia anterior; comprueba la fuente.":"Actividades con fecha y hora publicadas; finales estimados.")}}
 catch{return {status:"unavailable",eventos:[],message:"No se pudo consultar la agenda municipal de Madrid. Intenta más tarde."}}
}
const api={discover,madridEvents,cubaEvents,matching,selectSource,instant,csvRecords};
if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.HorologiumOpen=api;
})(typeof window!=="undefined"?window:globalThis);
