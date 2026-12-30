#!/bin/bash
# Renderiza os 7 reels da semana e normaliza o áudio (-14 LUFS)
P=/root/.claude/plugins/cache/hyperframes/hyperframes/0.10.81
cd "$(dirname "$0")/.."
for d in 03-antes-depois 04-demo-montando 05-dor-google 06-bastidor-lash 07-o-que-vem 08-erro-comum 09-chamada; do
  (cd $d && HYPERFRAMES_NO_TELEMETRY=1 node $P/hyperframes/scripts/plugin-cli.mjs render --quality delivery -o bruto.mp4 >/dev/null 2>&1 \
   && ffmpeg -y -loglevel error -i bruto.mp4 -c:v copy -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k reel-$d.mp4 && rm bruto.mp4 \
   && echo "ok $d" || echo "FALHOU $d")
done
