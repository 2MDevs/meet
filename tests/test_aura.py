"""Teste da AURA (a IA responde por voz quando ouve o nome dela), com fala e voz simuladas.
Uso: python tests/test_aura.py"""
import sys, asyncio, os
from pathlib import Path
from playwright.async_api import async_playwright
RAIZ=Path(__file__).resolve().parent.parent
IDX=(RAIZ/"prototipo"/"index.html").as_uri(); TR=(RAIZ/"prototipo"/"teste-transcricao.html").as_uri()
OUT=RAIZ/"tests"/"capturas"; OUT.mkdir(exist_ok=True); res=[]
CHROME=os.environ.get("CHROME")
MOCK="""
window.SpeechRecognition=class{constructor(){this.lang='';this.rodando=false;window.__rec=this;(window.__recs=window.__recs||[]).push(this)}start(){this.rodando=true;setTimeout(()=>this.onstart&&this.onstart(),20)}stop(){this.rodando=false;setTimeout(()=>this.onend&&this.onend(),20)}};
window.__fala=(t,fin=true)=>{const r=window.__rec;const res=[{transcript:t,confidence:.9}];res.isFinal=fin;r.onresult({resultIndex:0,results:[res]})};
window.__falas=[];
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak(u){window.__falas.push(u.text);window.__falandoAgora=true;setTimeout(()=>{window.__falandoAgora=false;u.onend&&u.onend()},300)},cancel(){},getVoices(){return[]}}});
"""
async def m():
  async with async_playwright() as p:
    b=await p.chromium.launch(**({"executable_path":CHROME} if CHROME else {}),args=["--no-sandbox","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
    async def ok(n,c): res.append(("OK " if c else "FALHOU ")+n)
    # ---------- sala do protótipo ----------
    for W,H,tag in [(1440,900,"pc"),(390,844,"cel")]:
      pg=await b.new_page(viewport={"width":W,"height":H}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
      await pg.add_init_script(MOCK); await pg.goto(IDX); await pg.evaluate("localStorage.clear();sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
      await pg.click("text=Entrar com a conta de exemplo"); await pg.wait_for_timeout(300)
      await pg.evaluate("S.tela='live';render()"); await pg.wait_for_timeout(300)
      await ok(tag+": AURA aparece na sala", await pg.locator(".aura").count()==1)
      await pg.click(".aura [data-a=abrir]"); await ok(tag+": AURA mostra como perguntar", "AURA, qual o prazo" in await pg.inner_text(".aura"))
      await pg.click(".aura [data-a=exemplo]"); await pg.wait_for_timeout(100)
      txt=await pg.inner_text(".aura")
      await ok(tag+": pergunta transcrita", "motivo do atraso do iFood" in txt)
      await ok(tag+": responde sobre o prazo do iFood", "Ainda não foi definido um prazo para “Levantar causa do atraso iFood”" in txt and "sem responsável" in txt)
      await ok(tag+": cita a reunião", "Bruno" in txt)
      await ok(tag+": tarefa de referência", await pg.locator(".aura-ref:has-text('T-316')").count()==1)
      falas=await pg.evaluate("__falas"); await ok(tag+": fala em voz alta", len(falas)==1 and "prazo" in falas[0])
      await ok(tag+": mostra que está falando", "falando" in await pg.inner_text(".aura-t small"))
      await pg.screenshot(path=str(OUT/f"aura-{tag}-1 sala.png"))
      await pg.wait_for_timeout(400)
      # escuta de verdade (simulada): só responde quando ouve o nome
      await pg.click(".aura [data-a=ouvir]"); await pg.wait_for_timeout(100)
      await pg.evaluate("__fala('vamos falar do cardápio sazonal')"); await ok(tag+": sem o nome ela não responde", len(await pg.evaluate("__falas"))==1)
      await pg.evaluate("__fala('Aura, quem é o responsável pelo kit de comunicação?')"); await pg.wait_for_timeout(100)
      falas=await pg.evaluate("__falas"); await ok(tag+": ouve o nome e responde", len(falas)==2 and "Carla" in falas[1])
      await ok(tag+": para de ouvir enquanto fala", not await pg.evaluate("window.__rec.rodando"))
      await pg.wait_for_timeout(500); await ok(tag+": volta a ouvir depois", await pg.evaluate("window.__rec.rodando"))
      await pg.evaluate("__fala('qual o prazo da planilha de custos, áurea?')"); await pg.wait_for_timeout(100)
      falas=await pg.evaluate("__falas"); await ok(tag+": nome no fim e escrito errado", len(falas)==3 and "10 de dezembro" in falas[2])
      await pg.wait_for_timeout(400)
      await pg.evaluate("__fala('AURA, como está a decoração da festa?')"); await pg.wait_for_timeout(100)
      await ok(tag+": diz quando não acha", "Não encontrei" in (await pg.evaluate("__falas"))[-1])
      await pg.wait_for_timeout(400)
      if tag=="pc":
        await pg.click(".aura [data-a=exemplo]"); await pg.wait_for_timeout(400)
        await pg.locator(".aura-ref:has-text('T-316')").last.click(); await pg.wait_for_timeout(200)
        await ok(tag+": referência abre o assunto", "iFood" in await pg.inner_text(".h2"))
      await ok(tag+": sem erros JS", not errs); errs and res.append(str(errs[:3]))
      await pg.close()
    # ---------- teste real de transcrição ----------
    pg=await b.new_page(viewport={"width":1440,"height":900}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.on("dialog",lambda d:asyncio.ensure_future(d.accept()))
    await pg.add_init_script(MOCK); await pg.goto(TR); await pg.evaluate("localStorage.clear()")
    await pg.fill("#nome","Fábio"); await pg.check("#aceite"); await pg.click("#entrar"); await pg.wait_for_timeout(500)
    await ok("transcrição: explica como chamar a AURA", "AURA" in await pg.inner_text("#pbody"))
    await pg.evaluate("__fala('Diego, você prepara as artes da campanha até sexta')")
    await pg.evaluate("__fala('AURA, qual o prazo das artes da campanha?')"); await pg.wait_for_timeout(100)
    await ok("transcrição: resposta da AURA entra na transcrição", await pg.locator(".line.aura").count()==1)
    t=await pg.inner_text(".line.aura")
    await ok("transcrição: usa a tarefa desta reunião", "Diego" in t and "Esta reunião" in t)
    await ok("transcrição: fala em voz alta", len(await pg.evaluate("__falas"))==1)
    await ok("transcrição: não transcreve a própria voz", "respondendo" in await pg.inner_text("#aistatus"))
    await pg.wait_for_timeout(500); await ok("transcrição: volta a ouvir", "ouvindo" in await pg.inner_text("#aistatus"))
    await pg.evaluate("__fala('AURA, qual o prazo para entender o motivo do atraso do iFood?')"); await pg.wait_for_timeout(100)
    await ok("transcrição: acha tarefas da empresa", "T-316" in await pg.inner_text(".line.aura >> nth=1"))
    await pg.screenshot(path=str(OUT/"aura-transcricao.png"))
    await pg.wait_for_timeout(400); await pg.click("#bend"); await pg.wait_for_timeout(300)
    await ok("transcrição: ata não vira tarefa da AURA", "Tarefas (1)" in await pg.inner_text("#pbody"))
    await ok("transcrição: sem erros JS", not errs); errs and res.append(str(errs[:3]))
    await b.close()
try: asyncio.run(m())
except Exception as e: res.append("PAROU: "+str(e).splitlines()[0])
print("\n".join(res))
sys.exit(1 if any(not r.startswith("OK") for r in res) else 0)
