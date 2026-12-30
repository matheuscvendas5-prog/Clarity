import subprocess,sys
v=sys.argv[1]
L=[("nico","Meu pai vendeu meu Xbox pra pagar a conta de luz."),
   ("nico","Cheguei da escola e a TV tava lá... sozinha. Cadê o Xbox?!"),
   ("jorge","Tá aqui, ó. Luz paga. De nada."),
   ("nico","Pai, era o MEU Xbox!"),
   ("cida","Sem luz não liga nem a TV, Nico."),
   ("bia","Calma. Eu gravei tudo."),
   ("valdir","Toma. Só apaga esse vídeo, pelo amor de Deus."),
   ("nico","Era só guardar, mãe.")]
# semitons e velocidade (length_scale) de cada imitação leve
P={"nico":(0,0.88),"jorge":(-2.5,0.98),"cida":(1.5,0.92),"bia":(3.5,0.85),"valdir":(-3.5,1.02)}
parts=[]
for i,(who,t) in enumerate(L):
    st,ls=P[who]; f=f"{v}_{i}.wav"
    subprocess.run(['python3','-m','piper','-m',v+'.onnx','-f','r'+f,'--length-scale',str(ls)],input=t.encode(),capture_output=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i','r'+f,'-af',f"rubberband=pitch={2**(st/12):.4f}:formant=preserved,apad=pad_dur=0.25",'-ar','44100',f])
    parts.append(f)
open(v+'_list.txt','w').write(''.join(f"file '{p}'\n" for p in parts))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',v+'_list.txt','-af','loudnorm=I=-14:TP=-1.5','-c:a','libmp3lame','-b:a','160k',f'amostra_voz_{v}.mp3'])
