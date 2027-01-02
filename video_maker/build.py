import re
import sys,base64,subprocess,os,io
import numpy as np,soundfile as sf
from scipy import signal
from kokoro_onnx import Kokoro
from playwright.sync_api import sync_playwright
FPS=30;SR=44100;rng=np.random.default_rng(7)
import json
BRAND=json.load(open("brand.json"));NAME=os.environ.get("BRAND_TEST") or BRAND.get("app_name")
PITCH=(NAME if NAME else "This app")+" helps you train for moments like this."
DEFAULT={"id":"04_voice_crack","hook":"Her voice cracked on stage.","sting":"crack","question":"What would you do?",
 "options":["stop and say sorry","keep going","start over"],"answer":1,"reveal":"It's B. Keep going.",
 "look":{},"stage":{},"caption":"Her voice cracked on stage. What would you do? Comment A, B or C"}
STORY={**DEFAULT,**(json.load(open(os.environ["STORY"])) if os.environ.get("STORY") else {})}
TAG=STORY["id"];KDIR=os.environ.get("KOKORO_DIR","/home/claude/voice");OUTDIR=os.environ.get("OUTDIR",".")
LET=STORY.get("labels",["A","B","C"]);BPMQ=STORY.get("bpm_q",66);BPMA=STORY.get("bpm_app",96)
FMT=STORY.get("format","abc");HASOPT=FMT in("abc","tip","callout");TIMER={"abc":3.3,"challenge":11.8}.get(FMT,0);NOTE=STORY.get("note",60)
PL={"abc":NAME+" helps you practise for moments like this. Coming soon.","callout":NAME+" is made for you. Coming soon.",
    "tip":NAME+" gives you a weekly plan, so you practise the right way. Coming soon.","myth":NAME+". Train your voice, the smart way. Coming soon.","meme":NAME+" gives you a weekly plan for your practice. Coming soon.",
    "challenge":NAME+" gives you a weekly plan to train your voice. Coming soon.","learn":NAME+". Train your voice, the smart way. Coming soon."}  # always fits what the video just said
PITCH_LINE=STORY.get("pitch_line",PL.get(FMT,NAME+". Train your singing, dancing and rapping. Coming soon."))
from groove import bed
LEGACY=os.environ.get("LEGACY")  # only to remix the already-posted 03 video with its exact wording
CAPS=[STORY["hook"],STORY["question"],(STORY.get("explain") if FMT in("myth","learn","meme") and STORY.get("explain") else STORY.get("cta","Comment your answer!")),STORY["reveal"],
"Want to be ready for moments like this?" if LEGACY else (PITCH_LINE if STORY.get("pitch","short")=="short" else PITCH),"Film yourself. Get feedback.","Want to audition one day? Train for that too.","Follow!" if STORY.get("pitch","short")=="short" else "Coming soon. Follow!"]
# (scene, offset seconds, text). Options are separate clips with real gaps between them.
k=Kokoro(KDIR+"/kokoro-v1.0.onnx",KDIR+"/voices-v1.0.bin")
def say(text,sp=0.93,voice="af_heart"):
    text=re.sub(r"\bPOV\b:?","Point of view.",text);text=text.replace("R&B","R and B").replace("K-pop","K pop").replace("TraineeTrail","Trainee Trail")
    a,sr=k.create(text,voice=voice,speed=sp,lang="en-us")
    a=signal.resample_poly(a,SR,sr);return a/max(abs(a).max(),.01)*.9
CLIPS={0:[STORY["hook"]],1:[STORY.get("speak_q",STORY["question"])]+([STORY.get("speak","Option {L}.").replace("{L}",LET[i])+" "+o[0].upper()+o[1:]+"." for i,o in enumerate(STORY["options"])] if HASOPT else []),
 2:[STORY.get("cta","Comment your answer!")] if TIMER else ([STORY["explain"]] if FMT in("myth","learn","meme") and STORY.get("explain") else []),3:[STORY["reveal"]],4:["Want to be ready for moments like this? This app trains you."] if LEGACY else [PITCH],
 5:["Film yourself. Get feedback on your singing, dancing or rapping."],6:["Want to audition one day? Train for that too."],7:["Coming soon. Follow!"]}
