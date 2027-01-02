#!/bin/bash
# Reinstala o editor de videos falados em uma sessao nova na nuvem (Linux).
# Uso: bash instalar-edite-reels-nuvem.sh /caminho/pacote-edite-reels.zip
# O pacote e material de curso: NAO guardar o zip neste repositorio.
set -euo pipefail
ZIP="$(realpath "$1")"; BASE="$HOME/edite"; KIT="$BASE/kit"; V="$HOME/.venvs/whisper"
REV=10511e5af86fc47756ea89803b397422e2d89284   # versao do kit revisada em 02/01/2027
mkdir -p "$BASE"
if [ ! -d "$KIT" ]; then
  git init -q "$KIT"
  git -C "$KIT" fetch -q --depth 1 https://github.com/nateherkai/hyperframes-student-kit.git "$REV"
  git -C "$KIT" checkout -q FETCH_HEAD
fi
cd "$KIT"
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm ci --no-audit --no-fund
npx hyperframes telemetry disable
npx hyperframes browser ensure
[ -x "$V/bin/python" ] || python3 -m venv "$V"
# av >= 19 quebra o faster-whisper 1.2.1 (erro metadata_errors)
"$V/bin/pip" install -q --only-binary=:all: 'faster-whisper==1.2.1' onnxruntime 'av>=11,<16'
T="$(mktemp -d)"; unzip -qo "$ZIP" -d "$T"
cp -R "$T/pacote-edite-reels/skills-mac/." .claude/skills/
mkdir -p meus-videos
npm run -s setup
echo "PRONTO! Kit em $KIT"
