import bpy, math, sys, random, json, os, time
from mathutils import Vector, noise, Matrix
from bpy_extras.object_utils import world_to_camera_view as w2c
sys.path[:0]=['/home/claude/real','/home/claude/snow']; import scenes as K, snow as N
AS='/home/claude/rail/assets'; N.AS=AS
def link(me,loc=(0,0,0),rz=0,s=1,name='i'):
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler.z=rz; o.scale=(s,s,s); return o
def text(t,loc,size,col,rot=(math.pi/2,0,0),bold=.0):
    cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.offset=size*bold
    cu.materials.append(K.mat('txt'+str(col),col,.5)); o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=rot
    if K.G[0]: o.parent=K.G[0]
    return o
def quads(name,n,rad,sz,m,seed,flat=1.0):
    r=random.Random(seed); V=[];F=[]
    for i in range(n):
        while True:
            p=Vector((r.uniform(-1,1),r.uniform(-1,1),r.uniform(-1,1)))
            if p.length<=1: break
        p*=rad; p.z*=flat
        a=Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(); b=a.orthogonal().normalized(); s=sz*r.uniform(.7,1.3)
        k=len(V); V+= [p+a*s,p+b*s*.55,p-a*s,p-b*s*.55]; F.append((k,k+1,k+2,k+3))
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(m); return me
def trees():
    lm=[K.mat('leaf%d'%i,c,.55,bump=.2,scale=8) for i,c in enumerate([(.045,.11,.012),(.09,.16,.015),(.17,.17,.02),(.03,.08,.015)])]
    for m in lm:
        b=m.node_tree.nodes.get('Principled BSDF')
        if b: b.inputs['Subsurface Weight'].default_value=0; b.inputs['Transmission Weight'].default_value=.12
    cl=[quads('cl%d'%i,380,.95,.11,lm[i],i+1,.8) for i in range(4)]
    bark=K.mat('bark',(.07,.045,.025),.9,bump=1,scale=12)
    trunk=N.cone(0,3.0,.24,.1,bark,10,name='trunk')
    r=random.Random(7)
    def put(x,y,s):
        link(trunk,(x,y,0),r.random()*6,s)
        c=r.choice([0,0,1,1,2,3])
        for k in range(13):
            a=r.random()*6.28; d=r.uniform(0,1.5); h=r.uniform(2.4,5.2)
            link(cl[c if k%4 else (c+1)%4],(x+math.cos(a)*d*s,y+math.sin(a)*d*s,h*s),r.random()*6,s*r.uniform(.8,1.15))
    for y in range(-2,130,5):
        for side in (-1,1):
            if -1<y<21 and side<0: continue
            if 3<y<17: continue
            put(side*r.uniform(11,17),y+r.uniform(-2,2),r.uniform(.8,1.3))
            if r.random()<.6: put(side*r.uniform(19,32),y+r.uniform(-2,2),r.uniform(.9,1.5))
    for x,y in ((-17,4),(-19,14),(-22,24),(-15,30),(14,18),(13,3)): put(x,y,1.2)
    for i in range(45): put(r.uniform(-60,60),r.uniform(135,175),r.uniform(1.3,2.4))
def grass():
    gm=K.mat('blade',(.12,.2,.025),.7); gm2=K.mat('blade2',(.3,.25,.06),.8)
    tufts=[]
    for t in range(4):
        r=random.Random(t); V=[];F=[]
        for i in range(34):
            x,y=r.uniform(-.2,.2),r.uniform(-.2,.2); h=r.uniform(.06,.17); a=r.random()*6.28; dx,dy=math.cos(a)*.007,math.sin(a)*.007
            lx,ly=r.uniform(-.06,.06),r.uniform(-.06,.06); k=len(V); V+=[(x-dx,y-dy,0),(x+dx,y+dy,0),(x+lx,y+ly,h)]; F.append((k,k+1,k+2))
        me=bpy.data.meshes.new('tuft'); me.from_pydata(V,[],F); me.materials.append(gm2 if t==3 else gm); tufts.append(me)
    r=random.Random(11)
    for i in range(5200):
        x=r.uniform(-16,11); y=r.uniform(-4,28)
        if abs(x)<2.2 or 6.1<y<13.9: continue
        link(r.choice(tufts),(x,y,0),r.random()*6,r.uniform(.8,1.5))
