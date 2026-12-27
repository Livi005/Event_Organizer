# Horologium by Livi — edición web 1.0

Descubre actividades reales (si el proveedor está configurado), reúne tus favoritos y organiza tu propio calendario. El nombre es provisional y está inspirado en la constelación austral del reloj.

## Inicio en Windows

Ejecuta `iniciar_web.bat` (necesita Python 3.11 o 3.12 **en el servidor**, no en los teléfonos). Abre http://127.0.0.1:8501. El servidor también puede desplegarse con Docker.

```bash
docker build -t horologium .
docker run --rm -p 127.0.0.1:8501:8501 horologium
```

## Eventos reales

- El modo real está seleccionado al iniciar; consulta Ticketmaster Discovery API. Obtén una clave en https://developer.ticketmaster.com/ y configura la variable de entorno **TICKETMASTER_API_KEY** exclusivamente en el servidor. Nunca incluyas la clave en GitHub o JavaScript.
- Windows PowerShell: `$env:TICKETMASTER_API_KEY = "TU_CLAVE"`, luego `.\iniciar_web.bat`.
- Docker: añade `--env TICKETMASTER_API_KEY` tras exportarla en el entorno anfitrión.
- El usuario puede introducir cualquier ciudad y código de país o conceder GPS (HTTPS o localhost). El proveedor recibe coordenadas aproximadas a dos decimales, sin historial de ubicación en la app; el navegador usa las coordenadas exactas temporalmente para estimar distancia en línea recta.
- Barrio se filtra por coincidencia textual del nombre/dirección del recinto. La cobertura depende del proveedor; puede ser limitada en Cuba y otros lugares. No se garantiza exhaustividad. Se muestran enlaces al anuncio original y se marcan los finales estimados.
- No hay clave, no hay resultados ficticios en modo real. Existe una búsqueda externa en Google como alternativa y modo de demostración explícito (840 eventos ficticios). El proveedor tiene caché temporal (10 minutos), con estado visible.

## Calendario y funcionamiento offline

- Navegación interna, calendario mensual, favoritos, eventos propios, recordatorios configurables, modo oscuro y PC/tablet/móvil.
- Intereses y favoritos ordenan recomendaciones de forma heurística local; sin IA generativa ni embeddings en esta edición. El Simulated Annealing académico se utiliza en el modo demo en línea. En modo real u offline la sugerencia usa una heurística voraz; respeta solapes y deja 30 minutos, no estima trayectos reales.
- PWA instalable tras publicar por HTTPS. Caché local del shell y hasta ocho búsquedas sin GPS. Los guardados y agenda funcionan offline después de la primera carga. No hay sincronización multiusuario ni cuentas.
- Notificaciones mientras la aplicación se ejecuta; no hay garantía con la app cerrada o suspendida. Exporta .ics con VALARM al calendario del teléfono para recordatorios nativos. No reserva ni vende entradas.
- Copia y recuperación JSON, almacenamiento local. No se guardan claves ni ubicación GPS en el navegador.

## Pruebas y despliegue

```bash
pip install -r requirements-web.txt playwright
PYTHONPATH=src python -m unittest discover -s tests/web -v
python -m playwright install chromium
PYTHONPATH=src python tests/web/browser_smoke.py
```
El Dockerfile usa Waitress sin dependencias pesadas de IA. Configura HTTPS en tu hosting. Incluye render.yaml como plantilla opcional de despliegue; revisa el plan gratuito y límites de Render antes de activarlo. La clave real y la publicación siguen pendientes. El proyecto académico Eventide se conserva con sus autores originales; esta edición web es una evolución personal de Olivia Ibañez Mustelier.

---

## Proyecto académico Eventide (documentación histórica)


<svg xmlns="http://www.w3.org/2000/svg" width="420" height="80" viewBox="0 0 420 80">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#1E90FF"/>
      <stop offset="55%" stop-color="#5B4BFF"/>
      <stop offset="100%" stop-color="#8A2BE2"/>
    </linearGradient>
  </defs>
  <text x="50%" y="55%" dominant-baseline="middle" text-anchor="middle"
        font-family="Segoe UI, Arial, sans-serif" font-size="48" font-weight="700"
        fill="url(#g)">🎫  Eventide</text>
</svg>

**Tu asistente personal de planes. Encuentra eventos, arma agendas, disfruta.**

---

## Que es Eventide?

Eventide es una aplicacion web que busca eventos culturales, deportivos y de ocio en multiples fuentes, los filtra segun tus gustos, y te arma una agenda personalizada con explicaciones en lenguaje natural.

Imagina decirle a una app:

> "Quiero hacer algo el sabado en Madrid, que sea de musica y no este muy lejos"

Y que te responda con un plan concreto:

> "Mira, te arme este plan:
> 21:00 - Concierto de Rosalia (Wizink Center)
> 23:30 - Festival Nocturno (Sala El Sol, a 5 min andando)
>
> Los dos eventos estan cerca, asi no pierdes tiempo en traslados.
> Categorias distintas para que la noche no sea monotona.
>
> Quieres que te reserve algo?"

**Eso es Eventide.**

---

## Que lo hace diferente?

| Otras apps | Eventide |
|---|---|
| Busqueda por palabras exactas | Busqueda semantica (entiende el significado) |
| Listado plano de eventos | Agenda optimizada (sin solapes, cerca) |
| Filtros rigidos | Recomendacion inteligente |
| Sin contexto | Narracion natural (te explica por que) |

