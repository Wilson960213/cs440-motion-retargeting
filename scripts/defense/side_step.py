"""Side Step — original instrumental cue for the two CS440 edits. No samples."""
import wave
import numpy as np
from functools import lru_cache
from pathlib import Path
here=Path(__file__).resolve().parents[2]/"dist/music"
layouts={
'Feature':[('open',4),('source',4),('trio',4),('problem',6),('stages',8),('arms',6),('run',6),('gravity',6),('walk',6),('sole',8),('chart',6),('scope',6),('shoes',6),('dance',16),('end',6),('credit',6)],
'Live':[('open',2),('source',3),('trio',3),('compare',6),('arms',4),('run',4),('walk',4),('sole',6),('chart',6),('end',6)]}
fps=30

sr=48000
rng=np.random.default_rng(44023)
def hz(m): return 440*2**((m-69)/12)
def time(d):return np.arange(round(sr*d),dtype='float64')/sr
def s(x):return np.sin(2*np.pi*x)
def gate(t,dec,a=.0015):return np.exp(-t/dec)*np.minimum(t/a,1)
def noise(t,n=2):
    x=rng.normal(0,1,len(t)+n);return np.diff(x,n)/[1,1.414,2.449][n]
def band(t,f,width):
    v=np.fft.rfftfreq(len(t),1/sr)
    return np.fft.irfft(np.fft.rfft(noise(t,0))*np.exp(-((v-f)/width)**2),n=len(t))*np.sqrt(18800/width)
@lru_cache(maxsize=128)
def drum(k):
    if k=='kick':
        t=time(.51);ph=51*t+2.32*(1-np.exp(-t*48))+.68*(1-np.exp(-t*390))
        return np.tanh((1.8*s(ph)+.24*s(ph*2))*gate(t,.103,.001)+.32*band(t,3000,1900)*gate(t,.006))
    if k=='clap':
        t=time(.38);a=band(t,1560,990)+band(t,4070,1580)*.45
        b=sum(gate(np.maximum(t-l,0),.007,.0003) for l in [0,.009,.023,.032])
        return np.tanh(a*(b*.67+.3*gate(t,.064))+.41*s(184*t+.88*(1-np.exp(-65*t)))*gate(t,.036))
    if k=='rim':
        t=time(.15);return (s(490*t)+.6*s(1585*t)+.45*s(991*t)+.16*noise(t))*gate(t,.016)
    if k=='splash':
        t=time(1.8);return (band(t,8500,4200)*.8+noise(t,1)*.18)*gate(t,.34,.013)
    if k=='swell':
        t=time(.54);return (band(t,4200,2650)+.3*band(t,10400,3200))*np.sin(t/.54*np.pi/2)**4*np.minimum(1,(.54-t)/.022)
    t=time(.35 if k=='hat' else .62)
    gr=band(t,8900,3600)*.78+.18*noise(t,1)+.065*sum(s(f*t) for f in (3544,5743,7203,8009,12027))
    return gr*gate(t,.021 if k=='hat' else .089,.001 if k=='hat' else .005)