def ground():
    K.box(0,80,-.15,400,400,.3,K.mat('field',(.09,.14,.025),.95,bump=.8,scale=3,color2=(.22,.2,.06)),0)
    asph=K.mat('asph',(.035,.035,.04),.85,bump=.5,scale=30,color2=(.07,.07,.075))
    for s in (-1,1): K.box(s*31.8,10,.01,60,7,.03,asph,0)
    yel=K.mat('yl',(.8,.55,.02),.6); wht=K.mat('wl',(.75,.75,.72),.6)
    for s in (-1,1):
        for dy in (-.08,.08): K.box(s*18,10+dy,.032,32,.09,.005,yel,0)
        for dy in (-3.3,3.3): K.box(s*18,10+dy,.032,32,.1,.005,wht,0)
    K.box(-6.3,8.35,.033,.45,3.1,.005,wht,0); K.box(6.3,11.65,.033,.45,3.1,.005,wht,0)
    ball=K.mat('ballast',(.12,.105,.095),.95,bump=1.5,scale=22,color2=(.3,.27,.23))
    for y0,y1 in ((-20,6.45),(13.55,220)):
        V=[(-2.1,y0,0),(-1.5,y0,.14),(1.5,y0,.14),(2.1,y0,0),(-2.1,y1,0),(-1.5,y1,.14),(1.5,y1,.14),(2.1,y1,0)]
        K.mesh('bal',V,[(0,1,5,4),(1,2,6,5),(2,3,7,6)],ball)
    st=K.mesh('stn',[(math.cos(i*2.1)*.035,math.sin(i*2.1)*.035,(i%3)*.018-.018) for i in range(6)],[(0,1,2),(3,5,4),(0,2,5,3),(1,4,5,2),(0,3,4,1)],ball); sm=st.data; bpy.data.objects.remove(st)
    r=random.Random(2)
    for i in range(5000): link(sm,(r.uniform(-1.9,1.9),r.choice([r.uniform(-4,6.4),r.uniform(13.6,32)]),r.uniform(.13,.17)),r.random()*6,r.uniform(.6,1.5))
    wood=K.mat('tie',(.055,.035,.022),.9,bump=1,scale=18)
    y=-20
    while y<200:
        if not 6.4<y<13.6: K.box(0,y,.16,2.6,.24,.1,wood,.02)
        y+=.55
    K.box(0,10,.06,1.2,7.1,.25,asph,.01)
    for s in (-1,1): K.box(s*1.35,10,.06,.9,7.1,.25,asph,.01)
    steel=K.mat('rail',(.35,.33,.31),.28,1); rust=K.mat('rust',(.14,.07,.035),.7,.6)
    for s in (-1,1):
        K.box(s*.72,90,.25,.075,220,.05,steel,.008); K.box(s*.72,90,.215,.03,220,.05,rust,0); K.box(s*.72,90,.195,.14,220,.02,rust,0)
