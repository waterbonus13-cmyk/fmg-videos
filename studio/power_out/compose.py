import math, subprocess, sys, numpy as np, skia, soundfile as sf, random
W,H,FPS,SR=1080,1920,30,24000
import json, soxr
meta=json.load(open('/home/claude/cb/lines.json'))
voice=[]; scenes={}; order=[]; t=0.0
for kind,step in (('hook',None),('dolly',None),('light',1),('fridge',2),('plug',3),('gen',4),('recap',None)):
    start=t; cl_=[]; t+=0.65 if kind=='hook' else 0.12
    for i,(sc,cap) in enumerate(meta):
        if sc!=kind: continue
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'/home/claude/cb/l{i:02d}.wav','-af',
          'atempo=1.08,highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.2:g=3,treble=g=2:f=8000,acompressor=threshold=-18dB:ratio=3:attack=8:release=120:makeup=2,loudnorm=I=-17:TP=-2',
          '-ar','24000',f'v{i:02d}.wav'],check=True)
        a,sr=sf.read(f'v{i:02d}.wav'); d=len(a)/SR
        voice.append((t,a)); cl_.append((t-start,t-start+d,cap)); t+=d+0.04
    t+={'dolly':0.45,'recap':0.1}.get(kind,0.22)
    t=math.ceil(t*FPS)/FPS
    scenes[kind]=dict(kind=kind,step=step,caps=cl_,start=start,dur=t-start); order.append(kind)
