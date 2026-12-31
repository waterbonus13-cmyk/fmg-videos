import math, random, subprocess, numpy as np, skia, soundfile as sf
from kokoro_onnx import Kokoro
W,H,FPS,SR=1080,1920,30,24000
# ---------- narration: one clip per caption, so captions match the voice exactly
SCENES=[
 ('alert','BURST PIPE','Your first minute',["A pipe just burst.","Water is pouring in.","Here is your first minute."]),
 ('valve','STEP 1','Shut off the main water',["Step one: shut off the main water valve.","It's often near the water meter,","or where the pipe enters your home.","Turn a wheel clockwise.","Turn a lever one quarter turn."]),
 ('power','STEP 2','Cut the power, stay dry',["Step two: is water near outlets?","Cut the power,","but only if you can stay completely dry.","If you can't, call your utility."]),
 ('faucet','STEP 3','Open the cold faucets',["Step three: open your cold faucets.","This drains the pipes","and relieves the pressure."]),
 ('call','STEP 4','Call and document',["Step four: call a plumber,","and photograph the damage","for your insurance."]),
 ('recap','TONIGHT','Find your main valve',["Tonight, find your main valve,","before you need it.","Follow First Minute Guide."])]
k=Kokoro('/home/claude/tts/kokoro-v1.0.onnx','/home/claude/tts/voices-v1.0.bin')
voice=[]; scenes=[]; t=0.0
for kind,kick,head,caps in SCENES:
    start=t; cl=[]; t+=0.35
    for c in caps:
        a,sr=k.create(c,voice='af_heart',speed=1.02,lang='en-us'); assert sr==SR
        voice.append((t,a)); d=len(a)/SR; cl.append((t-start,t-start+d,c)); t+=d+0.06
    t+=0.55; t=math.ceil(t*FPS)/FPS
    scenes.append(dict(kind=kind,kick=kick,head=head,caps=cl,start=start,dur=t-start))
