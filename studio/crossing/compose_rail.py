import math, subprocess, sys, json, random, os, numpy as np, skia, soundfile as sf
from PIL import Image
from helpers import *
FPS,SR=30,24000; D='/home/claude/rail/'
T_=json.load(open(D+'timeline.json')); ST=T_['start']; DUR=T_['dur']; TOTAL=ST[15]
NF={l['name']:l['n'] for l in T_['layers']}
CAP=["Your car just died. Right on the railroad tracks.","Then the bells start. A train is coming.","You turn the key. Nothing.","Stop. Forget the car. Get everyone out, now.","Your instinct says, run away from the train.","But when it hits your car, the wreck flies that way, right at you.","So run toward the train, at an angle, away from the tracks.","A freight train can need a mile or more to stop.","It slams into your car, and it keeps going.","But you're safe, because you ran the right way.","Now find the blue and white sign at the crossing.","Call that number, and give the crossing ID. No sign? Call 911.","That call can stop the next train.","And if the gates trap you while your car still runs, drive through. They're made to break.","Save this. Your next crossing could need it."]
PREVIEW='preview' in sys.argv
CALL_N=91
def lut(g): return np.array([min(255,int(255*(i/255)**g)) for i in range(256)],np.uint8)
GB=lut(.88); GM=lut(.82)
_c={}
def arr_(p): return np.array(Image.open(p).convert('RGBA').resize((W,H),Image.LANCZOS))
def bg(n):
    if n not in _c:
        a=arr_(D+f'bg_{n}.png'); a[...,:3]=GB[a[...,:3]]; _c[n]=skia.Image.fromarray(a)
    return _c[n]
def obj(n):
    if n not in _c:
        a=arr_(D+f'O_{n}.png'); a[...,:3]=GB[a[...,:3]]; a[...,3][a[...,3]<14]=0; _c[n]=skia.Image.fromarray(a)
    return _c[n]
def raw(name,i):
    def rd(k):
        f=D+f'L_{name}_{k:03d}.png'
        return np.array(Image.open(f).convert('RGBA').resize((W,H),Image.BILINEAR)) if os.path.exists(f) else None
    a=rd(i)
    if a is not None: return a
    p,q=rd(i-1),rd(i+1)
    if p is None or q is None: return p if p is not None else q
    p=p.astype(np.float32); q=q.astype(np.float32); pa=p[...,3:]/255; qa=q[...,3:]/255; al=(pa+qa)/2
    return np.dstack([(p[...,:3]*pa+q[...,:3]*qa)/2/np.maximum(al,1e-4),al*255]).clip(0,255).astype(np.uint8)
S=skia.SamplingOptions(skia.CubicResampler.Mitchell())
def put(c,img,a=1.0):
    p=skia.Paint(AntiAlias=True); p.setAlphaf(cl(a)); c.drawImageRect(img,R(0,0,W,H),R(0,0,W,H),S,p,skia.Canvas.kFast_SrcRectConstraint)
def man(c,name,t,loop=0):
    i=max(0,int(t*15))
    if loop: i=i%(2*loop-2); i=i if i<loop else 2*loop-2-i   # ping-pong over the first `loop` frames
    else: i=min(NF[name]-1,i)
    a=raw(name,i)
    if a is None: return
    a=a.copy(); al=a[...,3].astype(np.float32)/255; al=np.clip((al-.04)/.96,0,1)
    ys,xs=np.nonzero(al>.01)
    if len(ys)==0: return
    y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1; sub=al[y0:y1,x0:x1]; h,w=sub.shape
    rx=np.minimum(1,np.minimum(np.arange(w),np.arange(w)[::-1])/45); ry=np.minimum(1,np.minimum(np.arange(h),np.arange(h)[::-1])/45)
    e=np.minimum.outer(ry,rx); al[y0:y1,x0:x1]=np.where(sub<.93,sub*e*e,sub)
    a[...,3]=(al*255).astype(np.uint8); a[...,:3]=GM[a[...,:3]]
    put(c,skia.Image.fromarray(a))