@lru_cache(maxsize=250)
def instrument(k,m,l):
    tail={'b':.08,'key':.35,'pick':.25,'bell':.62,'pad':.66,'lead':.33}[k]
    t=time(l+tail);f=hz(m);x=f*t;r=np.maximum((t-l)/tail,0)
    if k=='b':
        # Rounded electric bass with a damped octave and a little fret attack
        p=x+.035*(1-np.exp(-150*t))
        a=(s(p)+.38*s(2*p)*np.exp(-3*t)+.21*s(3*p)*np.exp(-6*t)+.11*s(4*p)*np.exp(-16*t)+.047*s(6*p)*np.exp(-44*t))
        return np.tanh(a*1.4)*gate(t,1.4,.004)*np.exp(-5*r)
    if k=='key':
        y=s(x+.16*np.exp(-t*5.6)*s(2*x))+.28*s(2.002*x+.042*s(3*x))+.1*s(3.997*x)*np.exp(-t*6)
        return (y+.40*s(x*.9983+.065*s(2*x)))*gate(t,.54,.008)*np.exp(-5*r)
    if k=='pick':
        y=s(x)+.5*s(2.003*x)+.31*s(3*x)+.21*s(3.999*x)+.18*s(5.001*x)
        return y*gate(t,.096,.002)*np.exp(-5*r)
    if k=='bell':
        y=s(x+.043*np.exp(-t*9)*s(x*3.51))+.31*s(2.001*x)*np.exp(-t*6)+.23*s(3.992*x)*np.exp(-t*12)+.25*s(1.003*x)
        return y*gate(t,.38,.004)*np.exp(-4*r)
    if k=='lead':
        y=x+.005*s(4.9*t)+.020*np.exp(-t*48)
        a=(s(y)+.25*s(2.0*y)+.085*s(3*y)+.09*s(y*4)*np.exp(-15*t)+.57*s(y*.997)+.22*s(y*1.005))
        return a*gate(t,.40,.009)*np.exp(-4.5*r)
    return (s(x)+.43*s(x*1.004)+.3*s(x*.997)+.26*s(2*x+.06*s(t*.75)))*gate(t,3,.21)*np.exp(-4*r)