if STORY.get("pitch","short")=="short":  # short pitch: people scroll away from long ads
    CLIPS[4]=[PITCH_LINE];CLIPS[5]=[];CLIPS[6]=["Want to audition one day? Train for that too."];CLIPS[7]=["Follow!"]
if STORY.get("end_after_payoff"):  # test: the video ends right after the payoff, no ad scenes
    for _s in (4,5,6,7): CLIPS[_s]=[]
if FMT=="rhyme":  # each word is its own clip, placed on the beat
    CLIPS[1]=[x for r in STORY["rows"] for x in (r["line"],r["w"])];CLIPS[2]=[]
BEATS=STORY.get("beats")   # story mode: a list of short beats, each with its own text, voice, moves, camera and sounds
VOICES={"n":("af_heart",.98),"me":("af_bella",1.0),"f":("am_puck",1.0),"j":("bm_george",.97)}   # narrator, main character, friend, judge
if BEATS: CAPS=[b["t"] for b in BEATS];CLIPS={}
V={s:[say(t,1.15 if (s==1 and FMT=="rhyme") else (1.12 if (s==1 and j) else .93)) for j,t in enumerate(ts)] for s,ts in CLIPS.items()}
if FMT=="rhyme":
    def trim(a):
        i=int(np.argmax(np.abs(a)>.04));return a[max(i-int(.02*SR),0):]
    V[1]=[trim(a) for a in V[1]]
    if STORY.get('silent',True): V[1]=[a*0 for a in V[1]]   # nobody raps for you: the video only shows the words and the ball on the beat
    _B=60/STORY.get("bpm_game",80);L0=lambda a:len(a)/SR
    for _i in range(0,len(V[1]),2):  # speed the spoken line up until it fits in 2.8 beats, so the last word lands on the beat
        _sp=1.15;_t=CLIPS[1][_i]
        while L0(V[1][_i])>2.8*_B and _sp<1.9:
            _sp+=.1;V[1][_i]=trim(say(_t,_sp))
L=lambda a:len(a)/SR

def trim_(a):   # cut the silence Kokoro puts before and after a line, so there is no dead air between beats
    w=np.where(np.abs(a)>.02)[0];return a[max(w[0]-int(.02*SR),0):min(w[-1]+int(.06*SR),len(a))]
GAP=.2  # silence between the spoken options so each one is clear
place={};D=[]
if BEATS:
    OPT_T=[];TIMER=0
    for s_,b_ in enumerate(BEATS):
        v_=b_.get('v',b_['t']);vn,sp_=VOICES[b_.get('who','n')]
        if b_.get('who')=='f' and STORY.get('fvoice'): vn=STORY['fvoice']
        vn=b_.get('voice',vn)
        V[s_]=[trim_(say(v_,b_.get('sp',sp_),vn))] if v_ else [];place[s_]=[.06]
        D.append(max(b_.get('d',0),(L(V[s_][0])+.06+max(b_.get('pad',.3),.3 if s_ else .15)) if v_ else 0))
    D[-1]+=.35
else:
    D.append(max(2.4 if FMT!="abc" else 3.4,L(V[0][0])+.6,STORY.get("sting_at",1.4)+1.6 if FMT=="abc" else 0));place[0]=[.25]
    t=.25;pl=[];opt=[]
    for j,a in enumerate(V[1]):
        pl.append(t)
        if j: opt.append(t)
        t+=L(a)+(GAP if j else .2)
    NOTE_AT=t+.1
    if FMT=="challenge" and not STORY.get("beat"): t+=2.4   # the reference note only exists in note challenges; no dead wait before the timer in the others
    place[1]=pl;D.append(t+.1);OPT_T=opt
    D.append(TIMER if TIMER else (L(V[2][0])+.7 if V[2] else 0));place[2]=[.1]
    if FMT=="rhyme":
        BEAT=60/STORY.get("bpm_game",80);NR=len(STORY["rows"]);RB=STORY.get("beats_row",6);NB=RB*NR;place[1]=[(1+RB*k+o)*BEAT for k in range(NR) for o in (0,RB-1)];D[1]=(NB+2)*BEAT;D[2]=0   # one board only, no second 'your turn' scene
    D.append(max(2.6,L(V[3][0])+.6+(.7 if STORY.get("end_after_payoff") else 0)));place[3]=[.1]
    for s in (4,5,6,7): place[s]=[.2];D.append(L(V[s][0])+.45 if V[s] else 0)
