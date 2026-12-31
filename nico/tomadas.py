"""Gera várias tomadas das falas e fica com a que a transcrição entende melhor.
uso: tomadas.py modelo.onnx pasta n_tomadas id id id ..."""
import sys, re, subprocess, difflib, shutil, wave, json
import numpy as np
from faster_whisper import WhisperModel
from piper import PiperVoice, SynthesisConfig
import os; from importlib import import_module; LINES = import_module(os.environ["ROTEIRO"]).LINES
from voz import IMIT, SLOW, CLEAR
model, d, n, ids = sys.argv[1], sys.argv[2], int(sys.argv[3]), [int(x) for x in sys.argv[4:]]
V = PiperVoice.load(model); W = WhisperModel("medium", compute_type="int8", cpu_threads=2)

def norm(t):
    t = t.lower()
    for a, b in [("para", "pra"), ("estava", "tava"), ("está", "tá"), ("2 reais","dois reais"), ("r$ 2","dois reais"), ("5 reais","cinco reais"), ("nota 10","nota dez"), ("10 ", "dez "), ("niko", "nico")]: t = t.replace(a, b)
    return re.sub(r"[^\w]", "", t)

for i, cena, who, text in [l for l in LINES if l[0] in ids]:
    st, ls = IMIT[who]; ls = SLOW.get(i, ls); best = (-1, "", 0)
    for k in range(n):
        raw, out = f"{d}/t{i:02d}_{k}r.wav", f"{d}/t{i:02d}_{k}.wav"
        with wave.open(raw, "wb") as f:
            V.synthesize_wav(text, f, syn_config=SynthesisConfig(length_scale=ls * (1 + 0.04 * k)))
        sh = f"rubberband=pitch={2**(st/12):.4f}:formant=preserved:pitchq=quality:window=short:transients=crisp," if st else ""
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", sh + CLEAR, "-ar", "44100", "-ac", "1", out], check=True)
        a = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
        x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
        x = np.concatenate([np.zeros(8000, np.float32), x, np.zeros(8000, np.float32)])
        heard = " ".join(s.text.strip() for s in W.transcribe(x, language="pt", beam_size=2)[0])
        sc = difflib.SequenceMatcher(None, norm(heard), norm(text)).ratio()
        if sc > best[0]: best = (sc, heard, k)
        if sc > 0.995: break
    shutil.copy(f"{d}/t{i:02d}_{best[2]}.wav", f"{d}/l{i:02d}.wav")
    print(f"{best[0]:.2f} {i} {text} | {best[1]}", flush=True)
