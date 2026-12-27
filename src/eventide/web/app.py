"""Edición web ligera de Eventide, con catálogo de demostración."""
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from unicodedata import normalize
from zoneinfo import ZoneInfo
import re
from flask import Flask, jsonify, render_template, request, send_from_directory
from .providers import discover
from eventide.core.optimizer import optimizar_agenda
from eventide.core.simulation import CIUDADES_DEMO

CITIES = {"La Habana":"America/Havana","Madrid":"Europe/Madrid","Barcelona":"Europe/Madrid",
          "Buenos Aires":"America/Argentina/Buenos_Aires","Ciudad de México":"America/Mexico_City",
          "Bogotá":"America/Bogota"}
CATS = {
    "concerts":("Música","Concierto acústico","Una sesión de música en vivo, piano y voces."),
    "arts":("Arte","Exposición de fotografía","Recorrido por imágenes, pintura y cultura visual."),
    "theater":("Teatro","Una noche de teatro","Una propuesta escénica de humor y drama."),
    "food":("Gastronomía","Feria de sabores","Cocina local, degustaciones y productos artesanales."),
    "sports":("Deporte","Encuentro deportivo","Actividades recreativas y demostraciones de deporte."),
    "technology":("Tecnología","Taller de tecnología","Programación, creatividad y herramientas digitales."),
    "literature":("Literatura","Encuentro de lectura","Libros, cuentos y conversación con lectores."),
    "wellness":("Bienestar","Taller de movimiento","Actividad recreativa de relajación y movimiento."),
    "festivals":("Festivales","Festival al aire libre","Música, arte y actividades para grupos."),
    "conferences":("Conferencias","Ideas que conectan","Charlas y conversaciones sobre proyectos creativos."),
}
def norm(s):
    return "".join(c for c in normalize("NFD",s.lower()) if not __import__("unicodedata").combining(c))

@lru_cache(maxsize=12)
def catalogo(hoy):
    eventos=[]
    for ciudad,zona in CITIES.items():
        coords=CIUDADES_DEMO.get({"Ciudad de México":"Mexico DF","Bogotá":"Bogota"}.get(ciudad,ciudad))
        for dia in range(14):
            for i,(cat,(label,titulo,desc)) in enumerate(CATS.items()):
                inicio=datetime.combine(hoy+timedelta(days=dia),time(10+(i%5)*3),ZoneInfo(zona))
                fin=inicio+timedelta(minutes=60+(i%3)*30)
                eventos.append({
                    "id":f"demo-{list(CITIES).index(ciudad)}-{inicio.date().isoformat()}-{i}",
                    "metadata":{"source":"synthetic"},
                    "basic_info":{"title":titulo,"description":desc},
                    "classification":{"primary_category":cat,"categories":[cat]},
                    "temporal_info":{"start":inicio.isoformat(),"end":fin.isoformat(),"duration_minutes":int((fin-inicio).total_seconds()/60)},
                    "spatial_info":{"area":{"city":ciudad},"venue":{"name":f"Espacio de demostración {i%3+1}","location":{"latitude":coords[0]+(i%3)*.005,"longitude":coords[1]+(i%3)*.005}}},
                })
    return tuple(eventos)

def buscar(eventos,ciudad="",categoria="",query="",desde=None,hasta=None):
    palabras=set(re.findall(r"\w+",norm(query)))-{"un","una","de","en","el","la","los","las","y","para","algo","quiero","hacer"}
    result=[]
    for e in eventos:
        cat=e["classification"]["primary_category"]; city=e["spatial_info"]["area"]["city"]
        fecha=date.fromisoformat(e["temporal_info"]["start"][:10])
        if (ciudad and city!=ciudad) or (categoria and cat!=categoria) or (desde and fecha<desde) or (hasta and fecha>hasta):continue
        corpus=norm(" ".join([e["basic_info"]["title"],e["basic_info"]["description"],CATS[cat][0],city,cat]))
        coincidencias=sum(w in corpus for w in palabras)
        if palabras and not coincidencias:continue
        result.append((coincidencias,e))
    return [e for _,e in sorted(result,key=lambda x:(-x[0],x[1]["temporal_info"]["start"],x[1]["id"]))]