D=[round(d*FPS)/FPS for d in D];starts=list(np.cumsum([0]+D[:-1]));dur=float(sum(D));CR=STORY.get("sting_at",1.4)
print("length",round(dur,1),"options at",[round(x,2) for x in OPT_T],flush=True)
N=int(dur*SR)+SR;mix={n:np.zeros(N) for n in("vo","sing","fx","beat")}
def put(track,t,a):
    i=int(t*SR);a=a[:N-i];mix[track][i:i+len(a)]+=a
for s in V:
    for off,a in zip(place[s],V[s]): put("vo",starts[s]+off,a)
# ---- sung voice: harmonic source -> vowel formants ----
def sing(freq,amp):
    ph=2*np.pi*np.cumsum(freq)/SR;x=np.zeros(len(freq))
    for h in range(1,26): x+=np.where(freq*h<9000,np.sin(h*ph)/h**1.1,0)
    y=0
    for f,bw,g in((800,90,1),(1150,110,.55),(2900,200,.22),(3400,250,.1)):
        sos=signal.butter(2,[f-bw,f+bw],"bandpass",fs=SR,output="sos");y=y+g*signal.sosfilt(sos,x)
    br=signal.sosfilt(signal.butter(2,[3000,6500],"bandpass",fs=SR,output="sos"),rng.standard_normal(len(freq)))*.03
    return (y*1.6+br)*amp
hz=lambda m:440*2**((np.asarray(m)-69)/12)
def melody(notes,vib=.3):
    d=sum(n[1] for n in notes);t=np.arange(int(d*SR))/SR;m=np.zeros(len(t));p=0
    for i,(note,dd) in enumerate(notes):
        a,b=int(p*SR),int((p+dd)*SR);m[a:b]=note;p+=dd
    m=signal.sosfilt(signal.butter(1,18,fs=SR,output="sos"),m)  # glide between notes
    m=m+vib*np.sin(2*np.pi*5.6*t)*np.clip((t-.25)/.4,0,1)
    amp=np.minimum(t*14,1)*np.minimum((d-t)*10,1)*(.75+.25*np.sin(2*np.pi*.9*t));return m,amp
m,amp=melody([tuple(x) for x in STORY.get("melody",[(64,.45),(67,.45),(71,.5)])])
if BEATS: STORY["sting"]="none"
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import attention
put("fx",0,attention.for_story(STORY["id"],SR)*.55)   # every video starts with an attention sound
if STORY["sting"]!="none": put("sing",starts[0],sing(hz(m),amp)[:int((CR+1.3 if STORY["sting"]=="music_stop" else 1.4)*SR)]*.55)
# the crack: pitch flips up, wobbles, breaks into breath
tc=np.arange(int(.55*SR))/SR;mc=np.where(tc<.09,83+rng.normal(0,.6,len(tc)),71-np.clip((tc-.09)*14,0,12)+rng.normal(0,.5,len(tc))*(tc>.09))
ac=np.where(tc<.09,.9,np.clip(1-(tc-.09)*2.4,0,1)*(.5+.5*np.abs(np.sin(tc*70))));cr=sing(hz(mc),ac)*.55
cr+=signal.sosfilt(signal.butter(2,[2000,6000],"bandpass",fs=SR,output="sos"),rng.standard_normal(len(tc)))*np.clip(1-tc*2,0,1)*.08
if STORY["sting"]=="oops":
    to=np.arange(int(.5*SR))/SR;cr=np.sin(2*np.pi*np.cumsum(620-900*to)/SR)*np.exp(-to*4)*.45
