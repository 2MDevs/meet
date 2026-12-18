#!/usr/bin/env bash
# Instala as vozes grátis da AURA na VPS (roda sozinho pelo atualizar.sh, uma vez; pode rodar à mão também):
#  - edge-tts: vozes neurais do Microsoft Edge (pt-BR-FranciscaNeural), grátis e sem chave, precisa de internet;
#  - Piper: voz que roda na própria VPS (pt_BR-faber-medium), grátis e sem internet. Fica de reserva.
# Uso: sudo bash /opt/meet/deploy/instalar-voz.sh
set -euo pipefail
STATE_DIR="${STATE_DIR:-/var/lib/meet}"
VENV="$STATE_DIR/venv"
PIPER_VOZ="${PIPER_VOZ:-pt_BR-faber-medium}"
mkdir -p "$STATE_DIR/piper"
echo "$(date -u +%FT%TZ) instalando as vozes da AURA"
if ! python3 -m venv --help >/dev/null 2>&1 || ! python3 -c 'import ensurepip' 2>/dev/null; then
  apt-get update -qq && apt-get install -y -qq python3-venv || apt-get install -y -qq "python3.$(python3 -c 'import sys;print(sys.version_info.minor)')-venv"
fi
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q --upgrade edge-tts
echo "edge-tts pronto: $("$VENV/bin/edge-tts" --version 2>/dev/null || echo instalado)"
# o Piper é a reserva: se falhar, a AURA segue com o edge-tts
if "$VENV/bin/pip" install -q --upgrade piper-tts; then
  [ -f "$STATE_DIR/piper/$PIPER_VOZ.onnx" ] || "$VENV/bin/python" -m piper_tts.download_voices "$PIPER_VOZ" --data-dir "$STATE_DIR/piper" || echo "não deu para baixar a voz do Piper"
fi
ls -la "$STATE_DIR/piper"
echo "$(date -u +%FT%TZ) pronto"
