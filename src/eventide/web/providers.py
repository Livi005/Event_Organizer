"""Live discovery through a single fixed HTTPS provider. No keys reach the browser."""
from datetime import datetime,timedelta,timezone
from urllib.request import urlopen,Request
from urllib.parse import urlencode,urlsplit
from threading import Lock
from math import isfinite
import json,os,time

URL="https://app.ticketmaster.com/discovery/v2/events.json"
CATEGORY={"Music":"concerts","Sports":"sports","Arts & Theatre":"arts","Film":"arts","Miscellaneous":"festivals"}
_cache={}
_lock=Lock()
def safe_url(value):
    try:
        u=urlsplit(str(value))
        return value if u.scheme=="https" and u.hostname and not u.username and not u.password else ""
    except ValueError:return ""
def coords(lat,lon):
    try:
        a,b=float(lat),float(lon)
        if isfinite(a) and isfinite(b) and -90<=a<=90 and -180<=b<=180:return a,b
    except (ValueError,TypeError):pass
    return None
def normalize_event(raw):
    try:
        dates=raw.get("dates",{}); start=dates.get("start",{}); dt=start.get("dateTime")
        if not dt or start.get("dateTBD") or start.get("timeTBA") or start.get("noSpecificTime"):return None
        if dates.get("status",{}).get("code") in {"cancelled","postponed","rescheduled"}:return None
        began=datetime.fromisoformat(dt.replace("Z","+00:00"))
        if began.tzinfo is None:return None
        end=dates.get("end",{}).get("dateTime")
        finish=datetime.fromisoformat(end.replace("Z","+00:00")) if end else began+timedelta(hours=2)
        if finish.tzinfo is None or finish<=began:return None
        venue=raw.get("_embedded",{}).get("venues",[{}])[0]
        loc=venue.get("location",{}); xy=coords(loc.get("latitude"),loc.get("longitude"))
        category=CATEGORY.get((raw.get("classifications") or [{}])[0].get("segment",{}).get("name"),"other")
        title=str(raw["name"]).strip(); identifier=str(raw["id"])
        if not title or not identifier:return None
        city=str(venue.get("city",{}).get("name","")); country=str(venue.get("country",{}).get("countryCode",""))
        if not city:return None
        image=next((safe_url(x.get("url")) for x in raw.get("images",[]) if x.get("ratio")=="16_9" and safe_url(x.get("url"))),"")
        return {"id":"tm-"+identifier,"metadata":{"source":"ticketmaster","url":safe_url(raw.get("url")),"image":image,"estimated_end":not bool(end),"retrieved_at":datetime.now(timezone.utc).isoformat()},
            "basic_info":{"title":title[:300],"description":str(raw.get("info") or raw.get("pleaseNote") or "Consulta la fuente para confirmar detalles y disponibilidad.")[:1600]},
            "classification":{"primary_category":category,"categories":[category]},
            "temporal_info":{"start":began.isoformat(),"end":finish.isoformat(),"duration_minutes":int((finish-began).total_seconds()/60),"timezone":dates.get("timezone","")},
            "spatial_info":{"area":{"city":city,"country":country},"venue":{"name":str(venue.get("name","Lugar por confirmar")),"address":str(venue.get("address",{}).get("line1","")),"location":{"latitude":xy[0],"longitude":xy[1]} if xy else {}}}}
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):return None

def discover(filters,fetch=None):
    key=os.environ.get("TICKETMASTER_API_KEY","").strip()
    if not key:return {"status":"not_configured","eventos":[],"message":"Activa Ticketmaster en el servidor para consultar eventos reales."}
    city=filters.get("ciudad","").strip(); neighborhood=filters.get("barrio","").strip()
    if len(city)>100 or len(neighborhood)>100:raise ValueError("Ubicación demasiado larga.")
    xy=coords(filters.get("lat"),filters.get("lon"))
    if not city and not xy:raise ValueError("Escribe una ciudad o activa tu ubicación.")
    radius=int(filters.get("radius",25))
    if not 1<=radius<=100:raise ValueError("Radio entre 1 y 100 km.")
    params={"size":100,"sort":"date,asc","unit":"km"}
    if xy:params.update(latlong=f"{xy[0]:.2f},{xy[1]:.2f}",radius=radius)
    elif city:params["city"]=city
    country=filters.get("pais","").strip().upper()
    if country:
        if len(country)!=2 or not country.isalpha():raise ValueError("País: código de dos letras.")
        params["countryCode"]=country
    query=filters.get("q","").strip()
    if len(query)>200:raise ValueError("Consulta demasiado larga.")
    if query:params["keyword"]=query
    for k,field,hh in [("desde","startDateTime","00:00:00"),("hasta","endDateTime","23:59:59")]:
        if filters.get(k):
            from datetime import date
            day=date.fromisoformat(filters[k]);params[field]=f"{day.isoformat()}T{hh}Z"
    if params.get("startDateTime","")>params.get("endDateTime","9999"):raise ValueError("Intervalo no válido.")
    fingerprint=tuple(sorted(params.items())); now=time.monotonic()
    with _lock:cached=_cache.get(fingerprint)
    try:
        if cached and now-cached[0]<600:events=cached[1];state="cached"
        else:
            if fetch is None:
                def fetch(url):
                    with urlopen(Request(url,headers={"Accept":"application/json","User-Agent":"Horologium/1.0"}),timeout=8) as response:return json.loads(response.read(3_000_000))
            payload=fetch(URL+"?"+urlencode({**params,"apikey":key}))
            events=[e for raw in payload.get("_embedded",{}).get("events",[]) if (e:=normalize_event(raw))]
            with _lock:
                if len(_cache)>=100:_cache.pop(next(iter(_cache)))
                _cache[fingerprint]=(now,events)
            state="live"
    except Exception:
        if cached:events=cached[1];state="stale"
        else:return {"status":"unavailable","eventos":[],"message":"No se pudo consultar el proveedor. Intenta de nuevo o revisa tus guardados."}
    if neighborhood:
        from .app import norm
        events=[e for e in events if norm(neighborhood) in norm(e["spatial_info"]["venue"]["name"]+" "+e["spatial_info"]["venue"]["address"])]
    return {"status":state,"eventos":events,"message": "Resultados del proveedor; cobertura y horarios pueden variar."}