elif STORY["sting"]=="gasp":
    to=np.arange(int(.6*SR))/SR;cr=signal.sosfilt(signal.butter(2,[800,3500],"bandpass",fs=SR,output="sos"),rng.standard_normal(len(to)))*np.sin(np.pi*np.clip(to/.6,0,1))*.35
if STORY["sting"]=="music_stop":
    # backing music (pad + bass + kick/hat) that stops dead at CR with a short tape-stop
    L=int((CR+.45)*SR);tb=np.arange(L)/SR;stop=np.clip(tb-CR,0,None)
    fm=np.exp(-stop*7);ph=np.cumsum(fm)/SR;g=np.where(tb<CR,1,np.clip(1-stop/.4,0,1))
    pad=sum(np.sin(2*np.pi*f*ph)+.4*np.sin(4*np.pi*f*ph) for f in (220,277.2,329.6))*.08
    bass=np.sin(2*np.pi*110*ph)*(.5+.5*(np.sin(2*np.pi*tb*(BPMQ/60)*.5)>0))*.16
    bk=(pad+bass)*g*np.minimum(tb*6,1)
    kk_=np.arange(int(.35*SR))/SR;kick=np.sin(2*np.pi*(45*kk_+90*(1-np.exp(-kk_*28))/28))*np.exp(-kk_*11);hat=np.diff(rng.standard_normal(1500),prepend=0)*np.exp(-np.arange(1500)/220.)
    bt=60/104
    for b_ in range(int(CR/bt)+1):
        if b_*bt<CR: put("beat",b_*bt,kick*.5);put("beat",b_*bt+bt/2,hat*.12)
    put("beat",0,bk);cr=np.zeros(8)
if STORY["sting"]!="none": put("sing",starts[0]+CR,cr)
if FMT in("abc",):
    m,amp=melody([(67,.5),(71,.5),(74,1.3)],.45);put("sing",starts[3]+1.55,sing(hz(m),amp)*.55)
# applause
def applause(d):  # soft crowd wash, no sharp clicks
    n=int(d*SR);imp=(rng.random(n)<.03)*rng.random(n);k=np.exp(-np.arange(400)/60.)
    c=np.convolve(imp,k)[:n];c=signal.sosfilt(signal.butter(2,[600,4500],"bandpass",fs=SR,output="sos"),c)
    t=np.arange(n)/SR;c=c*np.clip(t*3,0,1)*np.clip((d-t)*2.5,0,1);return c/abs(c).max()*.16
tt=np.arange(int(.1*SR))/SR
if FMT in("abc","challenge") and not BEATS: put("fx",starts[3]+(2.2 if FMT=="abc" else .6),applause(1.35))
BEATCH=FMT=="challenge" and STORY.get("beat")
if FMT=="challenge" and not BEATCH:
    # reference note (scene 1) and the long note to hold (scene 2): same pitch, steady, no big wobble
    m,amp=melody([(NOTE,2.2)],.12);put("sing",starts[1]+NOTE_AT,sing(hz(m),amp)*.6)
    m,amp=melody([(NOTE,10)],.12);put("sing",starts[2]+1.3,sing(hz(m),amp)*.6)
if FMT=="challenge":
    for j in range(10): put("fx",starts[2]+1.3+j,np.sin(2*np.pi*2400*tt)*np.exp(-tt*60)*.12)
    put("fx",starts[2]+11.3,np.sin(2*np.pi*1568*np.arange(int(.35*SR))/SR)*np.exp(-np.arange(int(.35*SR))/SR*9)*.3)
# risers and impacts: a rising sweep into the reveal, a hit on the reveal and a soft hit on the hook
def riser(d):
    n=int(d*SR);t=np.arange(n)/SR;f=300*(2**(2.2*t/d));ph=2*np.pi*np.cumsum(f)/SR
    nz=signal.sosfilt(signal.butter(2,[1500,7000],"bandpass",fs=SR,output="sos"),rng.standard_normal(n))
    y=(np.sin(ph)*.5+nz*.8)*(t/d)**2.2;y[-int(.03*SR):]*=np.linspace(1,0,int(.03*SR));return y/abs(y).max()
