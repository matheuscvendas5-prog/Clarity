"""Tempos de cada palavra (para a legenda palavra por palavra) usando o texto do roteiro."""
import json, re, subprocess, sys, numpy as np
from faster_whisper import WhisperModel

def run(d):
    meta = json.load(open(f"{d}/falas.json")); m = WhisperModel("medium", compute_type="int8")
    for L in meta:
        a = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{d}/l{L['id']:02d}.wav", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
        x = np.frombuffer(a, np.int16).astype(np.float32) / 32768
        x = np.concatenate([np.zeros(8000, np.float32), x, np.zeros(8000, np.float32)])  # 0,5 s de folga
        segs, _ = m.transcribe(x, language="pt", word_timestamps=True)
        ww = [w for s in segs for w in s.words]
        for w in ww: w.start = max(0, w.start - .5); w.end = min(L["dur"], max(w.start + .05, w.end - .5))
        heard = " ".join(w.word.strip() for w in ww)
        toks = L["text"].split()
        if len(ww) == len(toks):
            words = [dict(w=t, s=w.start, e=w.end) for t, w in zip(toks, ww)]
        else:  # distribui pelo tamanho das palavras entre o início e o fim da fala
            s0 = ww[0].start if ww else 0; e0 = ww[-1].end if ww else L["dur"]
            wt = [len(re.sub(r"\W", "", t)) + 2 for t in toks]; tot = sum(wt); acc = s0; words = []
            for t, k in zip(toks, wt):
                dd = (e0 - s0) * k / tot; words.append(dict(w=t, s=acc, e=acc + dd)); acc += dd
        L["words"] = words; L["heard"] = heard
        ok = "OK " if re.sub(r"\W", "", heard.lower()) == re.sub(r"\W", "", L["text"].lower()) else "≠  "
        print(ok, L["id"], L["who"], "|", L["text"], "| ouvido:", heard)
    json.dump(meta, open(f"{d}/falas.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    run(sys.argv[1])