TOTAL=t; print('seconds',round(TOTAL,2))
# ---------- drawing helpers
def C(h,a=255): return skia.ColorSetARGB(int(a),(h>>16)&255,(h>>8)&255,h&255)
def P(col=0xFFFFFF,a=255,stroke=0,blur=0,cap=True):
    p=skia.Paint(AntiAlias=True,Color=C(col,a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        if cap: p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    return p
def G(x0,y0,x1,y1,cols):
    p=skia.Paint(AntiAlias=True); p.setShader(skia.GradientShader.MakeLinear([(x0,y0),(x1,y1)],[C(c) for c in cols])); return p
def R(x,y,w,h): return skia.Rect.MakeXYWH(x,y,w,h)
def rr(c,x,y,w,h,r,p): c.drawRoundRect(R(x,y,w,h),r,r,p)
def card(c,x,y,w,h,r,cols):
    rr(c,x,y+18,w,h,r,P(0x000000,110,blur=22)); rr(c,x,y,w,h,r,G(x,y,x,y+h,cols))
tf=lambda f: skia.Typeface.MakeFromFile('/usr/share/fonts/truetype/google-fonts/'+f)
BOLD=tf('Poppins-Bold.ttf'); MED=tf('Poppins-Medium.ttf')
def text(c,s,x,y,size,p,face=BOLD,maxw=940,align='c'):
    f=skia.Font(face,size); f.setSubpixel(True)
    while f.measureText(s)>maxw: size-=2; f.setSize(size)
    w=f.measureText(s); c.drawString(s,x-(w/2 if align=='c' else 0),y,f,p); return w
cl=lambda x:max(0.0,min(1.0,x))
def ease(x): x=cl(x); return 1-(1-x)**3
def back(x): x=cl(x)-1; return 1+2.7*x**3+1.7*x**2
def inout(x): x=cl(x); return x*x*(3-2*x)
ORANGE,BLUE,RED,GREEN=0xFF7A1A,0x45AAFF,0xFF4D4F,0x35D07F
def drop(c,x,y,r,a=255):
    p=skia.Path(); p.moveTo(x,y-r*2.3); p.cubicTo(x+r*.5,y-r*1.2,x+r,y-r*.6,x+r,y); p.arcTo(R(x-r,y-r,2*r,2*r),0,180,False); p.cubicTo(x-r,y-r*.6,x-r*.5,y-r*1.2,x,y-r*2.3); c.drawPath(p,P(0x7CC8FF,a))
def water(c,x0,x1,top,bot,t):
    p=skia.Path(); p.moveTo(x0,bot); p.lineTo(x0,top)
    for x in range(int(x0),int(x1)+12,12):
        p.lineTo(min(x,x1),top+9*math.sin(x/55+t*4)+5*math.sin(x/27-t*6))
    p.lineTo(x1,bot); p.close()
    q=G(0,top,0,bot,[0x3FA9F5,0x0B4C8C]); q.setAlphaf(.88); c.drawPath(p,q)
def pipe_h(c,x0,x1,y,h=92,cols=(0xF2C27B,0xB06A2C,0x6E3D17)):
    c.drawRect(R(x0,y-h/2,x1-x0,h),G(0,y-h/2,0,y+h/2,list(cols)))
    c.drawRect(R(x0,y-h*.28,x1-x0,7),P(0xFFFFFF,90))
    for x in (x0+90,x1-120): rr(c,x,y-h/2-12,44,h+24,9,G(0,y-h/2,0,y+h/2,list(cols)))
def wall(c,x,y,w,h):
    card(c,x,y,w,h,40,[0x34496F,0x22334F])
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(R(x,y,w,h),40,40),True)
    for i,yy in enumerate(range(int(y),int(y+h),70)):
        c.drawLine(x,yy,x+w,yy,P(0xFFFFFF,16,stroke=3))
        for xx in range(int(x)+(i%2)*90,int(x+w),180): c.drawLine(xx,yy,xx,yy+70,P(0xFFFFFF,16,stroke=3))
    c.restore()
# ---------- scene art (area roughly x 70..1010, y 520..1270)
def a_alert(c,t,d):
    wall(c,80,540,920,720)
    sh=6*math.sin(t*60) if .5<t<1.2 else 0
    c.save(); c.translate(sh,0); pipe_h(c,80,1000,780); c.restore()
    o=ease((t-.45)/.3)
    if o>0:
        p=skia.Path(); p.moveTo(505,734); p.lineTo(540,772); p.lineTo(522,790); p.lineTo(562,826); p.lineTo(552,785); p.lineTo(578,764); p.lineTo(548,734); p.close(); c.drawPath(p,P(0x07101F))
        c.drawCircle(540,770,140*o,P(0x7CC8FF,70,blur=45))
        rnd=random.Random(3)
        for i in range(120):
            vx=rnd.uniform(-430,430); vy=rnd.uniform(-520,60); life=rnd.uniform(.6,1.1)
            u=((t-.45)+rnd.random()*life)%life
            x=540+vx*u; y=770+vy*u+820*u*u
            if 90<x<990 and 560<y<1240: drop(c,x,y,rnd.uniform(5,13),int(255*(1-u/life*.6)))
        c.save(); c.clipRRect(skia.RRect.MakeRectXY(R(80,540,920,720),40,40),True)
        water(c,80,1000,1260-250*inout((t-.6)/(d-.6)),1262,t); c.restore()
    a=int(70+70*math.sin(t*7))
    rr(c,30,30,W-60,H-60,60,P(RED,max(0,a),stroke=16,blur=14))
def a_valve(c,t,d):
    turn=inout((t-d*.52)/(d*.22)); flow=1-turn
    wall(c,80,540,920,720)
    pipe_h(c,80,1000,1090)
    for i in range(9):   # flow chevrons slow down and stop as the valve closes
        ph=(t*260 if t<d*.52 else d*.52*260+(t-d*.52)*260*flow*.5)
        x=110+((i*105+ph)%880)
        p=skia.Path(); p.moveTo(x-16,1068); p.lineTo(x+8,1090); p.lineTo(x-16,1112); c.drawPath(p,P(BLUE,int(235*max(flow,.12)),stroke=11))
    rr(c,478,985,124,160,22,G(478,0,602,0,[0x7A4A1E,0xE7B46C,0x7A4A1E])); c.drawRect(R(525,860,30,130),G(525,0,555,0,[0x8A96A8,0xF2F5FA,0x8A96A8]))
    c.save(); c.translate(540,830); c.rotate(540*turn)
    c.drawCircle(0,8,170,P(0x000000,100,stroke=42,blur=12))
    for j in range(5):
        a=j*math.tau/5; c.drawLine(0,0,165*math.cos(a),165*math.sin(a),P(0xD9332F,stroke=30))
    c.drawCircle(0,0,170,P(0xE8413B,stroke=42)); c.drawCircle(0,0,170,P(0xFF8A80,120,stroke=10)); c.drawCircle(0,0,44,P(0xF2F5FA)); c.restore()
    g=skia.Path(); g.addArc(R(318,608,444,444),-140,100); c.drawPath(g,P(0xFFFFFF,220,stroke=14))
    c.drawLine(710,660,710,624,P(0xFFFFFF,220,stroke=14)); c.drawLine(710,660,674,664,P(0xFFFFFF,220,stroke=14))
    o=back((t-d*.74)/.4)
    if o>0:   # lever valve inset
        c.save(); c.translate(840,660); c.scale(o,o); card(c,-135,-95,270,200,28,[0xFFFFFF,0xD9E2F1])
        c.drawRect(R(-105,20,210,44),G(0,20,0,64,[0xE7B46C,0x7A4A1E]))
        c.save(); c.translate(0,20); c.rotate(-90*(1-inout((t-d*.8)/.8))+0); c.drawLine(0,0,0,-88,P(0xE8413B,stroke=26)); c.restore()
        c.drawCircle(0,20,18,P(0x22334F)); text(c,'LEVER',0,95,30,P(0x22334F)); c.restore()
    if turn>=1:
        o=back((t-d*.74)/.4); rr(c,180,1180,360*o,60,30,P(GREEN)); text(c,'WATER OFF',180+180*o,1222,36*max(o,.1),P(0x06301B))
def a_power(c,t,d):
    wall(c,80,540,920,720)
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(R(80,540,920,720),40,40),True)
    top=1180-90*inout(t/d)
    card(c,150,930,190,230,26,[0xF7F9FC,0xC9D3E6])
    for yy in (975,1070):
        rr(c,205,yy,16,48,6,P(0x22334F)); rr(c,268,yy,16,48,6,P(0x22334F))
    water(c,80,1000,top,1262,t); c.restore()
    off=back((t-d*.3)/.35)
    card(c,520,560,390,450,30,[0xAEB9CC,0x6F7C93]); rr(c,548,586,334,398,18,P(0x1A2438))
    for i in range(10):
        x=575+(i%2)*160; y=612+(i//2)*62; s=cl(off*1.0-0)
        rr(c,x,y,122,48,10,P(0x3A4964)); rr(c,x+8+(62*(1-s)),y+8,44,32,7,P(GREEN if s<.5 else 0x7E8AA3))
    text(c,'POWER OFF' if off>.5 else 'POWER ON',715,955,38,P(GREEN if off>.5 else ORANGE))
    if t<d*.3:
        for i in range(3):
            if int(t*9+i)%3==0:
                p=skia.Path(); x=360+i*55; p.moveTo(x,930); p.lineTo(x-22,975); p.lineTo(x+4,975); p.lineTo(x-14,1025); c.drawPath(p,P(0xFFE14D,stroke=9))
    o=back((t-d*.45)/.45)
    if o>0:
        c.save(); c.translate(290,700); c.scale(o,o)
        p=skia.Path(); p.moveTo(0,-135); p.lineTo(150,115); p.lineTo(-150,115); p.close()
        c.drawPath(p,P(0x000000,110,blur=18)); c.drawPath(p,P(0xFFC61A)); c.drawPath(p,P(0xFFC61A,stroke=24))
        rr(c,-13,-55,26,95,13,P(0x1A2438)); c.drawCircle(0,75,17,P(0x1A2438)); c.restore()
        text(c,'STAY DRY',290,875,48,P(0xFFC61A,int(255*cl(o))))
def a_faucet(c,t,d):
    wall(c,80,540,920,720)
    chrome=[0x8994A8,0xF4F7FC,0x9AA6BA]
    opn=inout((t-.5)/.8)
    rr(c,300,800,86,330,30,G(300,0,386,0,chrome))
    p=skia.Path(); p.moveTo(343,830); p.cubicTo(343,640,620,640,620,830); c.drawPath(p,P(0x9AA6BA,stroke=74)); c.drawPath(p,P(0xF4F7FC,stroke=26))
    rr(c,578,820,84,42,10,G(578,0,662,0,chrome))
    c.save(); c.translate(343,900); c.rotate(-80*opn); rr(c,-170,-22,180,44,22,G(0,-22,0,22,[0xF4F7FC,0x7F8BA0])); c.drawCircle(-150,0,13,P(BLUE)); c.restore()
    if opn>.1:
        w=44*opn; c.drawRect(R(620-w/2,862,w,240),G(620-w/2,0,620+w/2,0,[0x2D86D9,0xBFE5FF,0x2D86D9]))
        for i in range(10):
            y=870+((t*520+i*47)%225); c.drawLine(620+10*math.sin(i*2),y,620+10*math.sin(i*2),y+22,P(0xFFFFFF,150,stroke=5))
        for i in range(14):
            u=(t*1.7+i/14)%1; drop(c,620+(i%7-3)*34*u*1.6,1100-60*math.sin(u*math.pi),7,int(255*(1-u)))
    rr(c,170,1105,680,150,44,G(0,1105,0,1255,[0xF7F9FC,0xB9C5DA])); rr(c,205,1105,610,36,18,P(0x7C8AA5,120))
    c.drawCircle(840,720,112,P(0x000000,90,blur=16)); c.drawCircle(840,710,112,P(0xF7F9FC)); c.drawCircle(840,710,112,P(0x8994A8,stroke=14))
    c.drawArc(R(762,632,156,156),180,60,False,P(GREEN,stroke=16)); c.drawArc(R(762,632,156,156),300,60,False,P(RED,stroke=16))
    ang=math.radians(340-150*inout((t-1.2)/(d-2))); c.drawLine(840,710,840+80*math.cos(ang),710+80*math.sin(ang),P(0x1A2438,stroke=10)); c.drawCircle(840,710,14,P(0x1A2438))
    text(c,'PRESSURE',840,775,24,P(0x44536E))
def a_call(c,t,d):
    j=7*math.sin(t*38) if (t%1.3)<.5 and t<d*.45 else 0
    x=140+j; card(c,x,580,360,660,62,[0x2C3D5E,0x111A2C]); rr(c,x+18,598,324,624,48,G(0,598,0,1222,[0x17304F,0x0C1728])); rr(c,x+125,620,110,30,15,P(0x050A14))
    for i in range(3):
        u=(t*.9+i/3)%1; c.drawCircle(x+180,850,85+110*u,P(GREEN,int(140*(1-u)),stroke=8))
    c.drawCircle(x+180,850,85,P(GREEN))
    p=skia.Path(); p.moveTo(x+150,818); p.cubicTo(x+148,866,x+168,884,x+212,882); c.drawPath(p,P(0xFFFFFF,stroke=24))
    c.drawLine(x+150,818,x+164,832,P(0xFFFFFF,stroke=36)); c.drawLine(x+198,870,x+212,882,P(0xFFFFFF,stroke=36))
    text(c,'Plumber',x+180,1045,46,P()); text(c,'Calling...',x+180,1100,30,P(0x9FB3D1),MED)
    o=back((t-d*.3)/.5)
    if o>0:
        c.save(); c.translate(750,900); c.scale(o,o); c.rotate(5)
        card(c,-215,-275,430,540,22,[0xFFFFFF,0xE7ECF5])
        c.save(); c.clipRect(R(-185,-245,370,390)); c.drawRect(R(-185,-245,370,390),P(0x2B3F62))
        pipe_h(c,-185,185,-130,54); water(c,-185,185,40,146,t)
        for i in range(8): drop(c,-10+(i%5-2)*28,-60+((t*160+i*31)%110),9)
        c.restore(); text(c,'Damage photo',0,215,38,P(0x22334F)); c.restore()
        fl=1-abs(t-d*.55)/.18
        if fl>0: c.drawRect(R(0,0,W,H),P(0xFFFFFF,int(210*fl)))
def a_recap(c,t,d):
    items=['Shut off main water','Cut power, only if dry','Open cold faucets','Call plumber, take photos']
    for i,s in enumerate(items):
        o=ease((t-.2-i*.28)/.45); y=560+i*150; x=90+(1-o)*900
        card(c,x,y,900,122,34,[0x2B406A,0x1F3052]); c.drawCircle(x+70,y+61,36,P(GREEN))
        k_=cl((t-.6-i*.28)/.3); 
        if k_>0: c.drawLine(x+53,y+62,x+53+13*min(1,k_*2),y+62+14*min(1,k_*2),P(0x06301B,stroke=11))
        if k_>.5: c.drawLine(x+66,y+76,x+66+22*(k_*2-1),y+76-28*(k_*2-1),P(0x06301B,stroke=11))
        text(c,s,x+135,y+78,46,P(),maxw=730,align='l')
    o=back((t-d*.55)/.5)
    if o>0:
        c.save(); c.translate(540,1225); c.scale(o,o); rr(c,-300,-58,600,116,58,P(ORANGE,150,blur=26)); rr(c,-300,-58,600,116,58,G(0,-58,0,58,[0xFF9A45,0xF2650A]))
        text(c,'FOLLOW FOR MORE',0,18,48,P()); c.restore()
ART=dict(alert=a_alert,valve=a_valve,power=a_power,faucet=a_faucet,call=a_call,recap=a_recap)
def frame(c,T):
    s=[s for s in scenes if s['start']<=T+1e-6][-1]; t=T-s['start']; d=s['dur']
    c.drawRect(R(0,0,W,H),G(0,0,0,H,[0x172C52,0x0B1427,0x070D1B]))
    c.drawCircle(200+90*math.sin(T*.25),420,330,P(BLUE,34,blur=160)); c.drawCircle(900,1500+80*math.cos(T*.3),380,P(ORANGE,26,blur=170))
    rnd=random.Random(9)
    for i in range(45):
        x=rnd.uniform(0,W); y=(rnd.uniform(0,H)-T*rnd.uniform(8,30))%H; c.drawCircle(x,y,rnd.uniform(1.5,4),P(0xFFFFFF,rnd.randint(18,60)))
    # header: brand + one-minute timer
    text(c,'FIRST MINUTE GUIDE',80,188,34,P(0x9FB3D1),align='l')
    sec=int(T); rr(c,830,142,170,66,33,P(0xFFFFFF,28)); text(c,f'0:{min(sec,59):02d}',915,190,42,P(ORANGE))
    rr(c,80,235,920,12,6,P(0xFFFFFF,35)); rr(c,80,235,max(12,920*T/TOTAL),12,6,G(80,0,1000,0,[0xFFB066,0xFF6A00]))
    z=1+.035*(t/d); en=ease(t/.45); ex=ease((t-(d-.22))/.22)
    c.save(); c.translate((1-en)*130-ex*130,0)
    f=skia.Font(BOLD,40); w=f.measureText(s['kick'])+70
    rr(c,540-w/2,290,w,72,36,P(RED if s['kind']=='alert' else ORANGE)); text(c,s['kick'],540,340,40,P())
    text(c,s['head'],540,450,70,P())
    c.translate(540,900); c.scale(z,z); c.translate(-540,-900); ART[s['kind']](c,t,d); c.restore()
    if ex>0 or t<.18: c.drawRect(R(0,260,W,1090),P(0x0B1427,int(255*max(ex*.9,1-t/.18 if t<.18 else 0))))
    for a,b,s_ in s['caps']:
        if a-.05<=t<b+.08:
            words=s_.split(); lines=[]; cur=''
            f=skia.Font(BOLD,54)
            for wd in words:
                if f.measureText((cur+' '+wd).strip())>820 and cur: lines.append(cur); cur=wd
                else: cur=(cur+' '+wd).strip()
            lines.append(cur); o=back((t-a+.05)/.22); n=len(lines)
            c.save(); c.translate(540,1430); c.scale(.9+.1*o,.9+.1*o)
            rr(c,-450,-62,900,n*76+44,36,P(0x000000,165))
            total=sum(len(x) for x in s_.split()); said=cl((t-a)/(b-a))*total; acc=0
            for i,ln in enumerate(lines):
                x=-f.measureText(ln)/2
                for wd in ln.split():
                    on=acc<=said; c.drawString(wd,x,14+i*76,f,P(0xFFD23F if acc<=said<acc+len(wd) else (0xFFFFFF if on else 0x8FA0BC))); x+=f.measureText(wd+' '); acc+=len(wd)
            c.restore()
# ---------- audio: voice + soft music bed + transition sounds
n=int(TOTAL*SR)+SR//2; vo=np.zeros(n); mus=np.zeros(n); fx=np.zeros(n)
for at,a in voice: i=int(at*SR); vo[i:i+len(a)]+=a
chords=[[220,261.6,329.6],[174.6,220,261.6],[196,246.9,293.7],[164.8,207.7,246.9]]
L=int(4*SR); tt=np.arange(L)/SR
for i in range(0,n,L):
    env=np.minimum(1,tt/.8)*np.minimum(1,(4-tt)/.8); ch=chords[(i//L)%4]
    seg=sum(np.sin(2*np.pi*f_*tt)+.3*np.sin(4*np.pi*f_*tt) for f_ in ch)*env/3
    for b in range(8):   # gentle pulse
        j=int(b*.5*SR); u=np.arange(int(.4*SR))/SR; seg[j:j+len(u)]+=.5*np.sin(2*np.pi*ch[0]/2*u)*np.exp(-u*9)
    m=min(L,n-i); mus[i:i+m]+=seg[:m]
rng=np.random.default_rng(1)
for s in scenes:
    u=np.arange(int(.35*SR))/SR; w=np.convolve(rng.standard_normal(len(u)),np.ones(14)/14,'same')*np.sin(np.pi*u/.35)**2
    i=max(0,int((s['start']-.12)*SR)); fx[i:i+len(w)]+=w[:n-i]
L1=int(scenes[0]['dur']*SR); noise=np.convolve(rng.standard_normal(L1),np.ones(5)/5,'same'); env=np.clip((np.arange(L1)/SR-.45)*4,0,1)*np.clip((scenes[0]['dur']-np.arange(L1)/SR)*3,0,1); fx[:L1]+=noise*env*.18
mix=vo*1.0+mus*.045+fx*.18; mix*=np.minimum(1,(n-np.arange(n))/(SR*1.0)); mix/=max(1,np.abs(mix).max()/0.97)
sf.write('audio.wav',mix,SR)
# ---------- video
arr=np.zeros((H,W,4),np.uint8); surf=skia.Surface(arr,colorType=skia.kRGBA_8888_ColorType)
p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i','audio.wav',
 '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-af','loudnorm=I=-14:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart','burst_pipe_v2.mp4'],stdin=subprocess.PIPE)
marks=[s['start']+s['dur']*.82 for s in scenes]; shots=[]
for i in range(int(TOTAL*FPS)):
    with surf as c: frame(c,i/FPS)
    surf.flushAndSubmit(); p.stdin.write(arr.tobytes())
    if any(i==int(m*FPS) for m in marks): shots.append(arr.copy())
p.stdin.close(); p.wait()
from PIL import Image
sheet=Image.new('RGB',(1080,1280))
for j,a in enumerate(shots): sheet.paste(Image.fromarray(a[:,:,:3]).resize((360,640)),(j%3*360,j//3*640))
sheet.save('sheet.png')
