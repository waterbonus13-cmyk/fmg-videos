import math, skia
W,H=1080,1920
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