def cam(c,z,fx,fy,sh=(0,0)):
    cw,ch=W/z,H/z; x=max(0,min(W-cw,fx*W-cw/2+sh[0])); y=max(0,min(H-ch,fy*H-ch/2+sh[1]))
    c.scale(z,z); c.translate(-x,-y)
def hand(T,a=3): return (a*math.sin(T*2.1)+a*.5*math.sin(T*5.3),a*math.cos(T*1.7)+a*.4*math.sin(T*4.1))
CAMS={'A':((-4.6,-2.6,1.75),(.1,12,1.25),34),'B':((-3.9,3.6,1.45),(-.4,9.3,.85),40),'C':((-10.2,22.5,1.75),(-2.6,11.2,1.05),40),'S':((-7.0,9.6,1.6),(-5.6,13.8,1.35),48),'G':((-10.5,3.6,2.2),(-.8,9.6,.9),36)}
def proj(cn,p):
    e,t,lens=CAMS[cn]; e=np.array(e,float); f=np.array(t,float)-e; f/=np.linalg.norm(f); r=np.cross(f,(0,0,1)); r/=np.linalg.norm(r); u=np.cross(r,f)
    d=np.array(p,float)-e; z=d@f; F=H*lens/36
    return (W/2+F*(d@r)/z, H/2-F*(d@u)/z, F/z)
def glow(c,x,y,r,col,a): c.drawCircle(x,y,r,P(col,a,blur=max(1,r*.6),mode=skia.BlendMode.kScreen))
LAMPS=[(x+dx,y-.15,2.55) for x,y in ((-5.4,6.0),(5.4,14.0)) for dx in (-.36,.36)]
def lamps(c,cn,T):
    ph=int(T*2.2)%2
    for i,p in enumerate(LAMPS):
        x,y,k=proj(cn,p)
        if k<=0 or not(-50<x<W+50 and -50<y<H+50) or i%2!=ph: continue
        r=.13*k; c.drawCircle(x,y,r,P(0xFF2A1A,235)); glow(c,x,y,r*3.2,0xFF2010,170)
def yofs(): e,t,_=CAMS['A']; f=np.array(t,float)-e; return f/np.linalg.norm(f)
FA=yofs(); EA=np.array(CAMS['A'][0])
def dep(y): return (np.array((0,y,1.75))-EA)@FA
VP=proj('A',(0,6000,1.75))[:2]
def train(c,Y,T):
    s=dep(15.0)/max(2.6,dep(Y)); c.save(); c.translate(*VP); c.scale(s,s); c.translate(-VP[0],-VP[1]); put(c,obj('trainA'))
    for dx in (-.34,.34):
        x,y,k=proj('A',(dx,15.35,2.55)); glow(c,x,y,.32*k,0xFFF2C8,200); glow(c,x,y,1.0*k,0xFFE7A0,60+30*math.sin(T*20))
    c.restore()
def chip2(c,label,y,t,col,fg=0xFFFFFF,size=54): chip(c,label,540,y,t,col,fg,size)
def arrowline(c,pts,col,w,u,dash=False):
    u=cl(u)
    if u<=0: return
    (x0,y0),(x1,y1)=pts; x=x0+(x1-x0)*u; y=y0+(y1-y0)*u; p=P(col,255,stroke=w)
    if dash: p.setPathEffect(skia.DashPathEffect.Make([26,20],0))
    c.drawLine(x0,y0,x,y,p); a=math.atan2(y1-y0,x1-x0)
    for s in (-1,1): c.drawLine(x,y,x-w*2.4*math.cos(a+s*.55),y-w*2.4*math.sin(a+s*.55),P(col,255,stroke=w))
