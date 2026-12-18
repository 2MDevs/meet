"""Teste da AURA (a IA responde por voz quando ouve o nome dela), com fala, voz e Gemini simulados.
Sobe a API do site (deploy/meet-api.py) e um Gemini falso, e confere que todos da sala ouvem a resposta.
Uso: python tests/test_aura.py"""
import sys, asyncio, os, json, threading, subprocess, tempfile, time, base64, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler, BaseHTTPRequestHandler
from playwright.async_api import async_playwright
RAIZ=Path(__file__).resolve().parent.parent
IDX=(RAIZ/"prototipo"/"index.html").as_uri(); TR=(RAIZ/"prototipo"/"teste-transcricao.html").as_uri()
OUT=RAIZ/"tests"/"capturas"; OUT.mkdir(exist_ok=True); res=[]
CHROME=os.environ.get("CHROME")
API_PORT, SITE_PORT, GEM_PORT = 18787, 18080, 18999
MOCK="""
window.SpeechRecognition=class{constructor(){this.lang='';this.rodando=false;window.__rec=this}start(){this.rodando=true;setTimeout(()=>this.onstart&&this.onstart(),20)}stop(){this.rodando=false;setTimeout(()=>this.onend&&this.onend(),20)}};
window.__fala=(t,fin=true)=>{const r=window.__rec;const res=[{transcript:t,confidence:.9}];res.isFinal=fin;r.onresult({resultIndex:0,results:[res]})};
window.__falas=[];window.__audios=[];
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speak(u){window.__falas.push(u.text);setTimeout(()=>{u.onend&&u.onend()},300)},cancel(){},getVoices(){return[]}}});
window.Audio=class{constructor(src){this.src=src;window.__audios.push(src)}play(){setTimeout(()=>this.onended&&this.onended(),300);return Promise.resolve()}pause(){}};
"""
# ---------- Gemini falso: devolve um áudio PCM pequeno ----------
pedidos_gemini=[]
class Gem(BaseHTTPRequestHandler):
  def do_POST(self):
    d=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); pedidos_gemini.append((self.path,self.headers.get("x-goog-api-key"),d))
    corpo=json.dumps({"candidates":[{"content":{"parts":[{"inlineData":{"mimeType":"audio/L16;codec=pcm;rate=24000","data":base64.b64encode(b"\0\0"*2400).decode()}}]}}]}).encode()
    self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(corpo))); self.end_headers(); self.wfile.write(corpo)
  def log_message(self,*a): pass
# ---------- site: arquivos do protótipo + /api/ repassado para a API (como o nginx faz) ----------
class Site(SimpleHTTPRequestHandler):
  def __init__(self,*a,**k): super().__init__(*a,directory=str(RAIZ/"prototipo"),**k)
  def _api(self,metodo):
    n=int(self.headers.get("Content-Length") or 0); corpo=self.rfile.read(n) if n else None
    req=urllib.request.Request(f"http://127.0.0.1:{API_PORT}{self.path}",data=corpo,method=metodo,headers={"Content-Type":self.headers.get("Content-Type","application/json"),"X-Real-IP":self.headers.get("User-Agent","")[:20]})
    try: r=urllib.request.urlopen(req,timeout=30); code=r.status; dados=r.read(); tipo=r.headers.get("Content-Type")
    except urllib.error.HTTPError as e: code=e.code; dados=e.read(); tipo=e.headers.get("Content-Type")
    self.send_response(code); self.send_header("Content-Type",tipo or "application/json"); self.send_header("Content-Length",str(len(dados))); self.end_headers(); self.wfile.write(dados)
  def do_GET(self):
    if self.path.startswith("/api/"): return self._api("GET")
    super().do_GET()
  def do_POST(self):
    if self.path.startswith("/api/"): return self._api("POST")
    self.send_error(404)
  def log_message(self,*a): pass

