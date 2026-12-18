#!/usr/bin/env python3
"""API mínima do site (só biblioteca padrão do Python).
GET  /api/versao                 -> estado da atualização (versao.json)
POST /api/atualizar              -> verifica o GitHub agora e atualiza se houver novidade
POST /api/aura/falar             -> a AURA respondeu: gera a voz e avisa todos da sala
POST /api/sala/fala              -> uma fala transcrita entra na transcrição de todos da sala
POST /api/sala/camera            -> liga/desliga a câmera da AURA para todos da sala
GET  /api/aura/eventos?sala=X&desde=N -> respostas da AURA na sala depois do número N
GET  /api/aura/audio/<id>.mp3|wav -> o áudio de uma resposta
Escuta só em 127.0.0.1; o nginx repassa /api/ para cá.

Voz da AURA, na ordem (a primeira que funcionar):
 1. Gemini, só se houver GEMINI_API_KEY em /etc/meet/aura.env (pago);
 2. edge-tts: vozes neurais do Microsoft Edge, grátis e sem chave (pt-BR-ThalitaNeural);
 3. Piper: voz que roda na própria VPS, grátis e sem internet (pt_BR-faber-medium).
O edge-tts e o Piper são instalados sozinhos pelo deploy/instalar-voz.sh (o atualizar.sh chama).
Se nenhuma funcionar, cada navegador usa a voz do próprio sistema, e todos da sala continuam ouvindo.
Opcional em /etc/meet/aura.env: EDGE_VOZ=pt-BR-AntonioNeural, PIPER_VOZ=..., GEMINI_TTS_VOZ=..., GEMINI_TTS_MODEL=...
"""
import base64, hashlib, json, os, re, struct, subprocess, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

STATE_DIR = os.environ.get("STATE_DIR", "/var/lib/meet")
STATE = STATE_DIR + "/versao.json"
SCRIPT = os.environ.get("UPDATE_SCRIPT", "/opt/meet/deploy/atualizar.sh")
PORT = int(os.environ.get("PORT", "8787"))
ENV_FILE = os.environ.get("AURA_ENV", "/etc/meet/aura.env")
AUDIO_DIR = STATE_DIR + "/aura"
VENV = os.environ.get("AURA_VENV", STATE_DIR + "/venv")
PIPER_DIR = STATE_DIR + "/piper"
INTERVALO = 20  # segundos mínimos entre dois "Verificar agora"
trava, ultimo = threading.Lock(), [0.0]

def estado():
    try:
        with open(STATE) as f: return json.load(f)
    except Exception: return {"erro": "ainda não houve verificação"}

# ---------------- AURA ----------------
def config():
    """Lê a chave a cada uso: dá para colocar ou trocar a chave sem reiniciar nada."""
    c = {"GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""),
         "GEMINI_TTS_MODEL": os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts"),
         "GEMINI_TTS_VOZ": os.environ.get("GEMINI_TTS_VOZ", "Kore"),
         "EDGE_VOZ": os.environ.get("EDGE_VOZ", "pt-BR-ThalitaNeural"),
         "EDGE_TOM": os.environ.get("EDGE_TOM", "+0Hz"), "EDGE_RITMO": os.environ.get("EDGE_RITMO", "-2%"),
         "PIPER_VOZ": os.environ.get("PIPER_VOZ", "pt_BR-faber-medium")}
    try:
        for linha in open(ENV_FILE, encoding="utf-8"):
            m = re.match(r"\s*([A-Z_]+)\s*=\s*['\"]?(.*?)['\"]?\s*$", linha)
            if m and m.group(1) in c and m.group(2): c[m.group(1)] = m.group(2)
    except OSError: pass
    return c

def wav(pcm, taxa=24000):
    """Gemini às vezes devolve PCM sem cabeçalho: embrulha em WAV (mono, 16 bits)."""
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, taxa, taxa * 2, 2, 16)
            + b"data" + struct.pack("<I", len(pcm)) + pcm)

