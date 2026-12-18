#!/usr/bin/env python3
"""API mínima do site (só biblioteca padrão do Python).
GET  /api/versao                 -> estado da atualização (versao.json)
POST /api/atualizar              -> verifica o GitHub agora e atualiza se houver novidade
POST /api/aura/falar             -> a AURA respondeu: gera a voz (Gemini TTS) e avisa todos da sala
GET  /api/aura/eventos?sala=X&desde=N -> respostas da AURA na sala depois do número N
GET  /api/aura/audio/<id>.wav    -> o áudio de uma resposta
Escuta só em 127.0.0.1; o nginx repassa /api/ para cá.

Voz profissional: crie /etc/meet/aura.env com a linha GEMINI_API_KEY=sua-chave
(opcional: GEMINI_TTS_MODEL=..., GEMINI_TTS_VOZ=...). Sem a chave, cada navegador
usa a voz do próprio sistema, e todos da sala continuam ouvindo a resposta.
"""
import base64, hashlib, json, os, re, struct, subprocess, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

STATE_DIR = os.environ.get("STATE_DIR", "/var/lib/meet")
STATE = STATE_DIR + "/versao.json"
SCRIPT = os.environ.get("UPDATE_SCRIPT", "/opt/meet/deploy/atualizar.sh")
PORT = int(os.environ.get("PORT", "8787"))
ENV_FILE = os.environ.get("AURA_ENV", "/etc/meet/aura.env")
AUDIO_DIR = STATE_DIR + "/aura"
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
         "GEMINI_TTS_VOZ": os.environ.get("GEMINI_TTS_VOZ", "Kore")}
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

def gerar_voz(texto):
    """Devolve os bytes do WAV com a voz da AURA, ou None se não houver chave ou der erro."""
    c = config()
    if not c["GEMINI_API_KEY"]: return None, "sem chave"
    corpo = {"contents": [{"role": "user", "parts": [{"text": texto,
               "speech_metadata": {"style": "assistente corporativa, voz calma, clara e profissional, português do Brasil"}}]}],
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

eventos, aura_trava, aura_seq = {}, threading.Lock(), [int(time.time() * 1000) % 10**9]
limite_ip = {}
MAX_SALA, MAX_AUDIOS = 40, 60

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
    audio, erro_voz = gerar_voz(texto)
    refs = d.get("refs") if isinstance(d.get("refs"), list) else []
    ev = {"sala": sala, "quem": str(d.get("quem", ""))[:60], "pergunta": str(d.get("pergunta", ""))[:400], "texto": texto,
          "refs": [{k: str(r.get(k, ""))[:120] for k in ("id", "t", "quem", "pz", "st", "asId", "ts")} for r in refs[:4] if isinstance(r, dict)],
          "hora": time.strftime("%H:%M", time.localtime(agora)), "audio": None, "voz": "gemini" if audio else "navegador"}
    with aura_trava:
        aura_seq[0] += 1; ev["id"] = aura_seq[0]
        if audio:
            os.makedirs(AUDIO_DIR, exist_ok=True)
            with open(f"{AUDIO_DIR}/{ev['id']}.wav", "wb") as f: f.write(audio)
            ev["audio"] = f"api/aura/audio/{ev['id']}.wav"
        lst = eventos.setdefault(sala, []); lst.append(ev); del lst[:-MAX_SALA]
    if audio: limpar_audios()
    return 200, {**ev, **({"erro_voz": erro_voz} if erro_voz and erro_voz != "sem chave" else {})}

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
                lst = list(eventos.get(sala, [])); ult = aura_seq[0]
            if not desde.isdigit(): return self._json(200, {"ultimo": ult, "eventos": [], "voz": "gemini" if config()["GEMINI_API_KEY"] else "navegador"})
            return self._json(200, {"ultimo": ult, "eventos": [e for e in lst if e["id"] > int(desde)]})
        m = re.fullmatch(r"/api/aura/audio/(\d+)\.wav", u.path)
        if m:
            try:
                with open(f"{AUDIO_DIR}/{m.group(1)}.wav", "rb") as f: corpo = f.read()
            except OSError: return self._json(404, {"erro": "áudio não encontrado"})
            self.send_response(200); self.send_header("Content-Type", "audio/wav")
            self.send_header("Cache-Control", "public, max-age=3600"); self.send_header("Content-Length", str(len(corpo)))
            self.end_headers(); self.wfile.write(corpo); return
        self._json(404, {"erro": "não encontrado"})
    def do_POST(self):
        p = self.path.split("?")[0]
        if p == "/api/aura/falar":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 20000: return self._json(413, {"erro": "grande demais"})
                d = json.loads(self.rfile.read(n) or b"{}")
            except Exception: return self._json(400, {"erro": "JSON inválido"})
            ip = self.headers.get("X-Real-IP") or self.client_address[0]
            return self._json(*publicar(d if isinstance(d, dict) else {}, ip))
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