def houses():
    r=random.Random(3)
    def house(x,y,rz,col):
        e=bpy.data.objects.new('h',None); bpy.context.scene.collection.objects.link(e); e.location=(x,y,0); e.rotation_euler.z=rz; K.G[0]=e
        w=K.mat('hw'+str(col),col,.8,bump=.25,scale=6); roof=K.mat('roof',(.07,.04,.035),.7,bump=.8,scale=10); glass=K.mat('hg',(.02,.035,.06),.05,.5); trim=K.mat('trim',(.8,.8,.76),.5)
        K.box(0,0,1.6,7,5,3.2,w,.04)
        K.mesh('gable',[(-3.5,-2.5,3.2),(-3.5,2.5,3.2),(-3.5,0,4.8),(3.5,-2.5,3.2),(3.5,2.5,3.2),(3.5,0,4.8)],[(0,1,2),(3,5,4)],w)
        for s in (-1,1):
            o=K.box(0,s*1.4,4.08,7.6,3.25,.14,roof,.02); o.rotation_euler.x=-s*math.atan2(1.6,2.5)
        for xx in (-2.4,-.4,2.2):
            K.box(xx,-2.52,1.75,1.1,.06,1.2,trim,.01); K.box(xx,-2.56,1.75,.96,.04,1.06,glass,0); K.box(xx,-2.59,1.75,.05,.02,1.06,trim,0); K.box(xx,-2.59,1.75,.96,.02,.05,trim,0)
        K.box(.9,-2.55,1.05,.95,.06,2.1,K.mat('door',(.15,.04,.03),.5),.02); K.box(-2.5,1,4.9,.5,.5,1.2,K.mat('brick',(.2,.07,.05),.9,bump=1,scale=8),.02)
        K.G[0]=None
    house(-23,36,.5,(.55,.5,.4)); house(-27,58,.3,(.28,.34,.42)); house(22,30,-.6,(.6,.58,.52)); house(24,62,-.4,(.35,.18,.12)); house(-24,-2,1.0,(.4,.42,.36))
def poles():
    wood=K.mat('pole',(.09,.06,.04),.9,bump=1,scale=8); blk=K.mat('wire',(.01,.01,.01),.5)
    ys=list(range(-8,190,22))
    for y in ys:
        K.cyl(7.6,y,4.2,.14,8.4,wood); K.box(7.6,y,7.9,1.8,.1,.12,wood,.01)
    for y0,y1 in zip(ys,ys[1:]):
        for dx in (-.8,0,.8): K.wire([(7.6+dx,y0,8),(7.6+dx,(y0+y1)/2,7.55),(7.6+dx,y1,8)],.012,blk)
def hills():
    m=K.mat('hill',(.05,.09,.06),.95,color2=(.13,.15,.08),scale=.08)
    for x,y,rx,h in ((-110,230,90,22),(10,270,130,30),(130,240,100,24),(-220,160,90,18),(220,150,90,20)):
        o=K.ball(x,y,-2,1,m,5,.06); o.scale=(rx,30,h)
def gates(down):
    metal=K.mat('gmetal',(.3,.31,.33),.4,.9); red=K.mat('gred',(.55,.01,.01),.4); wht=K.mat('gwht',(.8,.8,.78),.4); blk=K.mat('gblk',(.012,.012,.012),.5); lamp=K.mat('lampoff',(.12,.004,.004),.15)
    for x,y,d in ((-5.4,6.0,1),(5.4,14.0,-1)):
        K.cyl(x,y,1.75,.09,3.5,metal); K.box(x,y,.15,.5,.5,.3,K.mat('conc',(.3,.29,.27),.9),.04); K.box(x,y,1.05,.4,.4,.45,metal,.05)
        for dx in (-.36,.36):
            K.cyl(x+dx,y-.02,2.55,.24,.08,blk,(math.pi/2,0,0),.01)
            for s in (-1,1):
                K.cyl(x+dx,y+s*.07,2.55,.13,.04,lamp,(math.pi/2,0,0),.008); K.box(x+dx,y+s*.13,2.72,.3,.2,.025,blk,.005)
        for s,a in ((1,.75),(-1,-.75)):
            b=K.box(x,y-.1,3.42,1.75,.035,.24,wht,.01); b.rotation_euler.y=a
        for s,a,t in ((1,.75,'RAILROAD'),(-1,-.75,'CROSSING')):
            text(t,(x,y-.13-(.004 if s>0 else .012),3.42),.17,(.01,.01,.01),(math.pi/2,a,0),.02)
        L=6.0; ang=0 if down else math.radians(82)
        for i in range(10):
            u=(i+.5)*L/10+.25
            o=K.box(x,y+d*u*math.cos(ang),1.05+u*math.sin(ang),.09,L/10,.13,red if i%2==0 else wht,.01); o.rotation_euler.x=d*ang
