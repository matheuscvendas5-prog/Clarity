import re, sys, json, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
from kokoro_onnx.tokenizer import Tokenizer
M='/root/.cache/hyperframes/tts/models/kokoro-v1.0.onnx'; V='/root/.cache/hyperframes/tts/voices/voices-v1.0.bin'
tok=Tokenizer(); k=Kokoro(M,V)
FALAS=json.load(open(sys.argv[1])); out=sys.argv[2]; voz=sys.argv[3]; vel=float(sys.argv[4])
def corrige(p):
    p=p.replace('y','ɪ')                       # "e" final virando "ü"
    p=re.sub(r'ɾə','ɾ',p)                      # "marecar" -> "marcar"
    p=re.sub(r'ˌ?iŋstˈaɡrɐ̃ʊ̃','iŋstaɡɾˈɐ̃',p)   # InstaGRAM
    p=re.sub(r'([bpktdfɡv])r',r'\1ɾ',p)      # br/pr com r batido
    p=p.replace('dʒj ','dʒi ')
    return p
for i,f in enumerate(FALAS,1):
    ph=corrige(tok.phonemize(f['fala'],'pt-br'))
    for a,b in f.get('troca',{}).items(): ph=ph.replace(a,b)
    a,sr=k.create(ph,voice=voz,speed=vel,lang='pt-br',is_phonemes=True)
    sf.write(f'{out}/n{i}.wav',a,sr)
    print(f'n{i} {len(a)/sr:.2f}s | {f["fala"]}\n      {ph}')
