from PIL import Image, ImageDraw, ImageFont
import math
NAVY=(14,27,48); ORANGE=(255,122,26); WHITE=(255,255,255); GRAY=(170,186,210)
F='/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'
font=lambda s: ImageFont.truetype(F,s)
def clock(d,cx,cy,r):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=WHITE,width=int(r*.11))
    k=r*.72
    d.pieslice([cx-k,cy-k,cx+k,cy+k],-90,0,fill=ORANGE)   # first segment of the dial
    d.line([cx,cy,cx,cy-k],fill=WHITE,width=int(r*.09))
    d.line([cx,cy,cx+k,cy],fill=WHITE,width=int(r*.09))
    d.ellipse([cx-r*.1,cy-r*.1,cx+r*.1,cy+r*.1],fill=WHITE)
    d.rounded_rectangle([cx-r*.16,cy-r*1.27,cx+r*.16,cy-r*1.07],radius=r*.05,fill=WHITE)
S=3
a=Image.new('RGB',(800*S,800*S),NAVY); d=ImageDraw.Draw(a)
clock(d,400*S,425*S,250*S)
a.resize((800,800),Image.LANCZOS).save('logo.png')
b=Image.new('RGB',(2048*S,1152*S),NAVY); d=ImageDraw.Draw(b)
# safe area 1235x338, centred
x0=(2048-1235)//2; cy=1152//2
clock(d,(x0+140)*S,(cy+8)*S,112*S)
tx=(x0+300)*S
def text(y,s,size,col):
    f=font(size*S)
    while d.textlength(s,font=f)>920*S: size-=2; f=font(size*S)
    d.text((tx,y*S),s,font=f,fill=col,anchor='lm')
text(cy-60,'FIRST MINUTE GUIDE',84,WHITE)
text(cy+30,'What to do first when things go wrong',46,ORANGE)
text(cy+100,'HOME  \u2022  ROAD  \u2022  SEVERE WEATHER',34,GRAY)
b.resize((2048,1152),Image.LANCZOS).save('banner.png')