def ens():
    metal=K.mat('gmetal',(.3,.31,.33),.4,.9); blue=K.mat('ensblue',(.004,.08,.38),.35)
    K.cyl(-5.4,13.75,.9,.045,1.8,metal)
    K.box(-5.4,13.7,1.62,1.25,.04,.72,blue,.02); K.box(-5.4,13.675,1.62,1.19,.004,.66,K.mat('gwht',(.8,.8,.78),.4),.0); K.box(-5.4,13.672,1.62,1.15,.004,.62,blue,0)
    for t,z,s in (('REPORT EMERGENCY',1.85,.1),('OR PROBLEM',1.73,.1),('1-800-555-0142',1.56,.135),('CROSSING  000 000 X',1.4,.085)):
        text(t,(-5.4,13.665,z),s,(.9,.9,.9),(math.pi/2,0,0),.018)
def load_car():
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=AS+'/car.glb'); new=set(bpy.data.objects)-before
    for o in list(new):
        if o.type=='MESH':
            names=' '.join([o.name]+[m.name for m in o.data.materials if m]+[n.image.name for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image])
            if 'khronos' in names.lower(): bpy.data.objects.remove(o); new.discard(o)
    root=bpy.data.objects.new('carroot',None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent=root
    root.location=(0,9.0,.35); root.rotation_euler.z=math.pi/2; bpy.context.view_layer.update()
    return root,[o for o in new if o.type=='MESH']
def train(y):
    e=bpy.data.objects.new('trainroot',None); bpy.context.scene.collection.objects.link(e); e.location=(0,y,0); K.G[0]=e
    body=K.mat('loco',(.015,.04,.16),.38,.3,bump=.08,scale=3); yel=K.mat('locoy',(.85,.5,.01),.4); blk=K.mat('lblk',(.014,.014,.016),.55,.4); glass=K.mat('lg',(.02,.03,.045),.04,.5); steel=K.mat('lst',(.25,.25,.26),.35,1)
    K.box(0,1.5,2.35,2.7,2.2,2.0,yel,.14)
    K.box(0,3.7,3.0,3.05,2.4,2.9,body,.18)
    for s in (-1,1):
        K.box(s*.72,.4,3.72,1.18,.1,.72,glass,.03); K.box(s*1.535,3.2,3.7,.03,1.2,.7,glass,.01)
        K.box(s*.34,.37,2.55,.2,.06,.2,K.mat('thl',(1,.95,.8),.2,emit=(1,.95,.82),strength=30),.04)
        K.box(s*1.05,.37,1.62,.22,.06,.22,K.mat('thl2',(1,.9,.7),.2,emit=(1,.9,.65),strength=18),.05)
        K.wire([(s*1.48,.1,1.25),(s*1.48,.1,2.5),(s*1.48,4,2.5),(s*1.48,16,2.5)],.03,yel)
        for yy in range(1,17,2): K.box(s*1.48,yy,1.9,.05,.05,1.2,yel,.005)
        for yy in (2.0,3.5,5.0,13,14.5,16): K.cyl(s*.75,yy,.78,.52,.14,steel,(0,math.pi/2,0),.02)
        K.box(s*.95,3.5,.8,.25,4.2,.4,blk,.05); K.box(s*.95,14.5,.8,.25,4.2,.4,blk,.05)
    K.box(0,.4,1.35,3.0,.25,.3,blk,.04)
    V=[(-1.5,.5,1.15),(1.5,.5,1.15),(1.25,-.35,.35),(-1.25,-.35,.35)]; K.mesh('pilot',V,[(0,1,2,3)],blk)
    K.box(0,.36,3.05,.5,.08,.22,blk,.02)
    for i,dx in enumerate((-.12,.12)): K.cyl(dx,.31,3.05,.08,.03,K.mat('thl',(1,.95,.8),.2,emit=(1,.95,.82),strength=30),(math.pi/2,0,0),.005)
    text('4027',(0,.38,3.45),.28,(.9,.9,.9),(math.pi/2,0,0),.02)
    K.box(0,9,1.35,3.0,18,.35,blk,.04); K.box(0,11,2.6,2.2,12,2.2,body,.12)
    for yy in (7.5,9,10.5,12,13.5,15):
        for s in (-1,1): K.box(s*1.12,yy,2.6,.05,1.2,1.7,blk,.02)
    cols=[(.35,.08,.04),(.07,.2,.12),(.4,.38,.34),(.3,.12,.03),(.06,.1,.22)]
    for i in range(12):
        yc=26+i*15.5; m=K.mat('box%d'%(i%5),cols[i%5],.65,.3,bump=.3,scale=5)
        K.box(0,yc,2.75,3.0,14,2.9,m,.08); K.box(0,yc,1.15,2.6,14.6,.3,blk,.03)
        for s in (-1,1):
            for k in range(-6,7): K.box(s*1.52,yc+k,2.75,.06,.09,2.8,m,.01)
            for dy in (-5.5,-4.2,4.2,5.5): K.cyl(s*.75,yc+dy,.72,.46,.12,steel,(0,math.pi/2,0),.02)
    K.G[0]=None; return e
def sky():
    W=bpy.data.worlds.new('w'); bpy.context.scene.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3.2); nt.links.new(tc.outputs['Generated'],mp.inputs['Vector'])
    sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
    r=nt.nodes.new('ShaderNodeValToRGB'); E=r.color_ramp.elements; E[0].position=.0; E[0].color=(.85,.5,.28,1); E[1].position=.55; E[1].color=(.05,.13,.34,1)
    m=r.color_ramp.elements.new(.12); m.color=(.62,.62,.66,1); m2=r.color_ramp.elements.new(.27); m2.color=(.2,.37,.68,1); nt.links.new(sep.outputs['Z'],r.inputs['Fac'])
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=12; nz.inputs['Roughness'].default_value=.68; nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.5; cr.color_ramp.elements[1].position=.72; nt.links.new(nz.outputs['Fac'],cr.inputs['Fac'])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(cr.outputs['Color'],mx.inputs['Factor']); nt.links.new(r.outputs['Color'],mx.inputs['A']); mx.inputs['B'].default_value=(1.1,.86,.68,1)
    nt.links.new(mx.outputs['Result'],bg.inputs['Color']); bg.inputs['Strength'].default_value=.95
    K.light('SUN',(0,0,30),4.2,(1,.72,.45),(-14,-9,9),angle=.02)