def minimap(c,t,mode,T):
    o=back(t/.3); c.save(); c.translate(540,560); c.scale(o,o); c.translate(-540,-560)
    rr(c,190,285,700,560,36,P(0x0A1222,232)); c.save(); c.clipRRect(skia.RRect.MakeRectXY(R(190,285,700,560),36,36),True)
    c.drawRect(R(190,540,700,90),P(0x3A3F4A))
    for x in (566,626): c.drawLine(x,285,x,845,P(0xB9BEC8,255,stroke=8))
    for y in range(295,845,28): c.drawLine(552,y,640,y,P(0x7A5A40,255,stroke=7))
    rr(c,545,563,102,46,14,P(0xE0352B))
    ty=300+((T*70)%60); rr(c,566,ty-30,60,110,12,P(0x2456C8)); arrowline(c,((596,ty+90),(596,ty+150)),0x59C2FF,11,1)
    text(c,'TRAIN',730,345,34,0x59C2FF,shadow=False)
    if mode in ('away','wreck'):
        arrowline(c,((510,590),(505,800)),RED,15,t/1.2,True); c.drawCircle(510,590,17,P(0xFFFFFF))
        text(c,'AWAY?',370,730,40,RED,shadow=False)
    if mode=='wreck':
        u=cl((t-.6)/1.2); path=skia.Path(); path.moveTo(560,610); path.lineTo(560-170*u,610+230*u); path.lineTo(636+170*u,610+230*u); path.lineTo(636,610); path.close()
        c.drawPath(path,P(0xFF6A00,115+40*math.sin(t*8)))
        r=random.Random(4)
        for i in range(40):
            q=(r.random()+t*.7)%1
            if t>.6: c.drawRect(R(596+r.uniform(-1,1)*(30+190*q),610+q*230,9,9),P(0xFFD23F,230))
        text(c,'DEBRIS ZONE',745,760,36,ORANGE,shadow=False)
    if mode=='toward':
        arrowline(c,((510,590),(295,375)),GREEN,16,t/1.0); c.drawCircle(510,590,17,P(0xFFFFFF))
        c.drawArc(R(430,510,160,160),-135,45,False,P(0xFFFFFF,200,stroke=6)); text(c,'45°',470,500,36,shadow=False)
        text(c,'RUN THIS WAY',330,700,40,GREEN,shadow=False)
    c.restore(); c.restore()
def flash(c,a,col=0xFFFFFF):
    if a>0: c.drawRect(R(0,0,W,H),P(col,255*cl(a)))
# ---- scenes
def s_dead(c,t,d,T):
    u=inout(t/d); cam(c,1.04+.4*u,.5+.05*u,.53,hand(T)); put(c,bg('Au')); man(c,'wait',t); c.restore(); c.save()
    chip2(c,'ENGINE DIED',450,t-.4,RED); chip2(c,'ON THE TRACKS',590,t-1.9,0x12151D)
def s_bells(c,t,d,T):
    cam(c,1.25-.12*inout(t/d),.52,.5,hand(T,4)); put(c,bg('Au')); put(c,bg('Ad'),inout(t/.9))
    if t>.9: train(c,160,T); put(c,obj('carA'))
    man(c,'wait',t+ST[1]-ST[0]); lamps(c,'A',T); c.restore(); c.save()
    chip2(c,'A TRAIN IS COMING',450,t-.9,RED,size=62)
def s_key(c,t,d,T):
    k=max(0,1-abs(t-.55)*5)*9; cam(c,1.25+.15*inout(t/d),.55,.52,(hand(T)[0]+k*math.sin(t*80),hand(T)[1]+k*math.cos(t*90))); put(c,bg('Bd')); lamps(c,'B',T); c.restore(); c.save()
    chip2(c,'click... click...',450,t-.35,0x12151D); chip2(c,'NOTHING',590,t-1.0,RED,size=70)
def s_out(c,t,d,T):
    cam(c,1.02+.1*inout(t/d),.45,.52,hand(T)); put(c,bg('Bd')); man(c,'out',t); lamps(c,'B',T); c.restore(); c.save()
    chip2(c,'FORGET THE CAR',430,t-.4,0x12151D); chip2(c,'EVERYONE OUT. NOW.',570,t-1.5,RED,size=62)
def s_away(c,t,d,T):
    cam(c,1.05,.47,.54,hand(T,5)); put(c,bg('Ad')); train(c,150-70*t/d,T); put(c,obj('carA')); man(c,'away',t); lamps(c,'A',T); c.restore(); c.save()
    minimap(c,t-.2,'away',T)
