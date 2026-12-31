# Efectos sintetizados del plano: crujidos, chasquido de la cuerda, golpe de hierro, chispas y eco de nave.
import sys,wave,numpy as np
S=48000; D=float(sys.argv[2]) if len(sys.argv)>2 else 3.2; n=int(S*D); r=np.random.default_rng(5); out=np.zeros(n+S*2); TS,TI=.70,.9556
def pon(t,x,g=1.): i=int(t*S); m=min(len(x),len(out)-i); out[i:i+m]+=x[:m]*g
def banda(x,a,b): F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/S); return np.fft.irfft(F/(1+(a/np.maximum(f,1))**4)/(1+(f/b)**4),len(x))
def ru(d): return r.normal(0,1,int(S*d))
def env(d,k): return np.exp(-np.arange(int(S*d))/S*k)
def metal(f0,d,k):
    t=np.arange(int(S*d))/S; return sum(a*np.sin(2*np.pi*f0*m*t+r.uniform(0,6))*np.exp(-t*k*(1+m*.35)) for m,a in((1,1),(1.51,.7),(2.32,.8),(3.13,.5),(4.27,.45),(5.9,.3),(8.1,.2)))
pon(0,banda(ru(D),35,160),.10)
for t in np.r_[r.uniform(.10,.5,9),r.uniform(.45,.69,11)]: pon(t,banda(ru(.03),900,6000)*env(.03,260),r.uniform(.15,.5))
t=np.arange(int(S*.62))/S; ph=2*np.pi*np.cumsum(62+38*t/.62+6*np.sin(t*31))/S; pon(.07,banda(np.sign(np.sin(ph))*(.4+.6*r.normal(0,1,len(t))),240,1500)*(t/.62)**2,.22)     # la cuerda cruje
pon(TS,banda(ru(.10),500,9000)*env(.10,55),2.0); pon(TS,np.sin(2*np.pi*np.cumsum(190*env(.25,9)+45)/S)*env(.25,14),.9)
w=ru(.26); pon(TS,banda(w,300,2200)*np.linspace(0,1,len(w))**2,.45)
for t0,g in((TI,1.),(TI+.209,.33),(TI+.42,.10)):
    pon(t0,metal(312,1.6,5.5),.42*g); pon(t0,metal(1130,.5,14),.22*g); pon(t0,banda(ru(.06),700,11000)*env(.06,80),1.5*g); x=np.arange(int(S*.4))/S; pon(t0,np.sin(2*np.pi*(52*x+9*(1-np.exp(-x*22))))*np.exp(-x*11),1.5*g)
c=banda(ru(1.3),3500,15000)*env(1.3,4.2)*(r.uniform(0,1,int(S*1.3))>.35); pon(TI,c,.28)
for _ in range(70): t=TI+r.exponential(.35); pon(min(t,D-.1),banda(ru(.012),3000,14000)*env(.012,500),r.uniform(.05,.3))
ir=ru(1.6)*env(1.6,3.8); ir=banda(ir,180,4200); ir/=np.sqrt((ir**2).sum()); L=2**18; ec=np.fft.irfft(np.fft.rfft(out,L)*np.fft.rfft(ir,L),L)[:len(out)]
y=(out+.55*ec)[:n]; y=np.tanh(y/np.abs(y).max()*2.0); y[-int(.35*S):]*=np.linspace(1,0,int(.35*S)); y*=.89/np.abs(y).max()
f=wave.open(sys.argv[1],'wb'); f.setparams((1,2,S,0,'NONE','')); f.writeframes((y*32767).astype('<i2').tobytes())