TOTAL=t; print('seconds',round(TOTAL,2))
def C(h,a=255): return skia.ColorSetARGB(int(max(0,min(255,a))),(h>>16)&255,(h>>8)&255,h&255)
def P(col=0xFFFFFF,a=255,stroke=0,blur=0):
    p=skia.Paint(AntiAlias=True,Color=C(col,a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    return p
def R(x,y,w,h): return skia.Rect.MakeXYWH(x,y,w,h)
def rr(c,x,y,w,h,r,p): c.drawRoundRect(R(x,y,w,h),r,r,p)
tf=lambda f: skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/google-fonts/'+f)
BOLD=tf('Poppins-Bold.ttf'); MED=tf('Poppins-Medium.ttf')
def text(c,s,x,y,size,col=0xFFFFFF,a=255,maxw=980,face=BOLD,shadow=True):
    f=skia.Font(face,size); f.setSubpixel(True)
    while f.measureText(s)>maxw: size-=2; f.setSize(size)
    x-=f.measureText(s)/2
    if shadow: c.drawString(s,x,y+4,f,P(0x000000,a*.75,blur=10))
    c.drawString(s,x,y,f,P(col,a))
cl=lambda x:max(0.0,min(1.0,x))
def inout(x): x=cl(x); return x*x*(3-2*x)
def back(x): x=cl(x)-1; return 1+2.7*x**3+1.7*x**2
ORANGE,RED,GREEN,YEL=0xFF7A1A,0xFF3B3F,0x35D07F,0xFFD23F
def load(n): return skia.Image.open(f'g_{n}.png')
IM={n:load('final_'+n) for n in 'ext_on ext_off tab_off tab_on fridge plug_in plug_out gen'.split()}
DOLLY=[load(f'dolly_{i:03d}') for i in range(36)]
S=skia.SamplingOptions(skia.CubicResampler.Mitchell())
lift=skia.ColorFilters.Matrix([1.12,0,0,0,.012, 0,1.12,0,0,.012, 0,0,1.14,0,.016, 0,0,0,1,0])
def shot(c,img,z=1.0,fx=.5,fy=.5,a=1.0,sh=(0,0)):
    iw,ih=img.width(),img.height(); cw,ch=iw/z,ih/z
    x=max(0,min(iw-cw,fx*iw-cw/2+sh[0])); y=max(0,min(ih-ch,fy*ih-ch/2+sh[1]))
    p=skia.Paint(AntiAlias=True); p.setAlphaf(cl(a)); p.setColorFilter(lift)
    c.drawImageRect(img,skia.Rect.MakeXYWH(x,y,cw,ch),R(0,0,W,H),S,p,skia.Canvas.kFast_SrcRectConstraint)
def hand(T,amp=5): return (amp*math.sin(T*2.1)+amp*.5*math.sin(T*5.3),amp*math.cos(T*1.7)+amp*.4*math.sin(T*4.1))
def cap_t(s,i): return s['caps'][i][0]
def dust(c,T,x0,y0,x1,y1,n=60):
    r=random.Random(4)
    for i in range(n):
        x=r.uniform(x0,x1)+18*math.sin(T*.6+i); y=y0+(r.uniform(0,y1-y0)-T*r.uniform(6,18))%(y1-y0)
        c.drawCircle(x,y,r.uniform(1,2.6),P(0xFFE2B0,40+50*abs(math.sin(T+i))))
def chip(c,label,x,y,o,col,fg=0xFFFFFF,size=52):
    if o<=0: return
    o=back(o); f=skia.Font(BOLD,size); w=f.measureText(label)+70
    c.save(); c.translate(x,y); c.scale(o,o); rr(c,-w/2,-50,w,100,50,P(0x000000,120,blur=20)); rr(c,-w/2,-50,w,100,50,P(col,238)); text(c,label,0,size*.35,size,fg,shadow=False); c.restore()
def v_hook(c,t,d,s):
    off=.62
    on=t<off or (off+.08<t<off+.14) or (off+.22<t<off+.25)
    z=1.0+.09*inout(t/d)
    shot(c,IM['ext_on' if on else 'ext_off'],z,.55,.52,sh=hand(t,4+22*max(0,1-abs(t-off)*4)))
    o=cl((t-off-.15)/.3)
    if o>0:
        o2=back(o); c.save(); c.translate(540,560); c.scale(o2,o2); text(c,"POWER'S OUT.",0,0,128); c.restore()
    if t>cap_t(s,1): text(c,"1 MISTAKE CAN KILL",540,680,70,RED,255*cl((t-cap_t(s,1))/.2))
    if t>cap_t(s,2): chip(c,"IT'S #4",540,790,(t-cap_t(s,2))/.35,RED)
def v_dolly(c,t,d,s):
    u=cl(t/(d-.1))*35; i=int(u); f=u-i
    shot(c,DOLLY[i])
    if i<35 and f>0: shot(c,DOLLY[i+1],a=f)
    chip(c,'YOUR FIRST MINUTE',540,520,(t-.2)/.35,ORANGE)
def v_light(c,t,d,s):
    on=cap_t(s,0)+.75
    z=1.02+.12*inout(t/d); sh=hand(t)
    shot(c,IM['tab_off'],z,.47,.58,sh=sh)
    if t>on:
        shot(c,IM['tab_on'],z,.47,.58,a=cl((t-on)/.06),sh=sh); dust(c,t,380,700,950,1250)
    chip(c,'FLASHLIGHT',540,520,(t-on)/.35,GREEN,0x042515)
    o=(t-cap_t(s,1))/.35
    if o>0:   # candle, crossed out
        o=back(o); c.save(); c.translate(840,760); c.scale(o,o)
        c.drawCircle(0,0,128,P(0x10151F,225)); rr(c,-26,-10,52,82,8,P(0xF2E6CC))
        fl=skia.Path(); j=6*math.sin(t*14); fl.moveTo(j,-88); fl.cubicTo(34,-46,24,-18,0,-18); fl.cubicTo(-24,-18,-34,-46,j,-88); c.drawPath(fl,P(0xFF9D2E))
        c.drawCircle(0,0,128,P(RED,255,stroke=18)); c.drawLine(-90,-90,90,90,P(RED,255,stroke=22)); c.restore()
def ring(c,x,y,r,frac,big,small,col):
    c.drawCircle(x,y,r+26,P(0x070B14,215)); c.drawCircle(x,y,r,P(0xFFFFFF,45,stroke=22))
    c.drawArc(R(x-r,y-r,2*r,2*r),-90,360*frac,False,P(col,255,stroke=22))
    text(c,big,x,y+22,86); text(c,small,x,y+72,34,col)
def v_fridge(c,t,d,s):
    z=1.0+.13*inout(t/d); shot(c,IM['fridge'],z,.6,.5,sh=hand(t))
    chip(c,'KEEP IT CLOSED',540,480,(t-.6)/.35,ORANGE)
    a,b=cap_t(s,1),cap_t(s,2)
    if a<t<b: ring(c,330,760,150,inout((t-a)/1.6),f'{int(round(4*inout((t-a)/1.6)))} HRS','FRIDGE',GREEN)
    if t>=b: ring(c,330,760,150,inout((t-b)/1.2),f'{int(round(48*inout((t-b)/1.2)))} HRS','FULL FREEZER',0x59C2FF)
def bolt(c,x,y,sc,seed,a=255):
    r=random.Random(seed); p=skia.Path(); p.moveTo(x,y); px,py=x,y
    ang=r.uniform(0,6.28)
    for i in range(5):
        px+=math.cos(ang)*sc+r.uniform(-.7,.7)*sc; py+=math.sin(ang)*sc+r.uniform(-.7,.7)*sc; p.lineTo(px,py)
    c.drawPath(p,P(0x6FB6FF,a*.8,stroke=18,blur=14)); c.drawPath(p,P(0xFFFFFF,a,stroke=5))
def v_plug(c,t,d,s):
    pull=cap_t(s,0)+.85; sg=cap_t(s,2)+.25
    z=1.04+.16*inout(t/d); sh=hand(t,5+(16*max(0,1-abs(t-sg-.2)*3)))
    shot(c,IM['plug_in'],z,.45,.56,sh=sh)
    if t>pull: shot(c,IM['plug_out'],z,.45,.56,a=cl((t-pull)/.12),sh=sh)
    chip(c,'UNPLUG',540,500,(t-pull)/.35,GREEN,0x042515)
    if sg<t<sg+.75:
        u=(t-sg)/.75
        c.drawCircle(W*.39,H*.53,210,P(0x66AAFF,150*(1-u),blur=90))
        for i in range(6): bolt(c,W*.39,H*.53,38,int(t*24)*7+i,255*(1-u*.6))
    chip(c,'SURGE DANGER',540,640,(t-sg)/.3,RED)
def v_gen(c,t,d,s):
    z=1.14-.13*inout(t/d); shot(c,IM['gen'],z,.5,.54,sh=hand(t))
    pulse=.5+.5*math.sin(t*6)
    rr(c,14,14,W-28,H-28,50,P(RED,70+110*pulse,stroke=20,blur=16))
    a,b=cap_t(s,1),cap_t(s,4)
    g=cap_t(s,2)
    if t>g:
        r=random.Random(8); life=cl((t-g)/1.5)*(1-cl((t-b)/1.0))
        for i in range(46):
            u=(t*.22+r.random())%1
            x=430-u*r.uniform(150,480)+40*math.sin(t+i); y=1290-u*r.uniform(250,700)
            c.drawCircle(x,y,30+110*u,P(0xB9C77A,52*(1-u)*life,blur=28))
    if t<a: chip(c,'DEADLY MISTAKE',540,500,(t-.2)/.3,RED)
    elif t<g: chip(c,'NEVER INDOORS',540,500,(t-a)/.3,RED); chip(c,'NOT EVEN IN A GARAGE',540,620,(t-a-1.1)/.3,0x12151D,size=44)
    elif t<b: chip(c,'CARBON MONOXIDE',540,500,(t-g)/.3,RED); chip(c,'NO SMELL. NO COLOR.',540,620,(t-cap_t(s,3))/.3,0x12151D,size=44)
    else: chip(c,'OUTSIDE ONLY',540,500,(t-b)/.3,GREEN,0x042515); chip(c,'AWAY FROM WINDOWS',540,620,(t-b-.6)/.3,0x12151D,size=44)
def v_recap(c,t,d,s):
    back_on=cap_t(s,2)+.3
    z=1.09-.09*inout(t/d)
    shot(c,IM['ext_off'],z,.55,.52)
    if t>back_on: shot(c,IM['ext_on'],z,.55,.52,a=cl((t-back_on)/.15))
    gone=1-cl((t-d+.7)/.4)
    if gone>0:
        c.saveLayerAlpha(None,int(255*gone))
        for i,(lab,at) in enumerate((('Flashlight, not candles',.1),('Keep the fridge shut',.7),('Unplug electronics',1.3),('Generator OUTSIDE',cap_t(s,1)))):
            o=inout((t-at)/.35)
            if o<=0: continue
            y=430+i*140; x=90+(1-o)*1000
            rr(c,x,y,900,115,32,P(0x0A1222,222)); c.drawCircle(x+66,y+57,34,P(GREEN))
            c.drawLine(x+50,y+58,x+61,y+70,P(0x042515,stroke=10)); c.drawLine(x+61,y+70,x+84,y+44,P(0x042515,stroke=10))
            f=skia.Font(BOLD,48); c.drawString(lab,x+128,y+75,f,P())
        chip(c,'SAVE THIS',540,1070,(t-cap_t(s,2))/.35,ORANGE); chip(c,'Which one was new? Comment 1-4',540,1195,(t-cap_t(s,1)-.4)/.35,0x12151D,size=40); c.restore()
V=dict(hook=v_hook,dolly=v_dolly,light=v_light,fridge=v_fridge,plug=v_plug,gen=v_gen,recap=v_recap)
vig=skia.Paint(); vig.setShader(skia.GradientShader.MakeRadial((540,900),1250,[C(0,0),C(0,0),C(0,170)],[0,.55,1]))
grain=[]
for i in range(6):
    g=np.random.default_rng(i).integers(0,255,(480,270)).astype(np.uint8); a=np.zeros((480,270,4),np.uint8); a[...,0]=a[...,1]=a[...,2]=g; a[...,3]=255
    grain.append(skia.Image.fromarray(a))
gp=skia.Paint(); gp.setAlphaf(.045); gp.setBlendMode(skia.BlendMode.kOverlay)
def frame(c,T):
    s=[scenes[k_] for k_ in order if scenes[k_]['start']<=T+1e-6][-1]; t=T-s['start']; d=s['dur']; kind=s['kind']
    c.clear(C(0))
    i=order.index(kind)
    V[kind](c,t,d,s)
    if i>0 and t<.22 and kind!='dolly':   # zoom-through transition
        ps=scenes[order[i-1]]; u=t/.22
        c.saveLayerAlpha(None,int(255*(1-u))); c.translate(540,960); c.scale(1+.25*u,1+.25*u); c.translate(-540,-960); V[ps['kind']](c,ps['dur']-1/FPS,ps['dur'],ps); c.restore()
    c.drawRect(R(0,0,W,H),vig)
    c.drawImageRect(grain[int(T*FPS)%6],R(0,0,W,H),S,gp)
    text(c,'FIRST MINUTE GUIDE',540,170,32,0xD5E0F5,220)
    if s['step']:
        for j in range(1,5):
            x=540+(j-2.5)*110; act=j==s['step']
            c.drawCircle(x,250,36 if act else 28,P(RED if j==4 else ORANGE) if j<=s['step'] else P(0x000000,150))
            text(c,str(j),x,265 if act else 262,40 if act else 34,shadow=False)
    c.drawRect(R(0,0,W,10),P(0xFFFFFF,50)); c.drawRect(R(0,0,W*T/TOTAL,10),P(ORANGE))
    for a,b,s_ in s['caps']:
        if a-.04<=t<b+.05:
            f=skia.Font(BOLD,58); lines=[]; cur=''
            for wd in s_.split():
                if f.measureText((cur+' '+wd).strip())>830 and cur: lines.append(cur); cur=wd
                else: cur=(cur+' '+wd).strip()
            lines.append(cur); n=len(lines); o=back((t-a+.04)/.18)
            c.save(); c.translate(540,1405); c.scale(.92+.08*o,.92+.08*o)
            rr(c,-460,-68,920,n*80+46,34,P(0x000000,150))
            total=sum(len(x) for x in s_.split()); said=cl((t-a)/max(.1,b-a-.15))*total; acc=0
            for li,ln in enumerate(lines):
                x=-f.measureText(ln)/2
                for wd in ln.split():
                    c.drawString(wd,x,14+li*80,f,P(YEL if acc<=said<acc+len(wd) else 0xFFFFFF)); x+=f.measureText(wd+' '); acc+=len(wd)
            c.restore()
# ---------- audio
n=int(TOTAL*SR)+1; vo=np.zeros(n); mus=np.zeros(n); fx=np.zeros(n); rng=np.random.default_rng(2)
def put(buf,at,a):
    i=max(0,int(at*SR)); m=min(len(a),n-i)
    if m>0: buf[i:i+m]+=a[:m]
for at,a in voice: put(vo,at,a)
def tm(d): return np.arange(int(d*SR))/SR
def noise(d,k_=8): return np.convolve(rng.standard_normal(int(d*SR)),np.ones(k_)/k_,'same')
T_=np.arange(n)/SR
# tension bed that builds through the video
build=.55+.45*T_/TOTAL
mus=(np.sin(2*np.pi*55*T_)+.55*np.sin(2*np.pi*82.4*T_+1)+.3*np.sin(2*np.pi*110.5*T_)+.18*np.sin(2*np.pi*164.8*T_)*(.5+.5*np.sin(T_*.7)))*build*.5
beat=0.3
while beat<TOTAL:
    u=tm(.22); thump=np.sin(2*np.pi*(62*u-60*u*u))*np.exp(-u*16)
    put(mus,beat,thump*.9); put(mus,beat+.19,thump*.55)
    beat+=1.05-.42*(beat/TOTAL)
g4=scenes['gen']['start']; fx_at=lambda k_,i,off=0: scenes[k_]['start']+scenes[k_]['caps'][i][0]+off
u=tm(.9); put(fx,.6,np.sin(2*np.pi*np.cumsum(240*np.exp(-u*4)+30)/SR)*np.exp(-u*2.5)*1.6); put(fx,.6,noise(.12,3)*np.exp(-tm(.12)*40)*1.5)
for k_ in order[1:]:
    d_=.4; put(fx,scenes[k_]['start']-.2,noise(d_,20)*np.sin(np.pi*tm(d_)/d_)**2*1.6)
def click(at): put(fx,at,noise(.04,2)*np.exp(-tm(.04)*150)*1.4)
click(fx_at('light',0,.75)); click(fx_at('plug',0,.85))
sg=fx_at('plug',2,.25); z=noise(.7,2)*(np.sign(np.sin(2*np.pi*90*tm(.7)))*.5+.5)*np.exp(-tm(.7)*3); put(fx,sg,z*.9)
u=tm(.8); put(fx,g4,np.sin(2*np.pi*47*u)*np.exp(-u*3)*2.0)
L=scenes['gen']['dur']; u=tm(L); put(fx,g4,(np.sign(np.sin(2*np.pi*58*u))*.25+noise(L,30)*.9)*(.6+.4*np.sin(2*np.pi*29*u))*np.minimum(1,u*3)*np.minimum(1,(L-u)*3)*.22)
u=tm(.9); put(fx,fx_at('recap',2,.3),(np.sin(2*np.pi*523*u)+np.sin(2*np.pi*784*u))*np.exp(-u*3.5)*.5)
mix=vo*1.05+mus*.075+fx*.22; mix/=max(1,np.abs(mix).max()/.97); sf.write('audio.wav',mix,SR)
arr=np.zeros((H,W,4),np.uint8); surf=skia.Surface(arr,colorType=skia.kRGBA_8888_ColorType)
if 'preview' in sys.argv:
    from PIL import Image
    marks=[(k_,f_) for k_,f_ in (('hook',.1),('hook',.95),('dolly',.6),('light',.9),('fridge',.9),('plug',.85),('gen',.6),('gen',.95),('recap',.55))]
    sheet=Image.new('RGB',(1800,640))
    for j,(k_,f_) in enumerate(marks):
        with surf as c: frame(c,scenes[k_]['start']+scenes[k_]['dur']*f_)
        surf.flushAndSubmit(); sheet.paste(Image.fromarray(arr[:,:,:3].copy()).resize((200,356) if False else (360,640)) ,((j%5)*360,(j//5)*640)) if j<5 else None
        if j==0: big=Image.new('RGB',(1800,1280)); 
        big.paste(Image.fromarray(arr[:,:,:3].copy()).resize((360,640)),((j%5)*360,(j//5)*640))
    big.save('preview.png'); sys.exit()
p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.wav',
 '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','power_out.mp4'],stdin=subprocess.PIPE)
for i in range(int(TOTAL*FPS)):
    with surf as c: frame(c,i/FPS)
    surf.flushAndSubmit(); p.stdin.write(arr.tobytes())
p.stdin.close(); p.wait(); print('OK')
