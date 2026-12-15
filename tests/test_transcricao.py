"""Teste da página de transcrição com fala simulada. Uso: python tests/test_transcricao.py"""
import sys, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
import os
RAIZ=Path(__file__).resolve().parent.parent
F=(RAIZ/"prototipo"/"teste-transcricao.html").as_uri(); OUT=RAIZ/"tests"/"capturas"; OUT.mkdir(exist_ok=True); res=[]
CHROME=os.environ.get("CHROME")
MOCK="""
window.SpeechRecognition=class{constructor(){this.lang='';window.__rec=this}start(){setTimeout(()=>this.onstart&&this.onstart(),50)}stop(){setTimeout(()=>this.onend&&this.onend(),20)}};
window.__fala=(t,fin=true)=>{const r=window.__rec;const res=[{transcript:t,confidence:.9}];res.isFinal=fin;r.onresult({resultIndex:0,results:[res]})};
"""
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({"executable_path":CHROME} if CHROME else {}),args=["--no-sandbox","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
    for W,H,tag in [(1440,900,"pc"),(390,844,"cel")]:
      pg=await b.new_page(viewport={"width":W,"height":H}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
      pg.on("dialog",lambda d:asyncio.ensure_future(d.accept("Carla")))
      await pg.add_init_script(MOCK); await pg.goto(F); await pg.evaluate("localStorage.clear()")
      async def ok(n,c): res.append(("OK " if c else "FALHOU ")+tag+": "+n)
      await ok("entrar bloqueado sem aceite", await pg.is_disabled("#entrar"))
      await pg.fill("#nome","Fábio"); await pg.check("#aceite"); await pg.screenshot(path=str(OUT/f"{tag}-1 entrada.png"))
      await pg.click("#entrar"); await pg.wait_for_timeout(600)
      await ok("sala abre", await pg.is_visible("#room")); await ok("IA ouvindo", "ouvindo" in await pg.inner_text("#aistatus"))
      await pg.evaluate("__fala('vamos começar a reunião de teste')")
      await pg.click("#addf"); await pg.wait_for_timeout(200)
      await pg.evaluate("__fala('fica decidido que a campanha de natal começa segunda')")
      await pg.evaluate("__fala('Diego, você prepara as artes até sexta')")
      await pg.evaluate("__fala('eu vou falar com a loja até dia 20')")
      await pg.evaluate("__fala('isso aqui ainda está sendo',false)"); await pg.wait_for_timeout(200)
      await ok("transcrição aparece", await pg.locator(".line:not(.int)").count()==4); await ok("falante trocado", "Carla" in await pg.inner_text(".line:nth-child(2) b"))
      await ok("texto provisório", await pg.locator(".line.int").count()==1)
      await pg.screenshot(path=str(OUT/f"{tag}-2 sala.png"))
      await pg.click("#bmic"); await ok("mic desliga", "desligado" in await pg.inner_text("#aistatus")); await pg.click("#bmic")
      await pg.click("#bend"); await pg.wait_for_timeout(300)
      await ok("ata: 1 decisão", "Decisões (1)" in await pg.inner_text("#pbody")); await ok("ata: 2 tarefas", "Tarefas (2)" in await pg.inner_text("#pbody"))
      v=await pg.eval_on_selector_all("[data-f=quem]","e=>e.map(x=>x.value)"); await ok("responsáveis "+str(v), v==["Diego","Carla"])
      pz=await pg.eval_on_selector_all("[data-f=prazo]","e=>e.map(x=>x.value)"); await ok("prazos "+str(pz), pz==["2026-12-18","2026-12-20"])
      await pg.click("[data-ok]"); await pg.screenshot(path=str(OUT/f"{tag}-3 ata.png"))
      async with pg.expect_download() as d: await pg.click("#dl")
      await ok("baixa ata", (await d.value).suggested_filename.startswith("ata-"))
      await pg.click(".tabs button[data-t=av]"); await pg.click(".stars button >> nth=3"); await pg.fill("#obs","ok"); await pg.screenshot(path=str(OUT/f"{tag}-4 avaliar.png"))
      async with pg.expect_download() as d: await pg.click("#dl")
      await ok("baixa relatório", (await d.value).suggested_filename.startswith("relatorio"))
      await ok("sem erros", not errs); errs and res.append(str(errs[:3]))
    await b.close()
asyncio.run(m()); print("\n".join(res)); sys.exit(1 if any(not r.startswith("OK") for r in res) else 0)
