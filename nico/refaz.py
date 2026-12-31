"""Atualiza falas.json depois de trocar o texto/áudio de algumas falas: refaz.py pasta id..."""
import json, sys, wave, os, shutil, palavras
from importlib import import_module
LINES = import_module(os.environ["ROTEIRO"]).LINES; d = sys.argv[1]; ids = [int(x) for x in sys.argv[2:]]
os.makedirs(d + "/um", exist_ok=True); novo = []
for i, c, w, t in LINES:
    if i in ids:
        shutil.copy(f"{d}/l{i:02d}.wav", d + "/um/")
        with wave.open(f"{d}/l{i:02d}.wav") as f: novo.append(dict(id=i, cena=c, who=w, text=t, dur=f.getnframes()/f.getframerate()))
json.dump(novo, open(d + "/um/falas.json", "w")); palavras.run(d + "/um")
F = [x for x in json.load(open(f"{d}/falas.json")) if x["id"] not in ids] + json.load(open(d + "/um/falas.json"))
json.dump(sorted(F, key=lambda x: x["id"]), open(f"{d}/falas.json", "w"), ensure_ascii=False, indent=1)
