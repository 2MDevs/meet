#!/usr/bin/env python3
"""API mínima da tela Integrações (só biblioteca padrão do Python).
GET  /api/versao     -> estado da atualização (versao.json)
POST /api/atualizar  -> verifica o GitHub agora e atualiza se houver novidade
Escuta só em 127.0.0.1; o nginx repassa /api/ para cá.
"""
import json, os, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = os.environ.get("STATE_DIR", "/var/lib/meet") + "/versao.json"
SCRIPT = os.environ.get("UPDATE_SCRIPT", "/opt/meet/deploy/atualizar.sh")
PORT = int(os.environ.get("PORT", "8787"))
INTERVALO = 20  # segundos mínimos entre dois "Verificar agora"
trava, ultimo = threading.Lock(), [0.0]

def estado():
    try:
        with open(STATE) as f: return json.load(f)
    except Exception: return {"erro": "ainda não houve verificação"}

class H(BaseHTTPRequestHandler):
    def _json(self, code, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers(); self.wfile.write(corpo)
    def do_GET(self):
        if self.path.split("?")[0] == "/api/versao": return self._json(200, estado())
        self._json(404, {"erro": "não encontrado"})
    def do_POST(self):
        if self.path.split("?")[0] != "/api/atualizar": return self._json(404, {"erro": "não encontrado"})
        with trava:
            espera = INTERVALO - (time.time() - ultimo[0])
            if espera > 0: return self._json(429, {"erro": f"aguarde {int(espera)+1} s para verificar de novo", **estado()})
            ultimo[0] = time.time()
            try: subprocess.run([SCRIPT, "manual"], timeout=90, check=False)
            except subprocess.TimeoutExpired: return self._json(504, {"erro": "o GitHub demorou para responder", **estado()})
        self._json(200, estado())
    def log_message(self, *a): pass

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