def s_wreck(c,t,d,T):
    cam(c,1.1+.08*inout(t/d),.5,.52,hand(T,5)); put(c,bg('Ad')); train(c,80-42*t/d,T); put(c,obj('carA')); lamps(c,'A',T); c.restore(); c.save()
    minimap(c,t+.3,'wreck',T)
    if t>1.5: c.drawRect(R(14,14,W-28,H-28),P(RED,90+80*math.sin(t*7),stroke=20,blur=16))
def s_toward(c,t,d,T):
    cam(c,1.04+.05*inout(t/d),.5,.54,hand(T,6)); put(c,bg('C')); man(c,'toward',t); lamps(c,'C',T); c.restore(); c.save()
    minimap(c,t,'toward',T)
def s_mile(c,t,d,T):
    u=t/d; cam(c,1.0+.22*u,.52,.5,(hand(T,4)[0]+6*u*math.sin(T*47),hand(T,4)[1]+6*u*math.cos(T*53))); put(c,bg('Ad')); train(c,45-24*u,T); put(c,obj('carA')); lamps(c,'A',T); c.restore(); c.save()
    chip2(c,'IT CAN NEED 1 MILE+',430,t-.2,0x12151D); chip2(c,'TO STOP',570,t-.9,RED,size=70)
HIT=.85
def s_hit(c,t,d,T):
    a=t-HIT; sh=55*max(0,1-a*1.4) if a>0 else 4
    cam(c,1.12,.52,.52,(sh*math.sin(t*90),sh*math.cos(t*117)))
    if a<0:
        put(c,bg('Ad')); train(c,21-10.6*(t/HIT),T); put(c,obj('carA'))
    else:
        u=cl(a/1.3); put(c,bg('An')); train(c,10.4-9*u,T)
        cx,cy,_=proj('A',(0,9,.9)); c.save(); c.translate(cx+430*u,cy+520*u*u-200*u); c.rotate(140*u); c.scale(1+.9*u,1+.9*u); c.translate(-cx,-cy); put(c,obj('carA')); c.restore()
        r=random.Random(8)
        for i in range(170):
            ang=r.uniform(.15,2.2); v=r.uniform(180,1300); x=cx+math.cos(ang)*v*a; y=cy+math.sin(ang)*v*a*.7-r.uniform(100,600)*a+700*a*a
            col=r.choice([0x8A0F0C,0x1A1A1C,0x9AA0A8,0xC9D4DE,0xFFB347]); s=r.uniform(4,22)
            c.save(); c.translate(x,y); c.rotate(r.uniform(0,360)+a*500); c.drawRect(R(-s/2,-s/4,s,s/2),P(col,255*cl(2-a*1.2))); c.restore()
        for i in range(26):
            q=r.random(); c.drawCircle(cx+r.uniform(-220,260)*(.4+a),cy+r.uniform(-60,200)-a*120*q,40+170*a*q,P(0xB7A58C,62*cl(1.4-a),blur=55))
    lamps(c,'A',T); c.restore(); c.save()
    if a>0: flash(c,1-a*3.5)
def s_safe(c,t,d,T):
    cam(c,1.05+.12*inout(t/d),.52,.55,hand(T)); put(c,bg('Cn')); man(c,'safe',t); lamps(c,'C',T); c.restore(); c.save()
    flash(c,.9-t*4); chip2(c,"YOU'RE SAFE",450,t-.2,GREEN,0x042515,size=78); chip2(c,'THE CAR CAN BE REPLACED',610,t-1.2,0x12151D,size=44)
