"""Gera as falas do episódio com a voz Faber (Piper, CC0) e a imitação leve."""
import subprocess, json, sys, os, numpy as np
# (semitons, length_scale): Nico normal; pai/Valdir mais graves; mãe/Bia mais agudas
IMIT = {"aluno": (-1.5, 0.88), "nico": (0, 0.9), "jorge": (-3.0, 1.0), "valdir": (-3.5, 1.05), "cida": (2.5, 0.92), "bia": (4.0, 0.86)}
SLOW = {}
CLEAR = "highpass=f=90,equalizer=f=250:t=q:w=1:g=-3,equalizer=f=3500:t=q:w=1.2:g=4,treble=g=3:f=7000,aexciter=amount=1.5:drive=4:freq=4500"

def gen(lines, model, outdir):
    os.makedirs(outdir, exist_ok=True); meta = []
    for i, cena, who, text in lines:
        st, ls = IMIT[who]; ls = SLOW.get(i, ls)
        raw, out = f"{outdir}/raw_{i:02d}.wav", f"{outdir}/l{i:02d}.wav"
        subprocess.run(["python3", "-m", "piper", "-m", model, "-f", raw, "--length-scale", str(ls)], input=text.encode(), capture_output=True, check=True)
        sh = (f"rubberband=pitch={2**(st/12):.4f}:formant=preserved:pitchq=quality:window=short:transients=crisp," if st else "")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", sh + CLEAR,
                        "-ar", "44100", "-ac", "1", out], check=True)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
        meta.append(dict(id=i, cena=cena, who=who, text=text, dur=d))
        print(i, who, round(d, 2), text)
    json.dump(meta, open(f"{outdir}/falas.json", "w"), ensure_ascii=False, indent=1)
    print("total fala", round(sum(m["dur"] for m in meta), 1))

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(__file__))
    from importlib import import_module; LINES = import_module(sys.argv[3]).LINES
    gen(LINES, sys.argv[1], sys.argv[2])
