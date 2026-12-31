import math, subprocess, sys, json, random, numpy as np, skia, soundfile as sf
from PIL import Image
W,H,FPS,SR=1080,1920,30,24000
D='/home/claude/snow/'
T_=json.load(open(D+'timeline.json')); ST=T_['start']; DUR=T_['dur']; TOTAL=ST[16]
LINES=json.load(open(D+'vo/lines.json'))
PREVIEW='preview' in sys.argv
def lut(g): return np.array([min(255,int(255*(i/255)**g*1.03)) for i in range(256)],np.uint8)
NIGHT={'Nn','En','Pn','H'}
_bg={}; _ly={}
def bg(n):
    if n not in _bg:
        a=np.array(Image.open(D+f'bg_{n}.png').convert('RGB').resize((W,H),Image.LANCZOS))
        _bg[n]=lut(.72 if n in NIGHT else .84)[a]
    return _bg[n]
def raw(name,i):
    import os
    def rd(k):
        f=D+f'L_{name}_{k:03d}.png'
        return np.array(Image.open(f).convert('RGBA').resize((W,H),Image.BILINEAR)) if os.path.exists(f) else None
    a=rd(i)
    if a is not None: return a
    p,q=rd(i-1),rd(i+1)
    if p is None or q is None: return p if p is not None else q
    p=p.astype(np.float32); q=q.astype(np.float32)
    pa=p[...,3:]/255; qa=q[...,3:]/255; al=(pa+qa)/2
    rgb=(p[...,:3]*pa+q[...,:3]*qa)/2/np.maximum(al,1e-4)
    return np.dstack([rgb,al*255]).clip(0,255).astype(np.uint8)
def layer(name,i,n):
    """character frame: (slice_y, slice_x, rgb, alpha)"""
    a=raw(name,i)
    if a is None: return None
    al=a[...,3].astype(np.float32)/255
    al=np.clip((al-.03)/.97,0,1)
    ys,xs=np.nonzero(al>.01)
    if len(ys)==0: return None
    y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
    al=al[y0:y1,x0:x1]; rgb=lut(.66 if n in NIGHT else .74)[a[y0:y1,x0:x1,:3]].astype(np.float32)
    # feather faint shadow at the render-window edges
    h,w=al.shape; f=110 if name=='clear' else 40
    rx=np.minimum(1,np.minimum(np.arange(w),np.arange(w)[::-1])/f); ry=np.minimum(1,np.minimum(np.arange(h),np.arange(h)[::-1])/f)
    edge=np.minimum.outer(ry,rx); al=np.where(al<.93,al*edge*edge*(.7 if name=='clear' else 1),al)
    return (y0,y1,x0,x1,rgb,al[...,None])
def plate(n,name=None,i=0):
    base=bg(n)
    out=np.dstack([base,np.full((H,W),255,np.uint8)])
    if name:
        l=layer(name,i,n)
        if l:
            y0,y1,x0,x1,rgb,al=l
            reg=out[y0:y1,x0:x1,:3].astype(np.float32)
            out[y0:y1,x0:x1,:3]=(rgb*al+reg*(1-al)).astype(np.uint8)
    return skia.Image.fromarray(out)
HEAD={}
for n in ('s1','walk','white','call','clear','flag','wave'):
    try: HEAD[n]={int(k):v for k,v in json.load(open(D+f'head_{n}.json')).items()}
    except Exception: HEAD[n]={}