async def sala(b,ua):
  """Abre o site, entra com a conta de exemplo e vai para a sala da Reunião Geral."""
  ctx=await b.new_context(viewport={"width":1440,"height":900},user_agent=ua); pg=await ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
  await pg.add_init_script(MOCK); await pg.goto(f"http://127.0.0.1:{SITE_PORT}/index.html"); await pg.evaluate("localStorage.clear();sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
  await pg.click("text=Entrar com a conta de exemplo"); await pg.wait_for_timeout(300)
  await pg.click(".vch"); await pg.wait_for_timeout(800)
  return pg,errs

async def m():
  tmp=tempfile.mkdtemp(); env_arq=Path(tmp)/"aura.env"; env_arq.write_text("GEMINI_API_KEY=chave-de-teste\nGEMINI_TTS_VOZ=Kore\n")
  # edge-tts e Piper falsos (o de verdade precisa de internet): gravam um áudio e anotam o pedido
  venv=Path(tmp)/"venv"; (venv/"bin").mkdir(parents=True); (Path(tmp)/"piper").mkdir()
  falso=lambda nome,ext: f"""#!/usr/bin/env python3
import sys,os
a=sys.argv; open(os.path.join('{tmp}','{nome}.log'),'a').write(' '.join(a[1:])+'\\n')
if os.path.exists(os.path.join('{tmp}','{nome}.falha')): sys.exit(1)
out=a[a.index('{'--write-media' if nome=='edge' else '-f'}')+1]; open(out,'wb').write(b'{'ID3' if ext=='mp3' else 'RIFF'}'+b'0'*3000)
"""
  (venv/"bin"/"edge-tts").write_text(falso("edge","mp3")); (venv/"bin"/"python").write_text(falso("piper","wav"))
  for f in ("edge-tts","python"): os.chmod(venv/"bin"/f,0o755)
  (Path(tmp)/"piper"/"pt_BR-faber-medium.onnx").write_text("x")
  api=subprocess.Popen([sys.executable,str(RAIZ/"deploy"/"meet-api.py")],env={**os.environ,"PORT":str(API_PORT),"STATE_DIR":tmp,"AURA_ENV":str(env_arq),"GEMINI_BASE":f"http://127.0.0.1:{GEM_PORT}"})
  for srv,porta in [(Gem,GEM_PORT),(Site,SITE_PORT)]:
    h=ThreadingHTTPServer(("127.0.0.1",porta),srv); threading.Thread(target=h.serve_forever,daemon=True).start()
  time.sleep(0.8)
  try:
   async with async_playwright() as p:
    b=await p.chromium.launch(**({"executable_path":CHROME} if CHROME else {}),args=["--no-sandbox","--allow-file-access-from-files","--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
    async def ok(n,c): res.append(("OK " if c else "FALHOU ")+n)
    # ---------- sala nova, sem servidor (arquivo aberto direto, como na prévia) ----------
    for W,H,tag in [(1440,900,"pc"),(390,844,"cel")]:
      pg=await b.new_page(viewport={"width":W,"height":H}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
      await pg.add_init_script(MOCK); await pg.goto(IDX); await pg.evaluate("localStorage.clear();sessionStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(300)
      await pg.click("text=Entrar com a conta de exemplo"); await pg.wait_for_timeout(300)
      await pg.evaluate("S.tela='live';render()"); await pg.wait_for_timeout(300)
      await ok(tag+": sala nova com palco", await pg.locator(".stage").count()==1)
      await ok(tag+": a IA se chama AURA", "AURA" in await pg.inner_text(".tile.ai") and "AURA" in await pg.inner_text(".aiph"))
      await ok(tag+": AURA mostra como perguntar", "AURA, qual o prazo" in await pg.inner_text(".aura-box"))
      await ok(tag+": avisa que sem servidor só você ouve", "só você ouve" in await pg.inner_text(".aura-box"))
      await ok(tag+": AURA aparece como participante, com o microfone fechado", await pg.locator(".tile.ai .tmute").count()==1 and await pg.locator(".tile.ai .tspk").count()==0)
      if tag=="pc": await ok(tag+": AURA na lista da sala, mutada", await pg.locator(".vaura:has-text('AURA') i[title='Microfone fechado']").count()==1)
      await ok(tag+": câmera da AURA começa desligada", await pg.locator(".tile.ai canvas.aura-cam").count()==0 and not await pg.evaluate("AURA.camera"))
      await pg.click(".aura-box button:has-text('Exemplo')"); await pg.wait_for_timeout(150)
      await ok(tag+": ela liga a câmera sozinha quando vai falar", await pg.locator(".tile.ai.cam canvas.aura-cam").count()==1)
      await ok(tag+": para falar ela abre o microfone", await pg.locator(".tile.ai.talk .tspk").count()==1 and await pg.locator(".tile.ai .tmute").count()==0)
      if tag=="pc": await ok(tag+": na lista da sala aparece falando", await pg.locator(".vaura i[title='Falando']").count()==1)
      txt=await pg.inner_text(".aura-box")
      await ok(tag+": pergunta aparece", "motivo do atraso do iFood" in txt)
      await ok(tag+": responde sobre o prazo do iFood", "ainda não foi definido um prazo para “Levantar causa do atraso iFood”" in txt and "sem responsável" in txt and "Bruno" in txt)
      await ok(tag+": tarefa de referência", await pg.locator(".aura-box .aura-ref:has-text('T-316')").count()==1)
      falas=await pg.evaluate("__falas"); await ok(tag+": fala em voz alta (voz do navegador)", len(falas)==1 and "prazo" in falas[0])
      await ok(tag+": a bolinha da AURA mostra que ela está falando", await pg.locator(".tile.ai.fala").count()==1)
      await pg.screenshot(path=str(OUT/f"aura-{tag}-1 sala.png"))
      await pg.wait_for_timeout(450)
      await ok(tag+": depois de falar fecha o microfone de novo", await pg.locator(".tile.ai .tmute").count()==1 and await pg.locator(".tile.ai.talk").count()==0)
      await ok(tag+": ouve o tempo todo sem precisar clicar", await pg.evaluate("!!window.__rec && window.__rec.rodando") and "ouvindo o tempo todo" in await pg.inner_text(".aura-st"))
      await pg.evaluate("__fala('vamos falar do cardápio sazonal')"); await ok(tag+": sem o nome ela não responde", len(await pg.evaluate("__falas"))==1)
      await pg.evaluate("__fala('Aura, quem é o responsável pelo kit de comunicação?')"); await pg.wait_for_timeout(150)
      falas=await pg.evaluate("__falas"); await ok(tag+": ouve o nome e responde", len(falas)==2 and "Carla" in falas[1])
      await ok(tag+": para de ouvir enquanto fala", not await pg.evaluate("window.__rec.rodando"))
      await pg.wait_for_timeout(500); await ok(tag+": volta a ouvir depois", await pg.evaluate("window.__rec.rodando"))
      await pg.evaluate("__fala('qual o prazo da planilha de custos, áurea?')"); await pg.wait_for_timeout(150)
      falas=await pg.evaluate("__falas"); await ok(tag+": nome no fim e escrito errado", len(falas)==3 and "10 de dezembro" in falas[2])
      await pg.wait_for_timeout(450)
      await pg.evaluate("__fala('AURA, como está a decoração da festa?')"); await pg.wait_for_timeout(150)
      await ok(tag+": diz quando não acha", "não encontrei" in (await pg.evaluate("__falas"))[-1])
      await pg.wait_for_timeout(450)
      await pg.evaluate("__fala('Bom dia, Aura!')"); await pg.wait_for_timeout(150)
      f=(await pg.evaluate("__falas"))[-1]; await ok(tag+": cumprimenta de volta pelo nome", "Fábio" in f and "acompanhando a reunião com vocês" in f and ("Bom dia" in f or "Boa tarde" in f or "Boa noite" in f))
      await pg.wait_for_timeout(450)
      await pg.evaluate("__fala('AURA, o que foi decidido?')"); await pg.wait_for_timeout(150)
      f=(await pg.evaluate("__falas"))[-1]; await ok(tag+": lê a transcrição e diz o que foi decidido", "toda a rede" in f and "Ana" in f)
      await pg.wait_for_timeout(450)
      await pg.evaluate("__fala('obrigado aura')"); await pg.wait_for_timeout(150)
      await ok(tag+": responde ao obrigado", "Imagina, Fábio" in (await pg.evaluate("__falas"))[-1])
      await pg.wait_for_timeout(450)
      await pg.evaluate("__fala('AURA, o que a gente falou?')"); await pg.wait_for_timeout(150)
      await ok(tag+": resume o que foi falado, incluindo o que acabou de ouvir", "cardápio sazonal" in (await pg.evaluate("__falas"))[-1])
      await pg.wait_for_timeout(450)
      await pg.click(".cc[aria-label='Desligar microfone']"); await pg.wait_for_timeout(150)
      await ok(tag+": microfone desligado, ela não ouve", not await pg.evaluate("window.__rec.rodando") and "desligado" in await pg.inner_text(".aura-st"))
      await pg.click(".cc[aria-label='Ligar microfone']"); await pg.wait_for_timeout(150)
      await ok(tag+": microfone ligado de novo, volta a ouvir", await pg.evaluate("window.__rec.rodando"))
      await pg.click(".aitabs button:has-text('Transcrição')"); t=await pg.inner_text(".trl")
      await ok(tag+": perguntas e respostas entram na transcrição", t.count("pergunta à AURA")==8 and t.count("respondeu em voz")==8 and "Vamos falar do cardápio sazonal" in t)
      await pg.wait_for_timeout(450); n=len(await pg.evaluate("__falas"))
      await pg.evaluate("__fala('kkkkkkk')"); await pg.wait_for_timeout(150)
      f=await pg.evaluate("__falas"); await ok(tag+": ri junto quando o pessoal ri", len(f)==n+1 and ("rá rá rá" in f[-1] or "rê rê rê" in f[-1]))
      await ok(tag+": a risada aparece na transcrição", "riu junto" in await pg.inner_text(".trl"))
      await pg.wait_for_timeout(450); await pg.evaluate("__fala('hahaha')"); await pg.wait_for_timeout(150)
      await ok(tag+": não ri toda hora (espera 45 s)", len(await pg.evaluate("__falas"))==n+1)
      await pg.evaluate("__fala('Aura, conta uma piada')"); await pg.wait_for_timeout(150)
      f=(await pg.evaluate("__falas"))[-1]; await ok(tag+": conta piada de pizza", "rá rá rá" in f and ("pizza" in f or "calabresa" in f))
      await pg.wait_for_timeout(450)
      await pg.screenshot(path=str(OUT/f"aura-{tag}-2 transcricao.png"))
      # ---------- câmera da AURA ----------
      await pg.click(".aitabs button:has-text('Agora')")
      await pg.wait_for_timeout(300); await pg.screenshot(path=str(OUT/f"aura-{tag}-3 camera.png"))
      await ok(tag+": a foto ganha vida (o quadro muda sozinho)", await pg.evaluate("""(async()=>{const c=document.querySelector('canvas.aura-cam');const a=c.toDataURL();await new Promise(r=>setTimeout(r,400));return c.toDataURL()!==a})()"""))
      dif=await pg.evaluate("""(()=>{const c=document.createElement('canvas');c.width=640;c.height=480;const g=c.getContext('2d');const R=AURA._rosto;
        const reg=(x,y,w,h)=>g.getImageData(x,y,w,h).data;const d=(a,b)=>{let s=0;for(let i=0;i<a.length;i+=4)s+=Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2]);return s/(a.length/4)};
        AURA.desenharQuadro(c,100000);const [ex,ey]=R.olhos[0];const aberto=reg(ex-30,ey-14,60,28),cab=reg(20,20,60,60);
        AURA.desenharQuadro(c,100070);return {olho:d(aberto,reg(ex-30,ey-14,60,28)),fundo:d(cab,reg(20,20,60,60))}})()""")
      await ok(tag+": ela pisca", dif["olho"]>12 and dif["olho"]>dif["fundo"]*3)
      await pg.evaluate("__fala('Aura, qual o prazo da planilha de custos?')"); await pg.wait_for_timeout(60)
      boca=await pg.evaluate("""(()=>{const c=document.createElement('canvas');c.width=640;c.height=480;const g=c.getContext('2d');const [bx,by]=AURA._rosto.boca;
        const reg=()=>g.getImageData(bx-40,by-10,80,40).data;let t0=200000;AURA.desenharQuadro(c,t0);const ref=reg();let m=0;
        for(let k=0;k<12;k++){const t=t0+(0.25+k)/4.2*1000;AURA.desenharQuadro(c,t);const a=reg();let s=0;for(let i=0;i<a.length;i+=4)s+=Math.abs(a[i]-ref[i]);m=Math.max(m,s/(a.length/4))}return m})()""")
      await ok(tag+": a boca mexe enquanto ela fala", boca>15)
      await pg.wait_for_timeout(500)
      await pg.evaluate("__fala('Aura, desliga a câmera')"); await pg.wait_for_timeout(150)
      await ok(tag+": desliga a câmera por voz", await pg.locator(".tile.ai canvas.aura-cam").count()==0 and "desliguei minha câmera" in (await pg.evaluate("__falas"))[-1])
      await pg.wait_for_timeout(500); await pg.evaluate("__fala('Aura, quem é o responsável pelo kit de comunicação?')"); await pg.wait_for_timeout(150)
      await ok(tag+": depois de desligada não liga sozinha de novo", await pg.locator(".tile.ai canvas.aura-cam").count()==0)
      await pg.wait_for_timeout(500); await pg.click(".tile.ai"); await pg.wait_for_timeout(200)
      await ok(tag+": clicar na AURA abre o menu com a foto", await pg.locator(".aura-mfoto img").count()==1)
      await pg.click("button:has-text('Ligar a câmera da AURA')"); await pg.wait_for_timeout(200)
      await ok(tag+": qualquer um liga a câmera dela pelo menu", await pg.locator(".tile.ai canvas.aura-cam").count()==1)
      await pg.wait_for_timeout(300); await pg.evaluate("__fala('Aura, liga a câmera')"); await pg.wait_for_timeout(300)
      dbg=await pg.evaluate("[__falas.slice(-1),AURA.camera,AURA._estado.estado]")
      await ok(tag+": liga a câmera por voz", ("câmera" in dbg[0][0] or "me ver" in dbg[0][0]) and dbg[1])
      await pg.wait_for_timeout(500)
      await pg.click(".aitabs button:has-text('Transcrição')")
      if tag=="pc":
        await pg.locator(".trl .aura-ref:has-text('T-316')").first.click(); await pg.wait_for_timeout(200)
        await ok(tag+": referência abre o assunto", "iFood" in await pg.inner_text(".h2"))
      await ok(tag+": sem erros JS", not errs); errs and res.append(str(errs[:3]))
      await pg.close()
    # ---------- site no ar (com a API): todos da sala ouvem, com a voz do Gemini ----------
    a,ea=await sala(b,"pessoa-A"); c,ec=await sala(b,"pessoa-B")
    await ok("servidor: avisa que todos ouvem", "Todos da sala ouvem" in await a.inner_text(".aura-box"))
    await a.click(".aura-box button:has-text('Exemplo')"); await a.wait_for_timeout(2500)
    au_a=await a.evaluate("__audios"); au_c=await c.evaluate("__audios")
    await ok("servidor: quem perguntou ouve a voz do Gemini", len(au_a)==1 and au_a[0].startswith("api/aura/audio/"))
    await ok("servidor: a outra pessoa da sala também ouve", au_c==au_a)
    await ok("servidor: a câmera da AURA liga para todos", await c.locator(".tile.ai canvas.aura-cam").count()==1)
    await a.evaluate("AURA._cam(false)"); await a.wait_for_timeout(2000)
    await ok("servidor: desligou para um, desliga para todos", await c.locator(".tile.ai canvas.aura-cam").count()==0)
    await c.evaluate("AURA._cam(true)"); await c.wait_for_timeout(2000)
    await ok("servidor: qualquer um liga a câmera dela", await a.locator(".tile.ai canvas.aura-cam").count()==1)
    d,ed=await sala(b,"pessoa-D"); await d.wait_for_timeout(800)
    await ok("servidor: quem chega depois já vê a câmera ligada", await d.locator(".tile.ai canvas.aura-cam").count()==1)
    await d.screenshot(path=str(OUT/"aura-servidor-camera.png")); await d.close()
    await ok("servidor: a resposta aparece para a outra pessoa", "Levantar causa do atraso iFood" in await c.inner_text(".aura-box") and "Fábio" in await c.inner_text(".aura-box"))
    await ok("servidor: pediu a voz ao Gemini uma vez só, com a chave do servidor", len(pedidos_gemini)==1 and pedidos_gemini[0][1]=="chave-de-teste" and "Kore" in json.dumps(pedidos_gemini[0][2]))
    await ok("servidor: não usou a voz do navegador", await a.evaluate("__falas.length")==0 and await c.evaluate("__falas.length")==0)
    r=urllib.request.urlopen(f"http://127.0.0.1:{SITE_PORT}/{au_a[0]}"); wav=r.read(); await ok("servidor: áudio WAV válido", wav[:4]==b"RIFF" and r.headers["Content-Type"]=="audio/wav")
    await c.screenshot(path=str(OUT/"aura-servidor-outra-pessoa.png"))
    await a.evaluate("__fala('precisamos rever o preço da pizza de calabresa')"); await a.wait_for_timeout(2000)
    await c.click(".aitabs button:has-text('Transcrição')"); await ok("servidor: o que um fala entra na transcrição do outro", "rever o preço da pizza" in await c.inner_text(".trl"))
    await c.evaluate("__fala('Aura, o que a gente falou?')"); await c.wait_for_timeout(2500)
    await ok("servidor: a AURA lê a transcrição de todos", "pizza de calabresa" in (await c.inner_text(".trl")).split("respondeu em voz")[-1])
    await c.click(".aitabs button:has-text('Agora')")
    async def perguntar():
      await a.wait_for_timeout(2300); await a.click(".aura-box button:has-text('Exemplo')"); await a.wait_for_timeout(2500)
    # sem chave do Gemini: voz grátis do edge-tts (Francisca), para todos
    env_arq.write_text(""); await perguntar()
    au_a=await a.evaluate("__audios"); au_c=await c.evaluate("__audios")
    await ok("grátis: sem chave usa o edge-tts para todos", len(au_a)==3 and au_a[2].endswith(".mp3") and au_c==au_a)
    await ok("grátis: voz Francisca em português, mais doce", "pt-BR-FranciscaNeural" in (Path(tmp)/"edge.log").read_text() and "--pitch=+8Hz" in (Path(tmp)/"edge.log").read_text())
    r=urllib.request.urlopen(f"http://127.0.0.1:{SITE_PORT}/{au_a[2]}"); await ok("grátis: serve o MP3", r.headers["Content-Type"]=="audio/mpeg" and r.read()[:3]==b"ID3")
    await ok("grátis: avisa que é voz natural", "voz natural" in await a.inner_text(".aura-box"))
    # edge-tts fora do ar: o Piper (na própria VPS) assume
    (Path(tmp)/"edge.falha").write_text("1"); await perguntar()
    au_a=await a.evaluate("__audios"); await ok("reserva: se o edge-tts falha, usa o Piper", len(au_a)==4 and au_a[3].endswith(".wav") and "pt_BR-faber-medium" in (Path(tmp)/"piper.log").read_text())
    # quem saiu da sala não ouve mais; sem nenhuma voz no servidor, usa a do navegador
    await c.click(".cc.end"); await c.wait_for_timeout(300)
    (Path(tmp)/"piper.falha").write_text("1"); await perguntar()
    await ok("sem voz no servidor: usa a voz do navegador", await a.evaluate("__falas.length")==1)
    await ok("servidor: quem saiu da sala não ouve", await c.evaluate("__falas.length")==0 and len(await c.evaluate("__audios"))==4)
    # ---------- vídeos da AURA: parada (verde), falando (azul) e rindo (vermelho), servidos só neste teste ----------
    vids={}
    for nome,cor in [("parada","green"),("falando","blue"),("rindo","red")]:
      arq=Path(tmp)/f"{nome}.mp4"
      subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"color=c={cor}:s=320x180:d=2:r=15","-c:v","libvpx-vp9","-pix_fmt","yuv420p",str(arq)],check=True)
      vids[nome]=arq.read_bytes()
    ctx=await b.new_context(viewport={"width":1440,"height":900},user_agent="pessoa-V"); v=await ctx.new_page(); ev_=[]; v.on("pageerror",lambda e:ev_.append(str(e)))
    async def servir(route):
      nome=route.request.url.rsplit("/",1)[-1][:-4]; await route.fulfill(status=200,body=vids[nome],headers={"Content-Type":"video/mp4"})
    await v.route("**/aura/*.mp4",servir)
    await v.add_init_script(MOCK); await v.goto(f"http://127.0.0.1:{SITE_PORT}/index.html"); await v.evaluate("localStorage.clear();sessionStorage.clear()"); await v.reload(); await v.wait_for_timeout(300)
    await v.click("text=Entrar com a conta de exemplo"); await v.wait_for_timeout(300); await v.click(".vch"); await v.wait_for_timeout(800)
    await v.evaluate("AURA._cam(true)"); await v.wait_for_timeout(1200)
    cor="""(()=>{const c=document.querySelector('canvas.aura-cam');const d=c.getContext('2d').getImageData(320,240,1,1).data;return [d[0],d[1],d[2]]})()"""
    px=await v.evaluate(cor); await ok("vídeo: com os vídeos, ela aparece no vídeo parada", (await v.evaluate("AURA._video()"))["tem"] and px[1]>90 and px[0]<60 and px[2]<60)
    await v.wait_for_timeout(2200); await v.click(".aura-box button:has-text('Exemplo')")
    try: await v.wait_for_function("AURA._video().clipe==='falando'",timeout=4000); fal=True
    except Exception: fal=False
    await ok("vídeo: troca para o vídeo falando quando ela fala", fal)
    await v.wait_for_timeout(250); px=await v.evaluate(cor); await ok("vídeo: o quadro mostra o vídeo falando", px[2]>120 and px[1]<80)
    await v.wait_for_function("AURA._video().clipe==='parada'",timeout=5000); await v.wait_for_timeout(400)
    px=await v.evaluate(cor); await ok("vídeo: volta para o vídeo parada depois", px[1]>90 and px[2]<60)
    await v.wait_for_timeout(2200); await v.evaluate("__fala('kkkkkkk')")
    try: await v.wait_for_function("AURA._video().clipe==='rindo'",timeout=4000); ri=True
    except Exception: ri=False
    await ok("vídeo: quando ri junto usa o vídeo rindo", ri)
    await v.wait_for_timeout(800); await ok("vídeo: sem erros JS", not ev_); ev_ and res.append(str(ev_[:3])); await ctx.close()
    await ok("servidor: sem erros JS", not ea and not ec); (ea or ec) and res.append(str((ea+ec)[:3]))
    # ---------- teste real de transcrição ----------
    pg=await b.new_page(viewport={"width":1440,"height":900}); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.on("dialog",lambda d:asyncio.ensure_future(d.accept()))
    await pg.add_init_script(MOCK); await pg.goto(TR); await pg.evaluate("localStorage.clear()")
    await pg.fill("#nome","Fábio"); await pg.check("#aceite"); await pg.click("#entrar"); await pg.wait_for_timeout(500)
    await ok("transcrição: explica como chamar a AURA", "AURA" in await pg.inner_text("#pbody"))
    await pg.evaluate("__fala('Diego, você prepara as artes da campanha até sexta')")
    await pg.evaluate("__fala('AURA, qual o prazo das artes da campanha?')"); await pg.wait_for_timeout(150)
    await ok("transcrição: resposta da AURA entra na transcrição", await pg.locator(".line.aura").count()==1)
    t=await pg.inner_text(".line.aura"); await ok("transcrição: usa a tarefa desta reunião", "Diego" in t and "Esta reunião" in t)
    await ok("transcrição: fala em voz alta", len(await pg.evaluate("__falas"))==1)
    await ok("transcrição: não transcreve a própria voz", "respondendo" in await pg.inner_text("#aistatus"))
    await pg.wait_for_timeout(500); await ok("transcrição: volta a ouvir", "ouvindo" in await pg.inner_text("#aistatus"))
    await pg.evaluate("__fala('AURA, qual o prazo para entender o motivo do atraso do iFood?')"); await pg.wait_for_timeout(150)
    await ok("transcrição: acha tarefas da empresa", "T-316" in await pg.inner_text(".line.aura >> nth=1"))
    await pg.wait_for_timeout(450); await pg.evaluate("__fala('oi aura, tudo bem?')"); await pg.wait_for_timeout(150)
    await ok("transcrição: cumprimenta de volta", "Tudo ótimo" in await pg.inner_text(".line.aura >> nth=2"))
    await pg.wait_for_timeout(450); await pg.evaluate("__fala('kkkkk')"); await pg.wait_for_timeout(150)
    await ok("transcrição: ri junto", "riu junto" in await pg.inner_text(".line.aura >> nth=3"))
    await pg.wait_for_timeout(450); await pg.click("#bend"); await pg.wait_for_timeout(300)
    await ok("transcrição: ata não vira tarefa da AURA", "Tarefas (1)" in await pg.inner_text("#pbody"))
    await ok("transcrição: sem erros JS", not errs); errs and res.append(str(errs[:3]))
    await b.close()
  finally: api.terminate()
try: asyncio.run(m())
except Exception as e: res.append("PAROU: "+str(e).splitlines()[0])
print("\n".join(res))
sys.exit(1 if any(not r.startswith("OK") for r in res) else 0)