def build(down=True,car=True,trainy=None):
    K.reset(); sky(); ground(); grass(); trees(); houses(); poles(); hills(); gates(down); ens()
    cr=load_car() if car else None
    if trainy is not None: train(trainy)
    return cr
CAMS={'A':((-4.6,-2.6,1.75),(.1,12,1.25),34),'B':((-3.9,3.6,1.45),(-.4,9.3,.85),40),'C':((-10.2,22.5,1.75),(-2.6,11.2,1.05),40),'S':((-7.0,9.6,1.6),(-5.6,13.8,1.35),48),'G':((-10.5,3.6,2.2),(-.8,9.6,.9),36)}
def cam(n): l,t,f=CAMS[n]; return K.camera(l,t,f)
BG={'Au':('A',{'down':False}),'Ad':('A',{}),'An':('A',{'car':False}),'Bu':('B',{'down':False}),'Bd':('B',{}),'C':('C',{}),'Cn':('C',{'car':False}),'S':('S',{}),'G':('G',{})}
def proj(camo,p): c=w2c(bpy.context.scene,camo,Vector(p)); return [c.x,1-c.y]
LAMPS=[(x+dx,y-.13,2.55) for x,y in ((-5.4,6.0),(5.4,14.0)) for dx in (-.36,.36)]
def holdfg(keep):
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE','FONT') and o not in keep: o.is_shadow_catcher=True
    bpy.context.scene.render.film_transparent=True