# D major, alternating relative-minor turnarounds
seq=[(31,[54,57,59,62,66]),(33,[52,57,59,61,64]),(35,[54,57,61,62,66]),(38,[52,57,61,64,66]),(31,[54,57,59,62,66]),(33,[55,59,61,64,69]),(30,[52,57,61,64,69]),(35,[54,57,61,62,66])]
mel=[
[(0,71,3),(3,74,2),(6,78,4),(12,76,2),(14,74,2)],
[(2,73,3),(6,69,4),(11,71,2),(14,73,2)],
[(0,74,4),(6,78,2),(9,81,3),(12,78,2)],
[(0,76,3),(4,74,6),(14,69,2)],
[(0,71,4),(4,74,2),(7,78,3),(11,81,3)],
[(2,76,4),(7,73,4),(12,71,2),(14,69,2)],
[(0,73,3),(4,76,3),(7,78,3),(11,76,3)],
[(0,74,5),(6,73,2),(8,71,6)]]
def make(tag):
    plan=layouts[tag];dur=sum(l for _,l in plan);bars=dur//2
    shape=(dur*sr,2);kit=np.zeros(shape,'f');harm=np.zeros_like(kit);melody=np.zeros_like(kit);pump=np.ones(shape[0],'f')
    def add(bus,at,v,amp,pan=0):
        i=int(round(at*sr));n=min(len(v),len(bus)-i)
        if i<0 or n<1:return
        x=v[:n]*amp
        bus[i:i+n,0]+=x*np.sqrt(1-pan);bus[i:i+n,1]+=x*np.sqrt(1+pan)
    def hit(at,k,a,p=0):add(kit,at,drum(k),a,p)
    def play(at,k,m,length,a,p=0):add(melody if k in ('lead','bell','pick') else harm,at,instrument(k,m,length),a,p)
    cuts=np.cumsum([0]+[l for _,l in plan])
    for bar in range(bars):
        t=bar*2;ix=np.searchsorted(cuts,t,side='right')-1;name=plan[ix][0]
        mild=name in ('sole','scope','chart','shoes')
        drop=name in ('dance','end','run','gravity','trio')
        ii=(bar-(19 if tag=='Live' else 38))%8 if name in ('dance','end') else bar%8
        if name=='credit':ii=[0,1,3][bar-bars+3]
        if bar==bars-1:ii=3
        root,ch=seq[ii];end=bar==bars-1
        def pos(i):return t+i*.125+(.012 if i%2 else 0)
        ks=[0,6,10] if ii%2==0 else [0,7,10,14]
        if drop:ks=[0,4,8,12]
        if mild:ks=[0,11] if bar%2==0 else [0,6]
        if name=='credit':ks=[0,6,10]
        if end or bar==0:ks=[0]
        for q in ks:
            hit(pos(q),'kick',.52 if not mild else .39)
            j=int(sr*pos(q));p=time(.32);pump[j:j+len(p)]*=1-.60*np.exp(-p*11)
        if not end and bar:
            for k in ([8] if mild else [4,12]):
                hit(pos(k)+.008,'clap',.19 if mild else .274)
                hit(pos(k),'rim',.086 if mild else .125,.1)
            if bar%4==3 and not mild:
                for k in (13,15):hit(pos(k),'rim',.065,.2)
            for k in range(0,16,4 if mild else 2):
                hit(pos(k)+.002,'open' if drop and k%4==2 else 'hat',.030 if not k%4 else (.068 if drop else .055),.31 if k%4 else -.26)
            if not mild:
                for k in (3,7,13,15):hit(pos(k),'hat',rng.uniform(.018,.03),-.43)
        # Syncopated bass; the last bar resolves on the tonic.
        notes=[(0,0,3),(3,12,2),(6,0,3),(10,7,2),(12,12,2),(15,7,.8)] if not bar%2 else [(0,0,5),(7,7,2),(10,12,3),(14,0,1.5)]
        if mild:notes=[(0,0,7),(10,7,2),(12,12,3)]
        if end or bar==0:notes=[(0,0,11)]
        for q,iv,n in notes:play(pos(q),'b',root+iv,n*.11,.238 if mild else .274)
        for j,m in enumerate(ch):
            if j in (0,2,3):play(t,'pad',m,1.49 if not end else 1,.031,(-1)**j*.4)
            for q,d in ([(0,12)] if end or bar==0 else [(0,6),(10,4)] if mild else [(0,2.6),(3,2.4),(7,3.7),(12,2.3)]):
                play(pos(q)+.005*j,'key',m,d*.115,.058 if q==0 else .043,(j-2)*.29)
        if end:
            for j,m in enumerate((62,69,74,78,81)):play(t+.065*j,'bell',m,.72,.079,j*.26-.5)
            hit(t,'splash',.045)
        elif bar==0 or drop or name in ('source','credit') or (not mild and bar%4<=1):
            for q,m,nn in mel[ii]:
                play(pos(q),'lead' if drop else 'bell',m,nn*.115,.092 if drop else .118,.11)
                if drop:play(pos(q),'bell',m-12,nn*.102,.076,-.21)
        else:
            for q,j in [(2,1),(6,3),(9,4),(14,2)]:
                play(pos(q),'bell' if mild else 'pick',ch[j]+12,.15,.052 if mild else .084,.43 if q>7 else -.41)
        if drop and not end:
            for q,j in [(2,1),(6,3),(10,2),(14,4)]:play(pos(q),'pick',ch[j]+12,.098,.052,-.41)
    for idx,(name,_) in enumerate(plan):
        t=cuts[idx]
        if name in ('trio','stages','run','walk','sole','dance','end','compare','credit'):
            hit(t-.54,'swell',.045 if name!='dance' else .072,.26)
            hit(t,'splash',.055,-.26)
        if name in ('stages','sole','dance'):
            for k in range(0,plan[idx][1],3 if name=='dance' else 2):hit(t+k,'rim',.088,-.27)
    # Alternating stereo reflections and tempo-locked delay
    for delay,gain in [(.375,.214),(.75,.106),(.046,.087),(.095,.07)]:
        k=int(sr*delay);harm[k:]+=gain*melody[:-k,::-1]
    harm+=melody
    wet=np.zeros_like(harm)
    for delay,a in ((.028,.092),(.039,.081),(.083,.06),(.169,.052),(.231,.04),(.343,.034),(.462,.028),(.58,.018)):
        q=int(sr*delay);wet[q:]+=a*harm[:-q,::-1]
    m=np.tanh((kit+(harm+wet)*pump[:,None])*1.14)
    m[-sr:]*=np.linspace(1,0,sr)[:,None]
    m*=.89/np.max(np.abs(m))
    with wave.open(str(here/(tag+'.wav')),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.round(32767*m).astype('<i2').tobytes())
    print(tag,dur,'seconds',flush=True)
if __name__=='__main__':
    here.mkdir(parents=True,exist_ok=True)
    for n in layouts:make(n)