def crear_app(hoy=None):
    app=Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"]=128*1024
    def datos():
        return catalogo(hoy or date.today())
    def filtros(data):
        ciudad=data.get("ciudad",""); cat=data.get("categoria",""); query=data.get("q","")
        if not isinstance(ciudad,str) or (ciudad and ciudad not in CITIES):raise ValueError("Ciudad no válida.")
        if not isinstance(cat,str) or (cat and cat not in CATS):raise ValueError("Categoría no válida.")
        if not isinstance(query,str) or len(query)>200:raise ValueError("Consulta no válida.")
        desde=date.fromisoformat(data["desde"]) if data.get("desde") else None
        hasta=date.fromisoformat(data["hasta"]) if data.get("hasta") else None
        if desde and hasta and desde>hasta:raise ValueError("El intervalo de fechas no es válido.")
        return ciudad,cat,query,desde,hasta
    @app.after_request
    def security(response):
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https:; connect-src 'self' https://datos.madrid.es; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        if request.path.startswith("/api/live"):response.headers["Cache-Control"]="no-store"
        return response
    @app.get("/")
    def home():
        return render_template("index.html",ciudades=list(CITIES),categorias={k:v[0] for k,v in CATS.items()},hoy=(hoy or date.today()).isoformat())
    @app.get("/sw.js")
    def worker():
        return send_from_directory(app.static_folder,"sw.js",mimetype="application/javascript",max_age=0)
    @app.post("/api/live/eventos")
    def live():
        try:
            d=request.get_json(silent=True)
            if not isinstance(d,dict):raise ValueError("Solicitud inválida.")
            return jsonify(discover(d))
        except (ValueError,TypeError,AttributeError) as e:return jsonify(error=str(e)),400
    @app.get("/api/demo/health")
    def health():return jsonify(status="ok",source="synthetic")
    @app.get("/api/demo/eventos")
    def eventos():
        try:
            encontrados=buscar(datos(),*filtros(request.args))
            pagina=int(request.args.get("pagina",1))
            if pagina<1:raise ValueError("Página inválida.")
            return jsonify(eventos=encontrados[(pagina-1)*12:pagina*12],total=len(encontrados),pagina=pagina,por_pagina=12)
        except (ValueError,TypeError) as e:return jsonify(error=str(e)),400
    @app.get("/api/demo/catalogo")
    def demo_catalog():
        try:
            encontrados=buscar(datos(),*filtros(request.args))
            return jsonify(eventos=encontrados,total=len(encontrados))
        except (ValueError,TypeError) as e:return jsonify(error=str(e)),400
    @app.post("/api/demo/agenda")
    def agenda():
        try:
            d=request.get_json(silent=True)
            if not isinstance(d,dict):raise ValueError("Solicitud inválida.")
            ciudad,cat,q,desde,hasta=filtros(d)
            if not ciudad:raise ValueError("Selecciona una ciudad para tu agenda.")
            n=d.get("cantidad",3)
            if type(n) is not int or not 1<=n<=6:raise ValueError("Elige de 1 a 6 eventos.")
            pool=buscar(datos(),ciudad,cat,q,desde,hasta)[:100]
            if not pool:return jsonify(agenda=[],explicacion="No hay eventos que coincidan con los filtros.",score=0,algoritmo="sa")
            # Reserva de 30 min entre actividades mediante intervalos ampliados.
            # El motor académico evalúa los intervalos y el resultado conserva sus fechas originales.
            extended=[]
            for e in pool:
                x={**e,"temporal_info":{**e["temporal_info"],"duration_minutes":e["temporal_info"]["duration_minutes"]+30}}
                extended.append(x)
            agenda,score,_=optimizar_agenda(extended,{"location":ciudad,"categories":[cat] if cat else [],"velocidad_kmh":30},cantidad=min(n,len(extended)),seed=42)
            originals={e["id"]:e for e in pool}
            plan=[originals[e["id"]] for e in sorted(agenda,key=lambda e:e["temporal_info"]["start"])]
            return jsonify(agenda=plan,score=round(score,2),algoritmo="sa",explicacion=f"Seleccionamos {len(plan)} eventos en {ciudad}, sin solapes y con una pausa mínima de 30 minutos entre eventos. La selección es de demostración; no se verifican traslados reales.")
        except (ValueError,TypeError,KeyError) as e:return jsonify(error=str(e)),400
    @app.get("/api/demo/evento/<event_id>")
    def detalle(event_id):
        e=next((e for e in datos() if e["id"]==event_id),None)
        return jsonify(e) if e else (jsonify(error="Evento no encontrado."),404)
    return app

app=crear_app()
if __name__=="__main__":
    app.run(host="127.0.0.1",port=8501)