def skycatch():
    bpy.context.scene.render.film_transparent=True
if __name__=='__main__':
    mode=sys.argv[1]; args=sys.argv[2:]
    draft=mode=='draft'
    if mode in('draft','bg'):
        meta={}
        for n in (args or list(BG)):
            c,kw=BG[n]; build(**kw); camo=cam(c); N.settings(8 if draft else 20,*((270,480) if draft else (1080,1920)))
            meta[n]={'lamps':[proj(camo,p) for p in LAMPS],'vp':proj(camo,(0,6000,1.75)),'car':proj(camo,(0,9,.9)),'sign':proj(camo,(-5.4,13.7,1.6)),'gate':proj(camo,(-5.4,8.5,1.05))}
            N.shoot(f'/home/claude/rail/{mode}_{n}.png')
        try: old=json.load(open('/home/claude/rail/meta.json'))
        except Exception: old={}
        old.update(meta); json.dump(old,open('/home/claude/rail/meta.json','w'))
    elif mode in('objs','objsdraft'):
        d=mode=='objsdraft'; res=(270,480) if d else (1080,1920); tag='d' if d else ''
        for n,c,what,kw in (('trainA','A','train',{'trainy':15.0}),('carA','A','car',{}),('carB','B','car',{})):
            if args and n not in args: continue
            cr=build(**kw); camo=cam(c); N.settings(8 if d else 16,*res)
            keep=set(cr[1]) if what=='car' else set(bpy.data.objects['trainroot'].children)
            if what=='train':
                for o in cr[1]: o.hide_render=True
            holdfg(keep)
            if what=='train':
                for o in bpy.data.objects:
                    if o.get('none'): pass
            N.shoot(f'/home/claude/rail/{tag}O_{n}.png')
    elif mode in('layers','test'):
        T=json.load(open('/home/claude/rail/timeline.json'))
        for L in T['layers']:
            if args and L['name'] not in args: continue
            c,kw=BG[L['bg']]; build(**kw); camo=cam(c); N.settings(8 if mode=='layers' else 5,*((720,1280) if mode=='layers' else (270,480)))
            root,arm,A=N.load_man([L['act']])
            for m in bpy.data.materials:
                if m.name.startswith('m014') and m.node_tree:
                    b=m.node_tree.nodes.get('Principled BSDF')
                    if b:
                        for k,v in (('Roughness',.6),('Specular IOR Level',.3)):
                            for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
                            b.inputs[k].default_value=v
            if L['name']=='call': bpy.context.scene['phone']=1; N.phone(arm)
            keep=set(o for o in bpy.data.objects if o.type=='MESH' and (o.name in('phone','pscreen') or (o.parent and (o.parent==arm or o.parent==root or (o.parent.parent==root)))))
            holdfg(keep); meta={}
            for i in range(L['n']):
                N.pose(root,arm,A[L['act']],L['f0']+i*2,L['pos'],L['head'],False)
                if L['run']:
                    act=A[L['act']][1]; n=int(act.frame_range[1]-act.frame_range[0]); d=L['run']*((L['f0']+i*2)//n); h=math.radians(L['head'])
                    root.location.x+=math.sin(h)*d; root.location.y-=math.cos(h)*d; bpy.context.view_layer.update()
                meta[i]=N.bbox(camo,arm,.05)
                fp=f"/home/claude/rail/L_{L['name']}_{i:03d}.png"
                if mode=='test':
                    N.shoot(fp.replace('/L_','/T_')); break
                if os.path.exists(fp) or (L['step']>1 and i%2 and i<L['n']-1): continue
                try: N.shoot(fp)
                except RuntimeError:   # character has left the frame
                    from PIL import Image as _I
                    _I.new('RGBA',(720,1280),(0,0,0,0)).save(fp); print('DONE blank',fp,flush=True)
            json.dump(meta,open(f"/home/claude/rail/head_{L['name']}.json",'w'))