def s_sign(c,t,d,T):
    u=inout(t/(DUR[10]+.3)); sx,sy,k=proj('S',(-5.4,13.7,1.62)); cam(c,1.0+.1*u,.46,.5,hand(T)); put(c,bg('S')); man(c,'call',t,CALL_N); lamps(c,'S',T)
    if .5<t<ST[11]-ST[10]+1.2: rr(c,sx-.72*k,sy-.46*k,1.44*k,.92*k,26,P(YEL,255*cl((t-.5)/.3),stroke=10+3*math.sin(t*7)))
    c.restore(); c.save()
    b=t-(ST[11]-ST[10]); e=t-(ST[12]-ST[10])
    if b<0: chip2(c,'FIND THE BLUE SIGN',1180,t-.2,0x0B57D0)
    elif e<0:
        chip2(c,'CALL THAT NUMBER',1070,b,GREEN,0x042515); chip2(c,'GIVE THE CROSSING ID',1180,b-1.3,0x12151D,size=46); chip2(c,'NO SIGN? CALL 911',1290,b-2.9,RED)
    else: chip2(c,'IT CAN STOP',1090,e,ORANGE); chip2(c,'THE NEXT TRAIN',1220,e-.5,ORANGE)
def s_gate(c,t,d,T):
    u=inout(t/d); cam(c,1.05+.15*u,.5,.54,hand(T)); put(c,bg('G')); lamps(c,'G',T)
    arrowline(c,((520,995),(1010,965)),GREEN,30,(t-1.9)/.8); c.restore(); c.save()
    chip2(c,'TRAPPED BY THE GATES?',430,t-.1,ORANGE,size=50); chip2(c,'DRIVE THROUGH',570,t-2.3,GREEN,0x042515,size=68); chip2(c,"GATES ARE MADE TO BREAK",700,t-3.5,0x12151D,size=42)
def s_save(c,t,d,T):
    cam(c,1.2-.14*inout(t/d),.5,.52,hand(T)); put(c,bg('Au')); c.restore(); c.save()
    for i,lab in enumerate(('Get everyone out','Run toward the train, angled away','Call the blue-sign number or 911','Trapped by gates? Drive through')):
        o=inout((t-.1-i*.22)/.3)
        if o<=0: continue
        y=330+i*128; x=70+(1-o)*1050; rr(c,x,y,940,106,30,P(0x0A1222,230)); c.drawCircle(x+60,y+53,32,P(GREEN))
        c.drawLine(x+45,y+54,x+55,y+65,P(0x042515,stroke=10)); c.drawLine(x+55,y+65,x+77,y+41,P(0x042515,stroke=10))
        f=skia.Font(BOLD,42); 
        while f.measureText(lab)>800: f.setSize(f.getSize()-1)
        c.drawString(lab,x+112,y+68,f,P())
    chip2(c,'SAVE THIS',930,t-1.1,ORANGE,size=66)
SC=[(0,1,s_dead),(1,2,s_bells),(2,3,s_key),(3,4,s_out),(4,5,s_away),(5,6,s_wreck),(6,7,s_toward),(7,8,s_mile),(8,9,s_hit),(9,10,s_safe),(10,13,s_sign),(13,14,s_gate),(14,15,s_save)]
sstart=lambda i: 0 if i==0 else ST[i]
STAGE=[(0,'PROBLEM 1','STUCK',RED),(1,'PROBLEM 2','TRAIN',RED),(3,'FIX','GET OUT',GREEN),(4,'PROBLEM 3','WHICH WAY?',RED),(6,'FIX','RUN TOWARD IT',GREEN),(7,'DANGER','CANNOT STOP',RED),(9,'RESULT','YOU ARE SAFE',GREEN),(10,'NEXT','WARN THEM',GREEN),(13,'BONUS','GATES',ORANGE),(14,'RECAP','4 STEPS',GREEN)]
vig=skia.Paint(); vig.setShader(skia.GradientShader.MakeRadial((540,900),1300,[C(0,0),C(0,0),C(0,140)],[0,.55,1]))
def scene(c,k,T):
    a,b,fn=SC[k]; s=sstart(a); c.save(); c.save(); fn(c,T-s,ST[b]-s,T); c.restore(); c.restore()
