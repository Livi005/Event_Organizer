import unittest
from datetime import date,datetime,timedelta
from eventide.web.app import crear_app, catalogo
from eventide.core.optimizer import generar_solucion_inicial
import random

class WebTests(unittest.TestCase):
    def setUp(self):
        self.hoy=date(2026,12,25)
        self.client=crear_app(self.hoy).test_client()
    def test_home(self):
        r=self.client.get("/")
        self.assertEqual(r.status_code,200)
        self.assertIn("Catálogo ficticio".encode(),r.data)
    def test_static(self):
        for file in ["app.js","style.css"]:
            with self.client.get("/static/"+file) as response:
                self.assertEqual(response.status_code,200)
    def test_health(self):
        self.assertEqual(self.client.get("/api/demo/health").json["source"],"synthetic")
    def test_catalogo(self):
        eventos=catalogo(self.hoy)
        self.assertEqual(len(eventos),840)
        self.assertEqual(len({e["id"] for e in eventos}),840)
        self.assertTrue(all(e["metadata"]["source"]=="synthetic" for e in eventos))
    def test_paginar(self):
        a=self.client.get("/api/demo/eventos?pagina=1").json
        b=self.client.get("/api/demo/eventos?pagina=2").json
        self.assertEqual(len(a["eventos"]),12)
        self.assertEqual(a["total"],840)
        self.assertFalse(set(e["id"] for e in a["eventos"]) & set(e["id"] for e in b["eventos"]))
    def test_filtros(self):
        r=self.client.get("/api/demo/eventos",query_string={"ciudad":"La Habana","categoria":"concerts","desde":"2026-12-25","hasta":"2026-12-26","q":"música"}).json
        self.assertEqual(r["total"],2)
        self.assertTrue(all(e["classification"]["primary_category"]=="concerts" for e in r["eventos"]))
    def test_busqueda_sin_resultados(self):
        self.assertEqual(self.client.get("/api/demo/eventos?q=xyzzy").json["total"],0)
    def test_invalidos(self):
        for p in ["pagina=0","pagina=a","ciudad=X","categoria=X","desde=mal","desde=2026-12-28&hasta=2026-12-25"]:
            self.assertEqual(self.client.get("/api/demo/eventos?"+p).status_code,400)
    def test_detalle(self):
        e=catalogo(self.hoy)[0]
        self.assertEqual(self.client.get("/api/demo/evento/"+e["id"]).json,e)
        self.assertEqual(self.client.get("/api/demo/evento/inexistente").status_code,404)
    def test_agenda(self):
        args={"ciudad":"La Habana","cantidad":5,"desde":"2026-12-25","hasta":"2026-12-26"}
        r=self.client.post("/api/demo/agenda",json=args);self.assertEqual(r.status_code,200)
        a=r.json["agenda"]
        self.assertTrue(0<len(a)<=5)
        for x,y in zip(a,a[1:]):
            self.assertGreaterEqual(datetime.fromisoformat(y["temporal_info"]["start"])-datetime.fromisoformat(x["temporal_info"]["end"]),timedelta(minutes=30))
        self.assertTrue(all(e["spatial_info"]["area"]["city"]=="La Habana" for e in a))
        self.assertEqual(r.json,self.client.post("/api/demo/agenda",json=args).json)
    def test_agenda_sin_resultados(self):
        r=self.client.post("/api/demo/agenda",json={"ciudad":"Madrid","q":"xyzzy","cantidad":3})
        self.assertEqual(r.json["agenda"],[])
    def test_agenda_invalidos(self):
        for d in [{},{"ciudad":"Madrid","cantidad":0},{"ciudad":"Madrid","cantidad":7},{"ciudad":"Madrid","cantidad":True},[]]:
            self.assertEqual(self.client.post("/api/demo/agenda",json=d).status_code,400)
    def test_solucion_inicial_pocos_validos(self):
        e=catalogo(self.hoy)[0]
        other={**e,"id":"other"}
        self.assertEqual(len(generar_solucion_inicial([e,other],3,random.Random(1))),1)
    def test_id_estable(self):
        today=catalogo(self.hoy)
        tomorrow=catalogo(self.hoy+timedelta(days=1))
        self.assertTrue(set(e["id"] for e in today)&set(e["id"] for e in tomorrow))
if __name__=="__main__":unittest.main()