def impact(g=1.):
    n=int(.9*SR);t=np.arange(n)/SR;f=45+90*np.exp(-t*14);y=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.5)
    y+=signal.sosfilt(signal.butter(2,[800,6000],"bandpass",fs=SR,output="sos"),rng.standard_normal(n))*np.exp(-t*18)*.5
    return y/abs(y).max()*g
# sound-effect library (own synthesis, nothing copied): used sparingly, each one supports a moment in the story
def _bp(x,lo,hi): return signal.sosfilt(signal.butter(2,[lo,hi],"bandpass",fs=SR,output="sos"),x)
def whoosh(d=.5):
    n=int(d*SR);t=np.arange(n)/SR;nz=rng.standard_normal(n);env=np.sin(np.pi*np.clip(t/d,0,1))**2
    y=np.zeros(n);k=40
    for i in range(k): a=int(i*n/k);b=int((i+1)*n/k);c=500+5000*(i/k)**1.5;y[a:b]=_bp(nz,c*.7,c*1.3)[a:b]
    y*=env;return y/abs(y).max()
def heartbeat(d,bpm=70):
    n=int(d*SR);y=np.zeros(n);step=60/bpm;tt=np.arange(int(.25*SR))/SR
    thud=np.sin(2*np.pi*55*tt)*np.exp(-tt*22)
    for k in range(int(d/step)):
        for off,g in((0,1),(.27,.7)):
            i=int((k*step+off)*SR);a=thud[:max(0,min(len(thud),n-i))]*g;y[i:i+len(a)]+=a
    return y
def trombone(d=1.6):
    n=int(d*SR);t=np.arange(n)/SR;notes=[(233,.4),(220,.4),(208,.4),(196,.8)];f=np.zeros(n)
    p=0
    for hz_,dd in notes:
        a,b=int(p*SR),min(n,int((p+dd)*SR));f[a:b]=hz_;p+=dd
    f[int(p*SR-.0):]=f[int(p*SR-.0):]
    f=np.where(f==0,196,f);f[int(1.2*SR):]=196*2**(-np.clip((t[int(1.2*SR):]-1.2)*.9,0,.9)/12*3)  # final note slides down
    ph=2*np.pi*np.cumsum(f)/SR;y=sum(np.sin(h*ph)/h for h in range(1,9));y=y*np.clip(t*30,0,1)*np.clip((d-t)*8,0,1)*(1+.08*np.sin(2*np.pi*5*t))
    return y/abs(y).max()
def scratch():
    n=int(.35*SR);t=np.arange(n)/SR;f=600*np.exp(-t*6)+150;ph=2*np.pi*np.cumsum(f)/SR
    y=(np.sign(np.sin(ph))*.6+rng.standard_normal(n)*.4);y=_bp(y,700,6000)*np.clip(1-t/.35,0,1)*np.clip(t*60,0,1);return y/abs(y).max()
def sfx_named(name):
    return {"whoosh":lambda:whoosh(.5)*.35,"heartbeat":lambda:heartbeat(3,72)*.5,"trombone":lambda:trombone()*.3,"scratch":lambda:scratch()*.35,"boom":lambda:impact(.6),"riser":lambda:riser(1.0)*.25}[name]()
# story-specific effects: "sfx":[[scene, seconds into the scene, "name"], ...]; abc quizzes get a heartbeat under the countdown
for sc_,off_,nm_ in STORY.get("sfx",[]): put("fx",starts[sc_]+off_,sfx_named(nm_))
if FMT=="abc" and "sfx" not in STORY and not BEATS: put("fx",starts[2]-.05,heartbeat(3.2,72)*.4)
if FMT!="rhyme" and not BEATS:
    if starts[3]>1.4: put("fx",starts[3]-.9,riser(.9)*.22)
    put("fx",starts[3],impact(.4))