def frame(c,T):
    k=[i for i,(a,b,f) in enumerate(SC) if sstart(a)<=T+1e-6][-1]
    c.clear(C(0)); scene(c,k,T); t=T-sstart(SC[k][0])
    if k>0 and t<.18 and SC[k][2] not in (s_safe,s_bells):
        u=t/.18; c.saveLayerAlpha(None,int(255*(1-u))); c.translate(540,960); c.scale(1+.18*u,1+.18*u); c.translate(-540,-960); scene(c,k-1,sstart(SC[k][0])-1/FPS); c.restore()
    c.drawRect(R(0,0,W,H),vig); text(c,'FIRST MINUTE STORY',540,150,30,0xF2F6FF,240)
    cur=[s for s in STAGE if sstart(s[0])<=T+1e-6][-1]; o=back((T-sstart(cur[0]))/.3)
    c.save(); c.translate(540,222); c.scale(o,o); rr(c,-270,-40,540,80,40,P(0x070B14,215)); c.drawCircle(-228,0,16,P(cur[3])); text(c,f'{cur[1]}: {cur[2]}',18,13,36,shadow=False,maxw=440); c.restore()
    c.drawRect(R(0,0,W,10),P(0xFFFFFF,70)); c.drawRect(R(0,0,W*T/TOTAL,10),P(ORANGE))
    for i in range(15):
        a,b=ST[i],ST[i]+DUR[i]
        if a-.04<=T<b+.06:
            f=skia.Font(BOLD,56); lines=[]; cur_=''
            for wd in CAP[i].split():
                if f.measureText((cur_+' '+wd).strip())>830 and cur_: lines.append(cur_); cur_=wd
                else: cur_=(cur_+' '+wd).strip()
            lines.append(cur_); n=len(lines); o=back((T-a+.04)/.18)
            c.save(); c.translate(540,1420); c.scale(.92+.08*o,.92+.08*o); rr(c,-460,-68,920,n*78+46,34,P(0x000000,160))
            total=sum(len(x) for x in CAP[i].split()); said=cl((T-a)/max(.1,b-a-.15))*total; acc=0
            for li,ln in enumerate(lines):
                x=-f.measureText(ln)/2
                for wd in ln.split():
                    c.drawString(wd,x,14+li*78,f,P(YEL if acc<=said<acc+len(wd) else 0xFFFFFF)); x+=f.measureText(wd+' '); acc+=len(wd)
            c.restore()
