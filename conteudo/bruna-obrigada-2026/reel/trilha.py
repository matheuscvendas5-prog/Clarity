"""Trilha original (sintetizada aqui, sem amostra de terceiros). 96 BPM: cada troca de foto = 2 tempos."""
import numpy as np, wave
SR=48000; D=17.0; B=.625; T0=2.4; N=int(SR*D); rng=np.random.default_rng(7)
seco=np.zeros((N+SR*4,2)); env_=np.zeros_like(seco); duck=np.ones(N+SR*4)
hz=lambda m:440*2**((m-69)/12)
def put(s,t,g=1,pan=0,rev=.3):
    i=int(max(t,0)*SR); L=np.stack([s*np.cos((pan+1)*np.pi/4),s*np.sin((pan+1)*np.pi/4)],1)*g; j=min(i+len(L),len(seco)); seco[i:j]+=L[:j-i]; env_[i:j]+=L[:j-i]*rev
def ep(m,d,v=1):  # piano elétrico FM
    t=np.arange(int(SR*(d+1.2)))/SR; f=hz(m); bri=np.exp(-t*3.2)*1.1*v
    x=np.sin(2*np.pi*f*t+bri*np.sin(2*np.pi*f*t))+.18*np.exp(-t*9)*np.sin(2*np.pi*f*7*t)*(m<84)+.25*np.sin(2*np.pi*f*1.003*t)
    e=np.minimum(t/.006,1)*np.exp(-t*1.1)*np.where(t<d,1,np.exp(-(t-d)*5)); return x*e*v
def pad(m,d):
    t=np.arange(int(SR*(d+1)))/SR; f=hz(m); x=sum(np.sin(2*np.pi*f*k*(1+q)*t+p)/k**2 for k in(1,2,3) for q,p in((-.0025,0),(.0025,1.7))); e=np.minimum(t/.7,1)*np.clip((d+1-t)/1,0,1); return x*e
def baixo(m,d):
    t=np.arange(int(SR*d))/SR; f=hz(m); return (np.sin(2*np.pi*f*t)+.25*np.sin(4*np.pi*f*t)*np.exp(-t*4))*np.minimum(t/.012,1)*np.clip((d-t)/.08,0,1)*np.exp(-t*.7)
def bumbo():
    t=np.arange(int(SR*.32))/SR; return np.sin(2*np.pi*(48*t+(105/28)*(1-np.exp(-t*28))))*np.exp(-t*11)
def ruido(d,lo,hi,dec):
    n=int(SR*d); X=np.fft.rfft(rng.normal(size=n)); f=np.fft.rfftfreq(n,1/SR); X*=1/(1+(lo/np.maximum(f,1))**6)/(1+(f/hi)**6); x=np.fft.irfft(X,n); x/=abs(x).max(); return x*np.exp(-np.arange(n)/SR*dec)
BAR=4*B
ac=[(0,2.4,36,[64,67,71,74]),(T0,BAR,41,[60,64,67,69]),(T0+BAR,BAR,43,[59,62,64,69]),(T0+2*BAR,BAR,40,[59,62,67,71]),(T0+3*BAR,BAR,45,[60,64,67,71]),(T0+4*BAR,2.2,41,[60,64,67,69]),(T0+4*BAR+2.2,2.4,36,[60,64,67,74])]
for k,(t,d,r,ns) in enumerate(ac):
    for j,m in enumerate(ns): put(ep(m,d*.92,.8),t+j*.022,.085,(j-1.5)*.25,.4); put(pad(m,d),t,.011,(j-1.5)*.5,.5)
    if 0<k<5:
        for q in(1.5,2.5):
            for j,m in enumerate(ns[1:]): put(ep(m,.22,.55),t+q*B+j*.008,.05,(j-1)*.3,.3)
        for q,l,o in((0,1.4,0),(1.5,.9,0),(2.5,1.3,12 if k%2 else 7)): put(baixo(r+o if o!=7 else r+7,l*B),t+q*B,.17,0,0)
    else: put(baixo(r,min(d,2.1)),t,.14,0,0)
mel=[(0,1,[(1,79),(2,76),(3,79)]),(1,0,[(0,81),(1.5,79),(2,76),(3,72)]),(2,0,[(0,74),(1.5,76),(2.5,79)]),(3,0,[(0,83),(1,79),(2,78 and 79),(3,74)]),(4,0,[(0,76),(1.5,79),(2,84),(3,83)])]
for b,_,ns in mel:
    base=T0+(b-1)*BAR
    for q,m in ns: put(ep(m,.7,.7),base+q*B,.075,.25,.6)
for t,m in((T0+4*BAR,81),(T0+4*BAR+.94,79),(T0+4*BAR+2.2,76),(T0+4*BAR+2.5,84)): put(ep(m,1.4,.6),t,.065,.2,.7)
K=bumbo(); C=ruido(.22,900,5200,20); H=ruido(.06,7000,15000,70)
for b in range(4):
    t=T0+b*BAR
    for q in(0,1.5,2.5) if b%2 else (0,2.5):
        put(K,t+q*B,.34,0,.02); i=int((t+q*B)*SR); n=int(.25*SR); duck[i:i+n]=np.minimum(duck[i:i+n],1-.28*np.exp(-np.arange(n)/SR*12))
    for q in(1,3): put(C,t+q*B,.11,.05,.35)
    for q in range(8): put(H,t+(q*.5+(.06 if q%2 else 0))*B,.03 if q%2 else .018,-.3,.1)
# reverberação curta
L=int(SR*1.7); ir=rng.normal(size=(L,2))*np.exp(-np.arange(L)/SR*3.6)[:,None]; F=np.fft.rfftfreq(L,1/SR); ir=np.fft.irfft(np.fft.rfft(ir,axis=0)*(1/(1+(F/4200)**4)*(F>180))[:,None],L,axis=0); ir/=np.sqrt((ir**2).sum(0))
n=len(seco)+L; mol=np.fft.irfft(np.fft.rfft(env_,n,axis=0)*np.fft.rfft(ir,n,axis=0),n,axis=0)[:len(seco)]
x=(seco*duck[:,None]+mol*.55)[:N]; X=np.fft.rfft(x,axis=0); f=np.fft.rfftfreq(N,1/SR); x=np.fft.irfft(X*(1/(1+(f/11000)**4)*(f>28))[:,None],N,axis=0)
t=np.arange(N)/SR; x*=(np.minimum(t/.02,1)*np.clip((D-t)/1.4,0,1))[:,None]; x=np.tanh(x/abs(x).max()*1.25)*.8
w=wave.open('trilha.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