def C(h,a=255): return skia.ColorSetARGB(int(max(0,min(255,a))),(h>>16)&255,(h>>8)&255,h&255)
def P(col=0xFFFFFF,a=255,stroke=0,blur=0,mode=None):
    p=skia.Paint(AntiAlias=True,Color=C(col,a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    if mode is not None: p.setBlendMode(mode)
    return p
def R(x,y,w,h): return skia.Rect.MakeXYWH(x,y,w,h)
def rr(c,x,y,w,h,r,p): c.drawRoundRect(R(x,y,w,h),r,r,p)
tf=lambda f: skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/google-fonts/'+f)
BOLD=tf('Poppins-Bold.ttf')
def text(c,s,x,y,size,col=0xFFFFFF,a=255,maxw=980,shadow=True):
    f=skia.Font(BOLD,size); f.setSubpixel(True)
    while f.measureText(s)>maxw: size-=2; f.setSize(size)
    x-=f.measureText(s)/2
    if shadow: c.drawString(s,x,y+4,f,P(0x000000,a*.8,blur=10))
    c.drawString(s,x,y,f,P(col,a))
cl=lambda x:max(0.0,min(1.0,x))
def inout(x): x=cl(x); return x*x*(3-2*x)
def back(x): x=cl(x)-1; return 1+2.7*x**3+1.7*x**2
ORANGE,RED,GREEN,YEL,BLUE=0xFF7A1A,0xFF3B3F,0x35D07F,0xFFD23F,0x59C2FF
def chip(c,label,x,y,t,col,fg=0xFFFFFF,size=54):
    if t<=0: return
    o=back(t/.3); f=skia.Font(BOLD,size); w=f.measureText(label)+70
    c.save(); c.translate(x,y); c.scale(o,o); rr(c,-w/2,-52,w,104,52,P(0x000000,130,blur=20)); rr(c,-w/2,-52,w,104,52,P(col,238)); text(c,label,0,size*.35,size,fg,shadow=False); c.restore()
def flakes(c,T,n,size,speed,wind,alpha,seed,blur=0):
    r=random.Random(seed); p=P(0xFFFFFF,alpha,blur=blur)
    for i in range(n):
        x0=r.uniform(0,W+400); y0=r.uniform(0,H); s=r.uniform(.6,1.3); ph=r.uniform(0,6.28)
        y=(y0+T*speed*s)%(H+40)-20
        x=(x0+T*wind*s+22*math.sin(T*1.7*s+ph))%(W+400)-200
        c.drawCircle(x,y,size*s,p)
def snow(c,T,heavy=0.0):
    flakes(c,T,420,1.8,120,35+600*heavy,170,1)
    flakes(c,T,150,3.6,210,70+900*heavy,190,2,1.2)
    flakes(c,T,26,9,380,150+1200*heavy,120,3,5)
    if heavy>0: flakes(c,T,int(700*heavy),4,420,1500,200,4,2)
def breath(c,T,head):
    if not head: return
    hx,hy=head[0]*W,head[1]*H+16
    for k in range(2):
        u=((T+k*.25)%1.9)/1.0
        if u<1:
            c.drawCircle(hx-10-40*u,hy+18-24*u,6+24*u,P(0xEAF2FF,95*(1-u)*min(1,u*6),blur=9))
def cam(c,z,fx,fy,sh=(0,0)):
    cw,ch=W/z,H/z; x=max(0,min(W-cw,fx*W-cw/2+sh[0])); y=max(0,min(H-ch,fy*H-ch/2+sh[1]))
    c.scale(z,z); c.translate(-x,-y)
def hand(T,amp=3): return (amp*math.sin(T*2.1)+amp*.5*math.sin(T*5.3),amp*math.cos(T*1.7)+amp*.4*math.sin(T*4.1))
S=skia.SamplingOptions(skia.CubicResampler.Mitchell())
def put_img(c,img,a=1.0):
    p=skia.Paint(AntiAlias=True); p.setAlphaf(cl(a)); c.drawImageRect(img,R(0,0,W,H),R(0,0,W,H),S,p,skia.Canvas.kFast_SrcRectConstraint)
def lidx(name,t,n):
    return min(n-1,max(0,int(t*15)))
NF={l['name']:sum(s[1] for s in l['seq']) for l in T_['layers']}
def person(c,T,name,bgn,t,loop=False):
    i=int(t*15); i=i%NF[name] if loop else min(NF[name]-1,max(0,i))
    put_img(c,plate(bgn,name,i)); breath(c,T,HEAD[name].get(i))
PLOW=json.load(open(D+'plow.json'))
def plow_layer():
    if 'plow' not in _ly:
        a=np.array(Image.open(D+'L_plow_000.png').convert('RGBA').resize((W,H),Image.LANCZOS))
        a[...,:3]=lut(.66)[a[...,:3]]; al=a[...,3].copy(); al[al<40]=0; a[...,3]=al
        _ly['plow']=skia.Image.fromarray(a)
    return _ly['plow']
def glow(c,x,y,r,col,a): c.drawCircle(x,y,r,P(col,a,blur=r*.6,mode=skia.BlendMode.kScreen))
# ---- scenes: (start line, end line, function)
def s_slide(c,t,d,T):
    u=inout(t/d); z=1.02+.33*u
    shake=26*max(0,1-abs(t-.55)*3)
    cam(c,z,.55+.17*u,.52+.02*u,(hand(T)[0]+shake*math.sin(t*60),hand(T)[1]+shake*math.cos(t*47)))
    person(c,T,'s1','A',t)
    snow(c,T)
    c.restore(); c.save()
    if t<ST[1]-ST[0]:
        chip(c,'YOUR CAR IS STUCK',540,470,t-.5,RED)
    else:
        a=t-(ST[1]-ST[0]); chip(c,'NO HOUSES. NO LIGHTS.',540,430,a,0x12151D,size=46); chip(c,'10°F',540,560,a-1.6,BLUE,0x04121F,size=78)
def s_walk(c,t,d,T):
    u=inout(t/d); cam(c,1.2+.2*u,.36,.56,hand(T,4)); person(c,T,'walk','A',t); snow(c,T,.08*u); c.restore(); c.save()
    chip(c,'WALK FOR HELP?',540,470,t-.3,ORANGE)
def s_white(c,t,d,T):
    u=inout(t/(d-.4)); cam(c,1.05+.15*u,.45,.52,hand(T,3+10*u)); person(c,T,'white','B',t)
    c.drawRect(R(0,0,W,H),P(0xDDE6F2,200*u)); snow(c,T,.25+.75*u); c.restore(); c.save()
    chip(c,'STOP!',540,470,t-.05,RED,size=110); chip(c,'WHITEOUT',540,640,t-1.0,0x12151D); chip(c,'YOU CAN LOSE THE ROAD',540,760,t-1.9,0x12151D,size=44)
def s_call(c,t,d,T):
    cam(c,1.3+.12*inout(t/d),.58,.5,hand(T)); person(c,T,'call','B',t); snow(c,T,.1); c.restore(); c.save()
    chip(c,'STAY WITH YOUR CAR',540,450,t-.15,GREEN,0x042515); chip(c,'CALL 911',540,590,t-1.3,RED,size=72)
def s_engine(c,t,d,T):
    on=cl((t-1.0)/.2); v=7*on*(1-cl((t-1.4)/1)*.8)
    cam(c,1.06+.1*inout(t/d),.62,.52,(hand(T)[0]+v*math.sin(t*75),hand(T)[1]+v*math.cos(t*91)))
    put_img(c,plate('E')); snow(c,T,.1); c.restore(); c.save()
    chip(c,'FREEZING',540,450,t-.1,BLUE,0x04121F); chip(c,'ENGINE ON',540,590,t-1.0,ORANGE)
PIPE=(.45,.58)   # set from the rendered view
def s_pipe(c,t,d,T):
    u=inout(t/d); px,py=PIPE[0]*W,PIPE[1]*H
    cam(c,1.0+.35*u,PIPE[0],PIPE[1]-.04,hand(T)); put_img(c,plate('Cb'))
    r=random.Random(12); k=cl((t-.8)/1.5)
    for i in range(70):
        q=(T*.28+r.random())%1
        x=px+(r.uniform(-30,30))-q*r.uniform(-60,260); y=py-q*r.uniform(160,620)+20*math.sin(T*2+i)
        c.drawCircle(x,y,18+80*q,P(0xA9C25A,70*(1-q)*k,blur=26))
    c.drawCircle(px,py,120+14*math.sin(t*7),P(RED,255*cl((t-.3)/.3),stroke=12))
    snow(c,T,.05); c.restore(); c.save()
    two=ST[7]-ST[6]
    if t>two: rr(c,14,14,W-28,H-28,50,P(RED,80+100*(.5+.5*math.sin(t*6)),stroke=22,blur=18))
    chip(c,'TAILPIPE BLOCKED',540,450,t-.4,RED); chip(c,'CARBON MONOXIDE',540,590,t-two-.2,0x12151D); chip(c,'NO SMELL. NO COLOR.',540,720,t-two-1.0,0x12151D,size=44)
def s_clear(c,t,d,T):
    sw=1.25; cam(c,1.12+.1*inout(t/d),PIPE[0]-.05,PIPE[1]-.06,hand(T))
    person(c,T,'clear','Cb' if t<sw else 'Cc',t)
    if t>sw-.15:
        u=cl((t-sw+.15)/.7); r=random.Random(3)
        for i in range(60):
            a=r.uniform(3.4,6.0); v=r.uniform(80,300)
            c.drawCircle(PIPE[0]*W+math.cos(a)*v*u,PIPE[1]*H+math.sin(a)*v*u+260*u*u,r.uniform(5,20),P(0xF4F8FF,230*(1-u),blur=3))
    snow(c,T,.05); c.restore(); c.save()
    chip(c,'CLEAR THE PIPE FIRST',540,450,t-.1,ORANGE); chip(c,'PIPE CLEAR  ✓' if False else 'PIPE CLEAR',540,590,t-sw,GREEN,0x042515)
def ring(c,x,y,r,frac,big,small,col):
    c.drawCircle(x,y,r+28,P(0x070B14,220)); c.drawCircle(x,y,r,P(0xFFFFFF,45,stroke=24))
    c.drawArc(R(x-r,y-r,2*r,2*r),-90,360*frac,False,P(col,255,stroke=24))
    text(c,big,x,y+18,82,shadow=False); text(c,small,x,y+70,32,col,shadow=False)
def s_run(c,t,d,T):
    cam(c,1.18-.1*inout(t/d),.62,.52,hand(T)); put_img(c,plate('E')); snow(c,T,.1); c.restore(); c.save()
    u=inout((t-.4)/1.8)
    if t>.2: ring(c,540,520,170,u/6,f'{int(round(10*u))} MIN','EVERY HOUR',GREEN)
    chip(c,'WINDOW CRACKED',540,800,t-2.8,BLUE,0x04121F)
def s_unseen(c,t,d,T):
    cam(c,1.3-.25*inout(t/d),.66,.53,hand(T))
    put_img(c,plate('A')); put_img(c,plate('Nn'),inout(t/.9)); snow(c,T,.25); c.restore(); c.save()
    chip(c,"YOU'RE WARM",540,450,t-.1,ORANGE); chip(c,'BUT INVISIBLE',540,590,t-1.2,RED)
def s_flag(c,t,d,T):
    u=inout(t/d); cam(c,1.02+.2*u,.42,.45,hand(T)); person(c,T,'flag','D',t)
    c.drawCircle(FLAG[0]*W,FLAG[1]*H,85+10*math.sin(t*7),P(YEL,255*cl((t-.4)/.3),stroke=11))
    snow(c,T,.15); c.restore(); c.save()
    chip(c,'TIE BRIGHT CLOTH',540,400,t-.2,ORANGE)
FLAG=(.36,.31)
def s_dome(c,t,d,T):
    u=inout(t/d); cam(c,1.0+.22*u,.46,.49,hand(T)); put_img(c,plate('En'))
    glow(c,DOME[0]*W,DOME[1]*H,200,0xFFC070,60*cl((t-.4)/.3)*(.85+.15*math.sin(t*5)))
    snow(c,T,.2); c.restore(); c.save()
    chip(c,'DOME LIGHT ON',540,450,t-.2,YEL,0x231A00); chip(c,'ONLY WHILE ENGINE RUNS',540,585,t-1.6,0x12151D,size=44)
DOME=(.44,.44)
def s_plow(c,t,d,T):
    cam(c,1.04+.04*inout(t/d),.45,.5,hand(T,4)); put_img(c,plate('Pn'))
    u=cl(t/d); sc=.22+.78*u**1.5; vx,vy=PLOW['vp'][0]*W,PLOW['vp'][1]*H
    c.save(); c.translate(vx,vy); c.scale(sc,sc); c.translate(-vx,-vy)
    fin=cl((u-.93)/.07)
    put_img(c,plow_layer())
    for k in ('hl','hr'):
        x,y=PLOW[k][0]*W,PLOW[k][1]*H; glow(c,x,y,90,0xFFE9B0,230); glow(c,x,y,260,0xFFD080,90)
    bx,by=PLOW['beacon'][0]*W,PLOW['beacon'][1]*H
    glow(c,bx,by,200,0xFF9500,90+150*max(0,math.sin(t*9)))
    c.restore()
    if fin>0: put_img(c,plate('H'),fin)
    snow(c,T,.3); c.restore(); c.save()
    chip(c,'HOURS LATER...',540,450,t-.1,0x12151D); chip(c,'AN ORANGE LIGHT',540,590,t-1.4,ORANGE)
def s_home(c,t,d,T):
    u=inout(t/d); cam(c,1.05+.1*u,.45,.52,hand(T)); person(c,T,'wave','H',t,loop=True)
    for k,x in (('beacon',0),):
        glow(c,PLOW[k][0]*W,PLOW[k][1]*H,190,0xFF9500,70+150*max(0,math.sin(T*9)))
    snow(c,T,.12); c.restore(); c.save()
    two=ST[15]-ST[14]
    if t<two:
        chip(c,"YOU'RE GOING HOME",540,450,t-1.1,GREEN,0x042515,size=60)
    else:
        a=t-two
        for i,lab in enumerate(('Stay with the car','Clear the tailpipe','10 minutes an hour','Make yourself visible')):
            o=inout((a-i*.3)/.35)
            if o<=0: continue
            y=300+i*128; x=90+(1-o)*1000
            rr(c,x,y,900,106,30,P(0x0A1222,225)); c.drawCircle(x+62,y+53,32,P(GREEN))
            c.drawLine(x+47,y+54,x+57,y+65,P(0x042515,stroke=10)); c.drawLine(x+57,y+65,x+79,y+41,P(0x042515,stroke=10))
            c.drawString(lab,x+120,y+69,skia.Font(BOLD,46),P())
        chip(c,'SAVE THIS',540,880,a-1.3,ORANGE)
SC=[(0,2,s_slide),(2,3,s_walk),(3,4,s_white),(4,5,s_call),(5,6,s_engine),(6,8,s_pipe),(8,9,s_clear),(9,10,s_run),(10,11,s_unseen),(11,12,s_flag),(12,13,s_dome),(13,14,s_plow),(14,16,s_home)]
def sstart(i): return 0 if i==0 else ST[i]
STAGE=[(0,'PROBLEM 1','STUCK',RED),(4,'FIX','STAY + CALL',GREEN),(5,'PROBLEM 2','COLD',RED),(6,'PROBLEM 3','BAD AIR',RED),(8,'FIX','CLEAR PIPE',GREEN),(10,'PROBLEM 4','UNSEEN',RED),(11,'FIX','GET SEEN',GREEN),(14,'DONE','SURVIVED',GREEN)]
vig=skia.Paint(); vig.setShader(skia.GradientShader.MakeRadial((540,900),1300,[C(0,0),C(0,0),C(0,150)],[0,.55,1]))
def scene(c,k,T):
    a,b,fn=SC[k]; s=sstart(a); d=(ST[b]-s)
    c.save(); c.save(); fn(c,T-s,d,T); c.restore(); c.restore()
def frame(c,T):
    k=[i for i,(a,b,f) in enumerate(SC) if sstart(a)<=T+1e-6][-1]
    c.clear(C(0)); scene(c,k,T)
    t=T-sstart(SC[k][0])
    if k>0 and t<.2 and SC[k][2] not in (s_unseen,):
        u=t/.2; pa,pb,_=SC[k-1]
        c.saveLayerAlpha(None,int(255*(1-u))); c.translate(540,960); c.scale(1+.18*u,1+.18*u); c.translate(-540,-960); scene(c,k-1,sstart(SC[k][0])-1/FPS); c.restore()
    c.drawRect(R(0,0,W,H),vig)
    text(c,'FIRST MINUTE STORY',540,150,30,0xE2EAFB,230)
    cur=[s for s in STAGE if sstart(s[0])<=T+1e-6][-1]
    age=T-sstart(cur[0]); o=back(age/.3)
    c.save(); c.translate(540,222); c.scale(o,o); rr(c,-250,-40,500,80,40,P(0x070B14,205)); c.drawCircle(-205,0,16,P(cur[3])); text(c,f'{cur[1]}: {cur[2]}',20,13,36,shadow=False); c.restore()
    c.drawRect(R(0,0,W,10),P(0xFFFFFF,60)); c.drawRect(R(0,0,W*T/TOTAL,10),P(ORANGE))
    for i in range(16):
        a,b=ST[i],ST[i]+DUR[i]
        if a-.04<=T<b+.06:
            s_=LINES[i][1].replace("ten degrees","10 degrees").replace("nine one one","911")
            f=skia.Font(BOLD,58); lines=[]; cur_=''
            for wd in s_.split():
                if f.measureText((cur_+' '+wd).strip())>830 and cur_: lines.append(cur_); cur_=wd
                else: cur_=(cur_+' '+wd).strip()
            lines.append(cur_); n=len(lines); o=back((T-a+.04)/.18)
            c.save(); c.translate(540,1405); c.scale(.92+.08*o,.92+.08*o)
            rr(c,-460,-68,920,n*80+46,34,P(0x000000,155))
            total=sum(len(x) for x in s_.split()); said=cl((T-a)/max(.1,b-a-.15))*total; acc=0
            for li,ln in enumerate(lines):
                x=-f.measureText(ln)/2
                for wd in ln.split():
                    c.drawString(wd,x,14+li*80,f,P(YEL if acc<=said<acc+len(wd) else 0xFFFFFF)); x+=f.measureText(wd+' '); acc+=len(wd)
            c.restore()
# ---------- audio
def audio():
    n=int(TOTAL*SR)+1; vo=np.zeros(n); mus=np.zeros(n); fx=np.zeros(n); rng=np.random.default_rng(2)
    def put(buf,at,a):
        i=max(0,int(at*SR)); m=min(len(a),n-i)
        if m>0: buf[i:i+m]+=a[:m]
    for i in range(16):
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',D+f'vo/l{i:02d}.wav','-af',
          'highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.2:g=3,treble=g=2:f=8000,acompressor=threshold=-18dB:ratio=3:attack=8:release=120:makeup=2,loudnorm=I=-17:TP=-2',
          '-ar','24000',D+f'v{i:02d}.wav'],check=True)
        a,_=sf.read(D+f'v{i:02d}.wav'); put(vo,ST[i],a)
    tm=lambda d: np.arange(int(d*SR))/SR
    noise=lambda d,k=8: np.convolve(rng.standard_normal(int(d*SR)),np.ones(k)/k,'same')
    T=np.arange(n)/SR
    build=.55+.45*T/TOTAL
    mus=(np.sin(2*np.pi*55*T)+.55*np.sin(2*np.pi*82.4*T+1)+.3*np.sin(2*np.pi*110.5*T)+.18*np.sin(2*np.pi*164.8*T)*(.5+.5*np.sin(T*.7)))*build*.5
    home=ST[14]
    mus*=1-.6*np.clip((T-home)/1.0,0,1)
    for fq in (220,277.2,329.6,440): mus+=.22*np.sin(2*np.pi*fq*T)*np.clip((T-home)/1.5,0,1)
    beat=.3
    while beat<home:
        u=tm(.22); th=np.sin(2*np.pi*(62*u-60*u*u))*np.exp(-u*16); put(mus,beat,th*.9); put(mus,beat+.19,th*.55)
        beat+=1.05-.45*(beat/TOTAL)
    # wind
    wn=noise(TOTAL,40)[:n]; wn=np.pad(wn,(0,n-len(wn)))
    gust=.55+.25*np.sin(T*.9)+.2*np.sin(T*2.3)
    for a,b,g in ((ST[3],ST[4],2.6),(ST[10],ST[11],1.6),(ST[13],ST[14],1.3)):
        gust*=1+(g-1)*np.clip((T-a)/.5,0,1)*np.clip((b-T)/.3,0,1)
    fx+=wn*gust*.55
    u=tm(.55); put(fx,0.0,noise(.55,3)*np.sin(np.pi*u/.55)*.7+np.sin(2*np.pi*np.cumsum(900-500*u)/SR)*np.sin(np.pi*u/.55)*.25)   # skid
    u=tm(.5); put(fx,.55,np.sin(2*np.pi*55*u)*np.exp(-u*9)*2.2+noise(.5,5)*np.exp(-u*14)*1.4)                          # thud
    x=ST[2]+.1
    while x<ST[3]: u=tm(.16); put(fx,x,noise(.16,4)*np.exp(-u*28)*1.6); x+=.6
    for k in range(3): u=tm(.09); put(fx,ST[4]+1.3+k*.13,np.sin(2*np.pi*(700+190*k)*u)*.35*np.sin(np.pi*u/.09))
    def engine(a,b,g=1.0):
        L=b-a; u=tm(L); e=(np.sin(2*np.pi*42*u)+.6*np.sin(2*np.pi*84*u)+.3*np.sign(np.sin(2*np.pi*21*u))+noise(L,60)*1.5)*(.85+.15*np.sin(2*np.pi*13*u))
        put(fx,a,e*np.minimum(1,u*4)*np.minimum(1,(L-u)*4)*.16*g)
    u=tm(.7); put(fx,ST[5]+.6,(np.sign(np.sin(2*np.pi*14*u))*.5+.5)*noise(.7,4)*.9)   # starter
    engine(ST[5]+1.2,ST[8]); engine(ST[9],ST[11]); engine(ST[12],ST[13])
    u=tm(.6); put(fx,ST[8]+1.1,noise(.6,6)*np.exp(-u*7)*1.8)
    L=ST[14]+1-ST[13]; u=tm(L); ramp=np.clip(u/(ST[14]-ST[13]),0,1)**2
    put(fx,ST[13],(np.sin(2*np.pi*36*u)+.7*np.sin(2*np.pi*72*u)+noise(L,25)*2)*(.1+ramp)*np.clip((L-u)*1.5,0,1)*.3)
    for k in range(5): u=tm(.18); put(fx,ST[13]+1.2+k*.5,np.sin(2*np.pi*1050*u)*.18*(.2+k*.2))
    u=tm(1.2); put(fx,ST[14]+1.1,(np.sin(2*np.pi*659*u)+np.sin(2*np.pi*988*u))*np.exp(-u*3)*.45)
    for a,_,_ in SC[1:]:
        d_=.35; put(fx,sstart(a)-.18,noise(d_,20)*np.sin(np.pi*tm(d_)/d_)**2*1.4)
    mix=vo*1.05+mus*.07+fx*.2; mix/=max(1,np.abs(mix).max()/.97); sf.write(D+'audio.wav',mix,SR)
arr=np.zeros((H,W,4),np.uint8); surf=skia.Surface(arr,colorType=skia.kRGBA_8888_ColorType)
def shoot(T):
    with surf as c: frame(c,T)
    surf.flushAndSubmit(); return arr
if __name__=='__main__':
    if PREVIEW:
        ts=[.9,sstart(1)+2.2]+[sstart(a)+(ST[b]-sstart(a))*.75 for a,b,_ in SC[1:]]+[TOTAL-.2]
        big=Image.new('RGB',(360*8,640*2))
        for j,T in enumerate(ts[:16]): big.paste(Image.fromarray(shoot(T)[:,:,:3].copy()).resize((360,640)),((j%8)*360,(j//8)*640))
        big.save(D+'preview.png'); sys.exit()
    audio()
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',D+'audio.wav',
     '-c:v','libx264','-preset','medium','-crf','20','-maxrate','12M','-bufsize','24M','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',D+'blizzard.mp4'],stdin=subprocess.PIPE)
    for i in range(int(TOTAL*FPS)):
        p.stdin.write(shoot(i/FPS).tobytes())
    p.stdin.close(); p.wait(); print('OK',TOTAL)