# ---- audio
def audio():
    n=int(TOTAL*SR)+1; vo=np.zeros(n); mus=np.zeros(n); fx=np.zeros(n); rng=np.random.default_rng(5)
    def add(buf,at,a):
        i=max(0,int(at*SR)); m=min(len(a),n-i)
        if m>0: buf[i:i+m]+=a[:m]
    for i in range(15):
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',D+f'vo/l{i:02d}.wav','-af','atempo=1.04,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.2:g=3,treble=g=2:f=8000,acompressor=threshold=-18dB:ratio=3:attack=8:release=120:makeup=2,loudnorm=I=-17:TP=-2','-ar','24000',D+f'v{i:02d}.wav'],check=True)
        a,_=sf.read(D+f'v{i:02d}.wav'); add(vo,ST[i],a)
    tm=lambda d: np.arange(int(d*SR))/SR
    def noise(d,k): return np.convolve(rng.standard_normal(int(d*SR)),np.ones(k)/k,'same')
    T=np.arange(n)/SR; hit=ST[8]+HIT; safe=ST[9]
    mus=(np.sin(2*np.pi*55*T)+.55*np.sin(2*np.pi*82.4*T+1)+.3*np.sin(2*np.pi*116.5*T))*(.4+.6*np.clip(T/hit,0,1))*.5*(T<hit+.2)
    for fq in (220,277.2,329.6,440): mus+=.2*np.sin(2*np.pi*fq*T)*np.clip((T-safe)/1.5,0,1)
    b=.3
    while b<hit:
        u=tm(.22); th=np.sin(2*np.pi*(62*u-60*u*u))*np.exp(-u*16); add(mus,b,th*.9); add(mus,b+.19,th*.55); b+=1.0-.6*(b/hit)
    wn=noise(TOTAL,60)[:n]; fx+=np.pad(wn,(0,n-len(wn)))*.25   # outdoor air
    b=ST[1]+.1
    while b<safe+3:
        u=tm(.5); g=1.0 if b<hit else .35
        add(fx,b,(np.sin(2*np.pi*720*u)+.6*np.sin(2*np.pi*1483*u)+.3*np.sin(2*np.pi*2210*u))*np.exp(-u*9)*.16*g); b+=.42
    def horn(at,d,g):
        u=tm(d); w=sum(np.sin(2*np.pi*f*u)+.4*np.sin(4*np.pi*f*u)+.2*np.sin(6*np.pi*f*u) for f in (311,370,415,494))
        add(fx,at,np.tanh(w*.6)*np.minimum(1,u*12)*np.minimum(1,(d-u)*6)*g)
    horn(ST[1]+1.2,.9,.10); horn(ST[4]+.4,.8,.12); horn(ST[5]+1.6,1.0,.18); horn(ST[7]+.3,1.1,.34); horn(ST[7]+1.7,.5,.38); horn(ST[8],HIT+.1,.55)
    L=ST[10]+2-ST[4]; u=tm(L); ramp=np.clip(u/(hit-ST[4]),0,1)**2.5; tail=np.where(u>hit-ST[4],np.clip(1-(u-(hit-ST[4]))/4,0,1),1)
    rum=noise(L,50)*3+np.sin(2*np.pi*38*u)*.8
    add(fx,ST[4],rum*(.05+ramp*.9)*tail*(.8+.2*np.sin(2*np.pi*5.5*u))*.5)
    for k in (.35,.55,.75): u=tm(.04); add(fx,ST[2]+k,noise(.04,2)*np.exp(-u*90)*1.6)
    u=tm(1.6); add(fx,hit,noise(1.6,3)*np.exp(-u*3)*3.2+np.sin(2*np.pi*46*u)*np.exp(-u*4)*2.5)
    for k in range(40):
        f=rng.uniform(900,4200); u=tm(.18); add(fx,hit+rng.uniform(0,.8),np.sin(2*np.pi*f*u)*np.exp(-u*28)*.22)
    for k in range(3): u=tm(.35); add(fx,ST[11]+.2+k*.55,(np.sin(2*np.pi*440*u)+np.sin(2*np.pi*480*u))*.12*np.minimum(1,(0.35-u)*30))
    u=tm(1.2); add(fx,ST[9]+.1,(np.sin(2*np.pi*659*u)+np.sin(2*np.pi*988*u))*np.exp(-u*3)*.4)
    for a,_,_ in SC[1:]:
        add(fx,sstart(a)-.17,noise(.34,20)*np.sin(np.pi*tm(.34)/.34)**2*1.2)
    duck=1-.35*np.clip(np.convolve(np.abs(vo),np.ones(2400)/2400,'same')*14,0,1)
    mix=vo*1.08+(mus*.07+fx*.3)*duck; mix=np.tanh(mix*.9)/.9; mix/=max(1,np.abs(mix).max()/.97); sf.write(D+'audio.wav',mix,SR)
arr=np.zeros((H,W,4),np.uint8); surf=skia.Surface(arr,colorType=skia.kRGBA_8888_ColorType)
def shoot(T):
    with surf as c: frame(c,T)
    surf.flushAndSubmit(); return arr
if __name__=='__main__':
    if PREVIEW:
        ts=[float(x) for x in sys.argv[2:]]
        big=Image.new('RGB',(360*8,640*((len(ts)+7)//8)))
        for j,T in enumerate(ts): big.paste(Image.fromarray(shoot(T)[:,:,:3].copy()).resize((360,640)),((j%8)*360,(j//8)*640))
        big.save(D+'preview.png'); sys.exit()
    audio()
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',D+'audio.wav','-c:v','libx264','-preset','medium','-crf','20','-maxrate','12M','-bufsize','24M','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',D+'crossing.mp4'],stdin=subprocess.PIPE)
    for i in range(int(TOTAL*FPS)): p.stdin.write(shoot(i/FPS).tobytes())
    p.stdin.close(); p.wait(); print('OK',TOTAL)
