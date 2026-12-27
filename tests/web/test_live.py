import os,unittest
from unittest.mock import patch
from datetime import date
from eventide.web.app import crear_app
from eventide.web import providers

RAW={"id":"test","name":"Jazz en vivo","url":"https://example.org/event","dates":{"start":{"dateTime":"2027-02-01T19:00:00Z"},"timezone":"Europe/Madrid"},"classifications":[{"segment":{"name":"Music"}}],"_embedded":{"venues":[{"name":"Teatro","city":{"name":"Madrid"},"country":{"countryCode":"ES"},"location":{"latitude":"40.4","longitude":"-3.7"},"address":{"line1":"Centro"}}]}}
class Live(unittest.TestCase):
 def setUp(self):providers._cache.clear()
 def test_no_key_no_fake(self):
  with patch.dict(os.environ,{"TICKETMASTER_API_KEY":""}):
   r=crear_app(date(2026,12,26)).test_client().post("/api/live/eventos",json={"ciudad":"Madrid"})
   self.assertEqual(r.json["status"],"not_configured");self.assertEqual(r.json["eventos"],[])
 def test_live_cache_and_normalization(self):
  calls=[]
  def fetch(url):
   calls.append(url);return {"_embedded":{"events":[RAW]}}
  with patch.dict(os.environ,{"TICKETMASTER_API_KEY":"fake-test-key"}):
   a=providers.discover({"ciudad":"Madrid","barrio":"Centro","pais":"ES"},fetch)
   b=providers.discover({"ciudad":"Madrid","barrio":"Centro","pais":"ES"},fetch)
  self.assertEqual(a["status"],"live");self.assertEqual(b["status"],"cached");self.assertEqual(len(calls),1)
  e=a["eventos"][0];self.assertEqual(e["metadata"]["source"],"ticketmaster");self.assertTrue(e["metadata"]["estimated_end"]);self.assertNotIn("fake-test-key",str(a));self.assertEqual(e["classification"]["primary_category"],"concerts")
 def test_failure_no_fake(self):
  def fail(_):raise OSError
  with patch.dict(os.environ,{"TICKETMASTER_API_KEY":"test-key"}):
   a=providers.discover({"ciudad":"Madrid"},fail)
  self.assertEqual(a["status"],"unavailable");self.assertEqual(a["eventos"],[])
 def test_invalid_dates_and_coords(self):
  with patch.dict(os.environ,{"TICKETMASTER_API_KEY":"test"}):
   with self.assertRaises(ValueError):providers.discover({"ciudad":"Madrid","desde":"bad"},lambda u:{})
   with self.assertRaises(ValueError):providers.discover({"lat":123,"lon":-3},lambda u:{})
 def test_unsafe_and_cancelled(self):
  e=providers.normalize_event({**RAW,"url":"javascript:alert(1)"})
  self.assertEqual(e["metadata"]["url"],"")
  self.assertIsNone(providers.normalize_event({**RAW,"dates":{**RAW["dates"],"status":{"code":"cancelled"}}}))
 def test_pwa_assets(self):
  c=crear_app().test_client()
  for path in ["/sw.js","/static/manifest.webmanifest","/static/icon-192.png","/static/icon-512.png"]:
   with c.get(path) as r:self.assertEqual(r.status_code,200)
