"""Desktop, mobile, offline and calendar smoke test."""
from datetime import date
from threading import Thread
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
from eventide.web.app import crear_app
import os,tempfile
def main():
 server=make_server("127.0.0.1",0,crear_app(date(2026,12,26)))
 Thread(target=server.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as p:
   opts={"headless":True,"args":["--no-sandbox"]}
   if os.environ.get("CHROMIUM_PATH"):opts["executable_path"]=os.environ["CHROMIUM_PATH"]
   browser=p.chromium.launch(**opts);ctx=browser.new_context(viewport={"width":1280,"height":900},accept_downloads=True)
   page=ctx.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)));page.goto(f"http://127.0.0.1:{server.server_port}")
   page.locator("#source-status").get_by_text("anuncios revisados",exact=False).wait_for()
   # Wait for the new source rather than cards from the preceding real search.\n   page.wait_for_function("() => navigator.serviceWorker.controller !== null")
   page.locator("select[name=mode]").select_option("demo")
   page.get_by_role("button",name="Buscar eventos").click()
   page.wait_for_function("() => document.querySelector(\'#resultados\').textContent.includes(\'140 resultados de ejemplo\')")
   page.locator("#cards .card").first.wait_for()
   page.locator("#cards .heart").first.click();page.get_by_role("button",name="Guardados",exact=True).click();assert page.locator("#favoritos .card").count()==1
   page.get_by_role("button",name="Atrás").click();assert page.locator("#explorar").is_visible()
   page.get_by_role("button",name="Adelante").click();assert page.locator("#guardados").is_visible()
   page.get_by_role("button",name="Explorar",exact=True).click();page.locator("#cards .card").first.get_by_role("button",name="Ver detalle").click();page.get_by_role("button",name="Añadir a mi calendario").click()
   assert page.locator("#timeline .timeline-item").count()==1
   page.locator("#all-days").click();page.locator("#add-personal").click();f=page.locator("#personal-form")
   f.locator("[name=title]").fill("Reunión particular");f.locator("[name=start]").fill("2027-02-20T10:00");f.locator("[name=end]").fill("2027-02-20T11:00");f.get_by_role("button",name="Guardar evento").click()
   page.locator("#all-days").click();assert page.locator("#timeline .timeline-item").count()==2
   with page.expect_download() as download:page.locator("#exportar").click()
   with tempfile.TemporaryDirectory() as d:
    path=d+"/calendar.ics";download.value.save_as(path)
    text=open(path,encoding="utf8").read();assert "BEGIN:VALARM" in text and "Reunión particular" in text
   page.get_by_role("button",name="Ajustes").click();page.locator("#interests").get_by_role("button",name="Música",exact=True).click()
   page.get_by_role("button",name="Explorar",exact=True).click()
   page.wait_for_function("() => navigator.serviceWorker.controller !== null")
   page.screenshot(path="/tmp/horologium-desktop.png")
   for w,h in [(390,844),(768,1024)]:
    page.set_viewport_size({"width":w,"height":h});assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
    page.screenshot(path=f"/tmp/horologium-{w}.png")
   ctx.set_offline(True);page.reload();page.get_by_role("button",name="Calendario",exact=False).click();page.locator("#all-days").click();assert page.locator("#timeline .timeline-item").count()==2
   page.get_by_role("button",name="Guardados",exact=True).click();assert page.locator("#favoritos .card").count()==1
   assert not errors,errors;browser.close()
 finally:server.shutdown()
if __name__=="__main__":main()
