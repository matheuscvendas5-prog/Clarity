import subprocess,sys,numpy as np
v='faber'
L=[("nico","Meu pai vendeu meu Xbox pra pagar a conta de luz."),
   ("nico","Cheguei da escola e a TV tava lá... sozinha. Cadê o Xbox?!"),
   ("jorge","Tá aqui, ó. Luz paga. De nada."),
   ("nico","Pai, era o MEU Xbox!"),
   ("cida","Sem luz não liga nem a TV, Nico."),
   ("bia","Calma. Eu gravei tudo."),
   ("valdir","Toma. Só apaga esse vídeo, pelo amor de Deus."),
   ("nico","Era só guardar, mãe.")]
# imitação mais leve: menos mudança de tom, mais diferença de ritmo
P={"nico":(0,0.88),"jorge":(-1.2,1.0),"cida":(1.0,0.9),"bia":(2.0,0.82),"valdir":(-1.8,1.05)}
CLEAR="highpass=f=90,equalizer=f=250:t=q:w=1:g=-3,equalizer=f=3500:t=q:w=1.2:g=4,treble=g=3:f=7000,aexciter=amount=1.5:drive=4:freq=4500"
def cent(f):
    a=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','s16le','-ac','1','-ar','22050','-'],capture_output=True).stdout
    x=np.frombuffer(a,np.int16).astype(float); S=np.abs(np.fft.rfft(x)); fr=np.fft.rfftfreq(len(x),1/22050)
    return (S*fr).sum()/S.sum()
parts=[]
for i,(who,t) in enumerate(L):
    st,ls=P[who]; f=f"v2_{i}.wav"
    subprocess.run(['python3','-m','piper','-m',v+'.onnx','-f','r'+f,'--length-scale',str(ls)],input=t.encode(),capture_output=True)
    af=(f"rubberband=pitch={2**(st/12):.4f}:formant=preserved:pitchq=quality:window=short:transients=crisp," if st else "")+CLEAR+",apad=pad_dur=0.25"
    subprocess.run(['ffmpeg','-v','error','-y','-i','r'+f,'-af',af,'-ar','44100',f])
    print(who, 'brilho original %.0f Hz -> final %.0f Hz'%(cent('r'+f),cent(f)))
    parts.append(f)
open('v2_list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i','v2_list.txt','-af','acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1.5','-c:a','libmp3lame','-b:a','192k','amostra_voz_faber_v2.mp3'])