**Tres tecnologias de vanguardia integradas:**

- IA: embeddings, grafos de conocimiento, LLMs.
- Optimizacion: Simulated Annealing para agendas.
- Busqueda semantica: FAISS para recuperacion ultrarrápida.

---

## Como usarlo

### 1. Clona el proyecto

    git clone https://github.com/Livi005/Event_Organizer.git
    cd Event_Organizer

### 2. Instala dependencias

    python -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"

### 3. Arranca la app

Terminal 1 (API):

    eventide serve

Terminal 2 (UI):

    streamlit run src/eventide/ui/app.py

Abre http://localhost:8501 en el navegador.

### 4. Empieza a buscar

Escribe lo que te apetece, elige filtros, y deja que Eventide haga el resto.

---

## Casos de uso

- Turistas: descubre que hacer en tu ciudad de destino.
- Locales: encuentra planes nuevos en tu ciudad.
- Grupos: organiza una noche completa sin solapes.
- Familias: busca eventos apropiados por categoria y duracion.

---

## Ventajas

- Busqueda por significado: encuentra eventos aunque no recuerdes el nombre exacto.
- Agenda optimizada: sin solapes, con venues cerca.
- Explicaciones humanas: entiendes por que te recomienda cada evento.
- Multiples fuentes: PredictHQ, SeatGeek, Ticketmaster.
- Gratis y open source.

---

## Limitaciones (honestas)

- Datos de demo: el sistema arranca con datos sinteticos. Con APIs reales necesita claves.
- Ciudades soportadas por defecto: Madrid, Barcelona, Valencia, Sevilla, Bilbao, Malaga, Palma, Zaragoza, Granada, Ibiza. Ampliable.
- Idioma: espanol neutro en la narracion.
- Narracion LLM: si no hay conexion, usa un fallback sin IA generativa.

---

## Resultados experimentales (históricos, sistema académico)

- Modelo de embeddings elegido: NDCG@10 = 0.81 (mejor de 3 modelos evaluados).
- Algoritmo de optimizacion: Simulated Annealing gana a Hill Climbing y Random (p<0.001).
- Latencia end-to-end: aproximadamente 500 ms en mediana.
- Tests del sistema: mas de 135 tests automatizados.


### Comparación de modelos de embeddings

| Modelo | NDCG@10 | Precision@10 | Recall@10 | Latencia |
|---|---|---|---|---|
| **paraphrase-multilingual-mpnet-base-v2** | **0.8118** | **0.7300** | **0.6667** | 43.27ms |
| distiluse-base-multilingual-cased-v1 | 0.7849 | 0.7450 | 0.4500 | 22.32ms |
| all-MiniLM-L6-v2 | 0.5888 | 0.4800 | 0.4500 | 11.11ms |

El modelo elegido obtiene el mayor NDCG@10 y Recall@10 del experimento.

### Comparación de metaheurísticas

| Algoritmo | Media | Std | Min | Max |
|---|---|---|---|---|
| **Simulated Annealing** | **-21.44** | 14.09 | -45.43 | **+13.94** |
| Hill Climbing | -34.00 | 18.45 | -56.11 | +4.55 |
| Random Search | -91.86 | 18.86 | -123.57 | -58.60 |

SA supera a HC (p=0.0003, d=0.77) y a Random (p<0.001, d=4.27).

### Otros resultados

- Latencia end-to-end: ~500ms p50, ~1.1s p99.
- Tests del sistema: 135+ automatizados.

---

## Stack tecnico

Python 3.11, Flask, Streamlit, SentenceTransformers, FAISS, NetworkX, Gemini.

---

## Documentacion completa

- docs/IA.md: fundamentos de embeddings, grafos, LLMs.
- docs/SIMULACION.md: Simulated Annealing, estadistica, resultados.
- docs/SRI.md: recuperacion de informacion, NDCG, evaluacion.
- docs/INGENIERIA.md: arquitectura tecnica, como extenderlo.

---

## Autores

- Melani Forsythe Matos
- Olivia Ibanez Mustelier
- Orlando De La Torre Leal

Facultad de Matematica y Computacion, Universidad de La Habana, Cuba.

Licencia: MIT

### Eventos reales (sin clave en Madrid y catálogo revisado en La Habana)

- Madrid: agenda municipal de los próximos 100 días, CSV oficial [CC BY 4.0](https://datos.madrid.es/dataset/206974-0-agenda-eventos-culturales-100). El navegador consulta el fichero por HTTPS sin enviar GPS, ciudad ni términos. Se incluyen sesiones individuales con fecha y hora publicadas; los finales sin duración son estimados. Las actividades recurrentes o sin hora se omiten por ahora.
- La Habana: `src/eventide/web/static/cuba-announcements.json` reúne datos factuales de anuncios consultados el 27/12/2026, con enlaces, sede y horario cuando existe. No es una conexión en vivo; requiere revisión editorial periódica. Los eventos pasados se ocultan, y los anuncios sin hora solo se guardan como favoritos. No se inventan coordenadas.
- Otras ciudades: el backend conserva Ticketmaster (`TICKETMASTER_API_KEY` solo en el servidor). La versión estática no usa esa clave y muestra la falta de cobertura. Nunca se sustituyen resultados reales con ficción.
- GPS filtra por distancia recta solo si hay coordenadas publicadas; sin coordenadas, buscar por ciudad.
- Prueba del adaptador: `node --test tests/web/open_events.test.cjs`.