# countdown ticks (3,2,1)
tt=np.arange(int(.1*SR))/SR
for j in range(3 if FMT=="abc" and not BEATS else 0): put("fx",starts[2]+j,np.sin(2*np.pi*(1500 if j<2 else 2000)*tt)*np.exp(-tt*45)*.3)
GS=STORY.get("groove",STORY.get("style","pop"));KEY=STORY.get("key",57)
def lay(t0,t1,g,lite,bpm=None):
    if t1-t0<.5: return
    b_=bed(GS,bpm or (BPMA if not lite else BPMQ),t1-t0,SR,rng,KEY,lite);b_[:SR//20]*=np.linspace(0,1,SR//20);put("beat",t0,b_*g)
if BEATS:
    def sung(notes,g=.6):
        m_,a_=melody(notes);return sing(hz(m_),a_)*g
    def crackv():   # a sung line that breaks, like in the very first video
        x=sung([(64,.35),(67,.35),(71,.45)],.75);return np.concatenate([x[:-int(.08*SR)],cr*1.1])
    def tick(): x=np.arange(int(.1*SR))/SR;return np.sin(2*np.pi*1500*x)*np.exp(-x*45)*.3
    def ding(): x=np.arange(int(.6*SR))/SR;return (np.sin(2*np.pi*1319*x)+.5*np.sin(2*np.pi*1976*x))*np.exp(-x*7)*.25
    XTRA={"crack":crackv,"sing":lambda:sung([(64,.3),(67,.3),(71,.3),(72,.7)],.7),"mimi":lambda:sung([(60,.28),(62,.28),(64,.28),(65,.28),(67,.5)],.6),"tick":tick,"ding":ding,"clap":lambda:applause(1.5)*1.6,"hit":lambda:impact(.38)}
    for s_,b_ in enumerate(BEATS):
        for o_,n_ in b_.get("sfx",[]):
            if o_=="end": o_=(L(V[s_][0]) if V[s_] else 0)+.1   # right after the spoken line
            put("sing" if n_ in("crack","sing","mimi") else "fx",starts[s_]+o_,XTRA[n_]() if n_ in XTRA else sfx_named(n_))
        if b_.get("hold"):   # a long reference note to sing along with: [midi, seconds]
            put("sing",starts[s_]+.05,sung([tuple(b_["hold"])],.6))
        if b_.get("timer"):
            n_=3 if b_["timer"] in(1,True) else int(b_["timer"])
            for q_ in range(n_): put("fx",starts[s_]+q_*D[s_]/n_,tick()*(1 if n_==3 or q_>=n_-3 else .45))
    seg=None   # music runs through the whole video, except in beats with "stop" (silence makes the moment bigger)
    for s_,b_ in enumerate(BEATS+[{"stop":True}]):
        if b_.get("stop"):
            if seg is not None: lay(seg,starts[s_] if s_<len(BEATS) else dur,.6,False);seg=None
        elif seg is None: seg=starts[s_]
elif FMT in("myth","tip","callout","learn","meme"): lay(0,starts[4],.55,True)
elif FMT=="abc": lay(starts[1],starts[4],.55,True)
if FMT=="rhyme":
    _b=60/STORY.get("bpm_game",80);lay(0,max(starts[1]-3*_b,0),.5,True);lay(starts[1]-3*_b,starts[3],1.0,False,STORY.get("bpm_game",80))  # downbeat of the beat = start of first line
if BEATCH:
    lay(0,starts[2]+1.3,.3,True)   # soft bed under the intro so there is never dead air
    lay(starts[2]+1.3,starts[2]+11.4,.8,False)
    lay(starts[2]+11.4,starts[4],.5,True)   # keep the beat going under the reveal: no silent gap before the TraineeTrail part
if not BEATS: lay(starts[4],dur,.85,False)
vo=mix["vo"];env=signal.sosfilt(signal.butter(1,6,fs=SR,output="sos"),np.abs(vo))
duck=1-np.clip(env*6,0,1)*(.2 if FMT in("rhyme",) or BEATCH else .7)  # rap/beat challenges: keep the beat loud under the voice
x=vo*1.0+mix["sing"]*(1-np.clip(env*6,0,1)*.45)+mix["fx"]*.9+mix["beat"]*duck*.8
x=np.tanh(x*1.1)*.92;x=x[:int(dur*SR)];x[-SR//2:]*=np.linspace(1,0,SR//2);sf.write(f"{TAG}_mix.wav",x,SR)
if sys.argv[1]=="audio":
    for n_,a in mix.items(): sf.write(f"{TAG}_layer_{n_}.wav",a[:int(dur*SR)],SR)
    print("starts",[round(v,2) for v in starts]);sys.exit()
print("peak",abs(x).max().round(2),"rms",np.sqrt((x**2).mean()).round(3),flush=True)
font=base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"Poppins-Bold.ttf"),"rb").read()).decode()
html="<style>@font-face{font-family:PB;src:url(data:font/ttf;base64,%s)}</style><canvas id=c width=1080 height=1920></canvas><script>%s</script>"%(font,open("scene.js").read())
with sync_playwright() as p:
    b=p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]);pg=b.new_page();errs=[];pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.set_content(html);pg.evaluate("document.fonts.load('40px PB')")
    if errs: sys.exit(str(errs))
    pg.evaluate("([d,c,o,r,n,st])=>{D=d.map(Number);CAPS=c;OPT_T=o;CR=r;APPNAME=n;STORY=st}",[D,CAPS,OPT_T,CR,NAME,STORY])
    if sys.argv[1]=="posesheet":
        from PIL import Image
        names=pg.evaluate("Object.keys(POSE)");cols=6;rows=(len(names)+cols-1)//cols;sheet=Image.new("RGB",(270*cols,480*rows))
        for i,nm in enumerate(names):
            sheet.paste(Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"poseFrame('{nm}')")))).resize((270,480)),(i%cols*270,i//cols*480))
        sheet.save("posesheet.png");print(names);sys.exit()
    if sys.argv[1]=="stills":
        from PIL import Image
        NB=len(D) if BEATS else 8;sheet=Image.new("RGB",(360*4,640*((NB+3)//4)))
        for i in range(NB):
            at=starts[i]+D[i]*.8 if i!=1 or BEATS else starts[1]+(OPT_T[1]+.9 if len(OPT_T)>1 else D[1]*.7)
            if os.environ.get("STILL_AT"): at=float(os.environ["STILL_AT"])+i*.12   # a burst of 8 frames to check one movement
            sheet.paste(Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"frame({at})")))).resize((360,640)),(i%4*360,i//4*640))
        sheet.save("stills.png")
    else:
        N=int(round(dur*FPS));CH=90;MAXCH=int(os.environ.get("MAXCH","2"));done=0
        for c_ in range(0,N,CH):
            seg=f"{TAG}_seg_{c_//CH:03d}.mp4"
            if os.path.exists(seg): continue
            if done>=MAXCH: break
            f=subprocess.Popen(["ffmpeg","-y","-v","error","-f","image2pipe","-framerate",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p",f"{TAG}_tmp_seg.mp4"],stdin=subprocess.PIPE)
            for n_ in range(c_,min(c_+CH,N)): f.stdin.write(base64.b64decode(pg.evaluate(f"frame({n_/FPS})")))
            f.stdin.close()
            if f.wait()==0: os.replace(f"{TAG}_tmp_seg.mp4",seg);done+=1
        segs=[f"{TAG}_seg_{k:03d}.mp4" for k in range((N+CH-1)//CH)]
        if all(os.path.exists(x) for x in segs):
            open(f"{TAG}_segs.txt","w").write("".join(f"file '{x}'\n" for x in segs))
            subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-i",f"{TAG}_segs.txt","-i",f"{TAG}_mix.wav","-c:v","copy","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",f"{TAG}_tmp.mp4"],check=True)
            os.makedirs(OUTDIR,exist_ok=True);os.replace(f"{TAG}_tmp.mp4",f"{OUTDIR}/{TAG}.mp4");print("FINISHED")
        else: print("progress",sum(os.path.exists(x) for x in segs),"of",len(segs))
    if errs: print(errs)
    b.close()
