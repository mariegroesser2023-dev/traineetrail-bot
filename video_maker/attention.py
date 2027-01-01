"""Attention sounds for the very first moment of a video. All made here with math, nothing copied. Five different ones, so videos do not all start the same."""
import numpy as np
from scipy import signal
NAMES=["boom","dundun","whoosh_hit","scratch_hit","glitch"]
def make(kind,SR):
    rng=np.random.default_rng(3);bp=lambda x,a,b:signal.sosfilt(signal.butter(2,[a,b],"bandpass",fs=SR,output="sos"),x)
    def hit(d=.9,f0=150,f1=48):
        t=np.arange(int(d*SR))/SR;y=np.tanh(2.2*np.sin(2*np.pi*np.cumsum(f1+f0*np.exp(-t*16))/SR))*np.exp(-t*4)   # the tanh adds overtones, so phone speakers can play it
        y+=bp(rng.standard_normal(len(t)),900,6000)*np.exp(-t*24)*.6;return y
    def brass(f,d):
        t=np.arange(int(d*SR))/SR;y=sum(np.sin(2*np.pi*f*h*t)/h for h in range(1,10))+sum(np.sin(2*np.pi*f*1.5*h*t)/h for h in range(1,7))*.5
        return y*np.clip(t*80,0,1)*np.exp(-t*3)*np.clip((d-t)*30,0,1)
    def mix(parts):
        y=np.zeros(int(max(o*SR+len(a) for o,a in parts))+1)
        for o,a in parts: i=int(o*SR);y[i:i+len(a)]+=a
        return y
    if kind=="boom": y=hit(1.0)
    elif kind=="dundun": y=mix([(0,brass(147,.16)),(.17,brass(147,.16)),(.34,brass(104,.6)*1.3),(.34,hit(.6)*.8)])
    elif kind=="whoosh_hit":
        t=np.arange(int(.24*SR))/SR;y=mix([(0,bp(rng.standard_normal(len(t)),700,7000)*(t/.24)**2*1.5),(.22,hit(.8))])
    elif kind=="scratch_hit":
        t=np.arange(int(.22*SR))/SR;f=900*np.abs(np.sin(t*30))+250;y=mix([(0,bp(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))+rng.standard_normal(len(t))*.5,600,6000)*np.clip(t*200,0,1)),(.21,hit(.8))])
    else:
        y=mix([(k*.07,np.sign(np.sin(2*np.pi*f*np.arange(int(.05*SR))/SR))*.5) for k,f in enumerate((880,1320,660,1760))]+[(.28,hit(.7))])
    return y/np.abs(y).max()
def for_story(sid,SR):
    return make(NAMES[int("".join(c for c in sid[:2] if c.isdigit()) or 0)%5],SR)
