#!/usr/bin/env bash
# Atualiza o site a partir da branch main do GitHub e grava o estado em /var/lib/meet/versao.json.
# Roda sozinho a cada 1 minuto (meet-update.timer) e também pelo botão "Verificar agora" da tela Integrações.
set -euo pipefail
APP_DIR="${APP_DIR:-/opt/meet}"
STATE_DIR="${STATE_DIR:-/var/lib/meet}"
BRANCH="${BRANCH:-main}"
ORIGEM="${1:-automatica}"           # automatica | manual
mkdir -p "$STATE_DIR"
exec 9>"$STATE_DIR/.lock"
flock -w 60 9 || { echo "outra atualização em andamento"; exit 0; }

cd "$APP_DIR"
agora() { date -u +%Y-%m-%dT%H:%M:%SZ; }
ANTES="$(git rev-parse HEAD)"
RESULTADO="sem novidades"; ERRO=""
if git fetch --quiet --depth=20 origin "$BRANCH" 2>"$STATE_DIR/.fetch.err"; then
  NOVO="$(git rev-parse "origin/$BRANCH")"
  if [ "$NOVO" != "$ANTES" ]; then
    git reset --quiet --hard "origin/$BRANCH"
    RESULTADO="atualizado"
  fi
else
  RESULTADO="erro"; ERRO="$(tr '\n' ' ' < "$STATE_DIR/.fetch.err" | cut -c1-300)"
fi
DEPOIS="$(git rev-parse HEAD)"

python3 - "$STATE_DIR/versao.json" "$RESULTADO" "$ORIGEM" "$ANTES" "$DEPOIS" "$ERRO" "$(agora)" <<'PY'
import json, subprocess, sys, os
arq, resultado, origem, antes, depois, erro, quando = sys.argv[1:8]
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()
try: atual = json.load(open(arq))
except Exception: atual = {}
hist = atual.get("historico", [])
if resultado != "sem novidades":
    hist.insert(0, {"quando": quando, "resultado": resultado, "origem": origem,
                    "de": antes[:7], "para": depois[:7],
                    "mensagem": git("log", "-1", "--format=%s", depois) if resultado == "atualizado" else erro})
dados = {
  "commit": depois[:7], "commit_completo": depois,
  "mensagem": git("log", "-1", "--format=%s", depois),
  "data_commit": git("log", "-1", "--format=%cI", depois),
  "autor": git("log", "-1", "--format=%an", depois),
  "branch": os.environ.get("BRANCH", "main"),
  "repositorio": git("remote", "get-url", "origin"),
  "verificado_em": quando, "ultimo_resultado": resultado, "ultima_origem": origem,
  "automatica": True, "intervalo_min": 1,
  "historico": hist[:20],
}
tmp = arq + ".tmp"; json.dump(dados, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, arq)
PY
chmod 644 "$STATE_DIR/versao.json"
# vozes grátis da AURA (edge-tts e Piper): instala uma vez, fora deste processo, para não atrasar a atualização
if [ ! -x "$STATE_DIR/venv/bin/edge-tts" ] && [ ! -f "$STATE_DIR/.voz-tentou-$(date +%F)" ] && command -v systemd-run >/dev/null; then
  touch "$STATE_DIR/.voz-tentou-$(date +%F)"
  systemd-run --quiet --no-block --unit="meet-voz-$(date +%s)" bash -c "bash '$APP_DIR/deploy/instalar-voz.sh' >> '$STATE_DIR/voz-instalacao.log' 2>&1" || true
fi
# a API (meet-api.py) só carrega código novo ao reiniciar: reinicia quando o arquivo mudou
API_HASH="$(sha1sum "$APP_DIR/deploy/meet-api.py" | cut -c1-40)"
if [ "$(cat "$STATE_DIR/api.hash" 2>/dev/null)" != "$API_HASH" ] && command -v systemctl >/dev/null; then
  systemctl restart --no-block meet-api.service 2>/dev/null || true
fi
[ "$RESULTADO" != "sem novidades" ] && echo "$(agora) $ORIGEM $RESULTADO ${ANTES:0:7} -> ${DEPOIS:0:7} $ERRO"
exit 0