def voz_gemini(texto, c):
    """Devolve os bytes do WAV com a voz do Gemini, ou None se não houver chave ou der erro."""
    if not c["GEMINI_API_KEY"]: return None, "sem chave"
    corpo = {"contents": [{"role": "user", "parts": [{"text": texto,
               "speech_metadata": {"style": "mulher jovem, colega de reunião simpática e profissional, voz natural e calorosa, sorrindo ao falar, português do Brasil, sem soar robótica"}}]}],
             "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": c["GEMINI_TTS_VOZ"]}}}}
    req = urllib.request.Request(
        f"{os.environ.get('GEMINI_BASE', 'https://generativelanguage.googleapis.com')}/v1beta/models/{c['GEMINI_TTS_MODEL']}:generateContent",
        data=json.dumps(corpo).encode(), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": c["GEMINI_API_KEY"]})
    try:
        with urllib.request.urlopen(req, timeout=25) as r: dados = json.load(r)
        parte = dados["candidates"][0]["content"]["parts"][0]["inlineData"]
        audio = base64.b64decode(parte["data"])
        if not audio.startswith(b"RIFF"):
            m = re.search(r"rate=(\d+)", parte.get("mimeType", ""))
            audio = wav(audio, int(m.group(1)) if m else 24000)
        return audio, None
    except Exception as e:
        return None, str(e)[:200]

def rodar(cmd, saida, timeout):
    """Roda um programa de voz que grava o áudio em `saida`; devolve os bytes ou None."""
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
        if r.returncode == 0 and os.path.exists(saida) and os.path.getsize(saida) > 1000:
            with open(saida, "rb") as f: return f.read(), None
        return None, (r.stderr or b"").decode("utf-8", "replace")[-200:] or "sem áudio"
    except Exception as e:
        return None, str(e)[:200]
    finally:
        try: os.remove(saida)
        except OSError: pass

def voz_edge(texto, c):
    exe = VENV + "/bin/edge-tts"
    if not os.path.exists(exe): return None, "edge-tts não instalado"
    saida = tempfile.mktemp(suffix=".mp3")
    return rodar([exe, "--voice", c["EDGE_VOZ"], f"--rate={c['EDGE_RITMO']}", f"--pitch={c['EDGE_TOM']}", "--text", texto, "--write-media", saida], saida, 25)

def voz_piper(texto, c):
    py = VENV + "/bin/python"
    if not os.path.exists(py) or not os.path.exists(f"{PIPER_DIR}/{c['PIPER_VOZ']}.onnx"): return None, "Piper não instalado"
    saida = tempfile.mktemp(suffix=".wav")
    return rodar([py, "-m", "piper_tts", "-m", c["PIPER_VOZ"], "--data-dir", PIPER_DIR, "-f", saida, "--", texto], saida, 40)

def motores(c):
    """Quais vozes estão prontas, na ordem em que a AURA tenta."""
    m = []
    if c["GEMINI_API_KEY"]: m.append(("gemini", voz_gemini, "wav"))
    if os.path.exists(VENV + "/bin/edge-tts"): m.append(("edge", voz_edge, "mp3"))
    if os.path.exists(f"{PIPER_DIR}/{c['PIPER_VOZ']}.onnx"): m.append(("piper", voz_piper, "wav"))
    return m

def gerar_voz(texto):
    """Tenta cada voz na ordem; devolve (bytes, extensão, motor, erros)."""
    erros = []
    for nome, f, ext in motores(config()):
        audio, erro = f(texto, config())
        if audio: return audio, ext, nome, erros
        erros.append(f"{nome}: {erro}")
    return None, None, "navegador", erros

eventos, aura_trava, aura_seq = {}, threading.Lock(), [int(time.time() * 1000) % 10**9]
limite_ip = {}
MAX_SALA, MAX_AUDIOS = 200, 60

def limpar_audios():
    try:
        arqs = sorted((os.path.join(AUDIO_DIR, a) for a in os.listdir(AUDIO_DIR)), key=os.path.getmtime)
        for a in arqs[:-MAX_AUDIOS]: os.remove(a)
    except OSError: pass

def publicar(d, ip):
    sala = re.sub(r"[^a-z0-9_-]", "", str(d.get("sala", "")).lower())[:40]
    texto = str(d.get("texto", "")).strip()[:900]
    if not sala or not texto: return 400, {"erro": "faltou a sala ou o texto"}
    agora = time.time()
    with aura_trava:
        if agora - limite_ip.get(ip, 0) < 2: return 429, {"erro": "aguarde um instante"}
        limite_ip[ip] = agora
    fala = str(d.get("fala") or texto).strip()[:900]
    audio, ext, motor, erros = gerar_voz(fala)
    refs = d.get("refs") if isinstance(d.get("refs"), list) else []
    ev = {"sala": sala, "quem": str(d.get("quem", ""))[:60], "pergunta": str(d.get("pergunta", ""))[:400], "texto": texto,
          "refs": [{k: str(r.get(k, ""))[:120] for k in ("id", "t", "quem", "pz", "st", "asId", "ts")} for r in refs[:4] if isinstance(r, dict)],
          "hora": time.strftime("%H:%M", time.localtime(agora)), "audio": None, "voz": motor, "tipo": "aura"}
    with aura_trava:
        aura_seq[0] += 1; ev["id"] = aura_seq[0]
        if audio:
            os.makedirs(AUDIO_DIR, exist_ok=True)
            with open(f"{AUDIO_DIR}/{ev['id']}.{ext}", "wb") as f: f.write(audio)
            ev["audio"] = f"api/aura/audio/{ev['id']}.{ext}"
        lst = eventos.setdefault(sala, []); lst.append(ev); del lst[:-MAX_SALA]
    if audio: limpar_audios()
    return 200, {**ev, **({"erros_voz": erros} if erros else {})}

limite_fala = {}
def publicar_fala(d, ip):
    """Uma fala transcrita no navegador de alguém: entra na transcrição de todos da sala (a AURA lê)."""
    sala = re.sub(r"[^a-z0-9_-]", "", str(d.get("sala", "")).lower())[:40]
    txt = str(d.get("txt", "")).strip()[:600]
    if not sala or not txt: return 400, {"erro": "faltou a sala ou o texto"}
    agora = time.time()
    with aura_trava:
        if agora - limite_fala.get(ip, 0) < 0.4: return 429, {"erro": "aguarde um instante"}
        limite_fala[ip] = agora
        aura_seq[0] += 1
        ev = {"tipo": "fala", "id": aura_seq[0], "sala": sala, "quem": str(d.get("quem", ""))[:60], "txt": txt,
              "hora": time.strftime("%H:%M", time.localtime(agora))}
        lst = eventos.setdefault(sala, []); lst.append(ev); del lst[:-MAX_SALA]
    return 200, ev

cameras, limite_cam = {}, {}
def mudar_camera(d, ip):
    """Câmera da AURA ligada ou desligada: vale para todos da sala."""
    sala = re.sub(r"[^a-z0-9_-]", "", str(d.get("sala", "")).lower())[:40]
    if not sala: return 400, {"erro": "faltou a sala"}
    agora = time.time()
    with aura_trava:
        if agora - limite_cam.get(ip, 0) < 0.5: return 429, {"erro": "aguarde um instante"}
        limite_cam[ip] = agora
        cam = {"ligada": bool(d.get("ligada")), "auto": bool(d.get("auto", True))}
        if len(cameras) > 500 and sala not in cameras: cameras.clear()
        cameras[sala] = cam
        aura_seq[0] += 1
        ev = {"tipo": "camera", "id": aura_seq[0], "sala": sala, "quem": str(d.get("quem", ""))[:60], **cam}
        lst = eventos.setdefault(sala, []); lst.append(ev); del lst[:-MAX_SALA]
    return 200, ev

class H(BaseHTTPRequestHandler):
    def _json(self, code, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers(); self.wfile.write(corpo)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/api/versao": return self._json(200, estado())
        if u.path == "/api/aura/eventos":
            sala = (q.get("sala") or [""])[0]; desde = (q.get("desde") or [""])[0]
            with aura_trava:
                lst = list(eventos.get(sala, [])); ult = aura_seq[0]; cam = cameras.get(sala)
            if not desde.isdigit():
                m = motores(config())
                return self._json(200, {"ultimo": ult, "eventos": [], "voz": m[0][0] if m else "navegador",
                                        "camera": cam or {"ligada": False, "auto": True}})
            return self._json(200, {"ultimo": ult, "eventos": [e for e in lst if e["id"] > int(desde)]})
        m = re.fullmatch(r"/api/aura/audio/(\d+)\.(wav|mp3)", u.path)
        if m:
            try:
                with open(f"{AUDIO_DIR}/{m.group(1)}.{m.group(2)}", "rb") as f: corpo = f.read()
            except OSError: return self._json(404, {"erro": "áudio não encontrado"})
            self.send_response(200); self.send_header("Content-Type", "audio/mpeg" if m.group(2) == "mp3" else "audio/wav")
            self.send_header("Cache-Control", "public, max-age=3600"); self.send_header("Content-Length", str(len(corpo)))
            self.end_headers(); self.wfile.write(corpo); return
        self._json(404, {"erro": "não encontrado"})
    def do_POST(self):
        p = self.path.split("?")[0]
        if p in ("/api/aura/falar", "/api/sala/fala", "/api/sala/camera"):
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 20000: return self._json(413, {"erro": "grande demais"})
                d = json.loads(self.rfile.read(n) or b"{}")
            except Exception: return self._json(400, {"erro": "JSON inválido"})
            ip = self.headers.get("X-Real-IP") or self.client_address[0]
            f = {"/api/aura/falar": publicar, "/api/sala/fala": publicar_fala, "/api/sala/camera": mudar_camera}[p]
            return self._json(*f(d if isinstance(d, dict) else {}, ip))
        if p != "/api/atualizar": return self._json(404, {"erro": "não encontrado"})
        with trava:
            espera = INTERVALO - (time.time() - ultimo[0])
            if espera > 0: return self._json(429, {"erro": f"aguarde {int(espera)+1} s para verificar de novo", **estado()})
            ultimo[0] = time.time()
            try: subprocess.run([SCRIPT, "manual"], timeout=90, check=False)
            except subprocess.TimeoutExpired: return self._json(504, {"erro": "o GitHub demorou para responder", **estado()})
        self._json(200, estado())
    def log_message(self, *a): pass

def marcar_versao():
    """Grava qual versão deste arquivo está rodando; o atualizar.sh reinicia a API quando o arquivo muda."""
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(__file__, "rb") as f: h = hashlib.sha1(f.read()).hexdigest()
        with open(STATE_DIR + "/api.hash", "w") as f: f.write(h)
    except OSError: pass

if __name__ == "__main__":
    marcar_versao()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
