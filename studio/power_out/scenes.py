import bpy, math, sys, random, time
from mathutils import Vector, Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); M.clear(); G[0]=None
M={}; G=[None]
def mat(name,color,rough=.5,metal=0.0,bump=0.0,scale=20,color2=None,stretch=(1,1,1),emit=None,strength=0):
    if name in M: return M[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=strength
    if bump or color2:
        tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch
        nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=9
        nt.links.new(tc.outputs['Object'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
        if color2:
            r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.38; e[0].color=(*color,1); e[1].position=.65; e[1].color=(*color2,1)
            nt.links.new(nz.outputs['Fac'],r.inputs['Fac']); nt.links.new(r.outputs['Color'],b.inputs['Base Color'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
            nt.links.new(nz.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
    M[name]=m; return m
def reg(o,m=None,bev=0,smooth=False):
    if m: o.data.materials.append(m)
    if bev:
        md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=3; md.limit_method='ANGLE'
    if smooth or bev:
        for p in o.data.polygons: p.use_smooth=True
    if G[0]: o.parent=G[0]
    return o
def mesh(name,verts,faces,m,bev=0):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return reg(o,m,bev)
def box(x,y,z,sx,sy,sz,m,bev=.01,rz=0,rx=0,ry=0):
    h=[sx/2,sy/2,sz/2]
    v=[(i*h[0],j*h[1],k*h[2]) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=mesh('b',v,f,m,min(bev,min(sx,sy,sz)*.4) if bev else 0); o.location=(x,y,z); o.rotation_euler=(rx,ry,rz); return o
def cyl(x,y,z,r,h,m,rot=(0,0,0),bev=.004):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,location=(x,y,z),vertices=32,rotation=rot); return reg(bpy.context.object,m,min(bev,r*.4))
def ball(x,y,z,r,m,sub=3,disp=0):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r,subdivisions=sub,location=(x,y,z)); o=reg(bpy.context.object,m,smooth=True)
    if disp:
        t=bpy.data.textures.new('d','CLOUDS'); t.noise_scale=r*.35; md=o.modifiers.new('d','DISPLACE'); md.texture=t; md.strength=disp
    return o
def wire(pts,r,m):
    c=bpy.data.curves.new('w','CURVE'); c.dimensions='3D'; c.bevel_depth=r; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for p,co in zip(s.bezier_points,pts): p.co=co; p.handle_left_type=p.handle_right_type='AUTO'
    o=bpy.data.objects.new('w',c); bpy.context.scene.collection.objects.link(o); c.materials.append(m); return o
def light(kind,loc,energy,color,target=None,**kw):
    L=bpy.data.lights.new('l',kind); L.energy=energy; L.color=color
    for k,v in kw.items(): setattr(L,k,v)
    o=bpy.data.objects.new('l',L); bpy.context.scene.collection.objects.link(o); o.location=loc
    if target: o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if G[0]: o.parent=G[0]
    return o
def world(stars=True,st=1.0):
    W=bpy.data.worlds.new('w'); bpy.context.scene.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=0; e[0].color=(.055,.085,.17,1); e[1].position=.6; e[1].color=(.003,.006,.022,1)
    nt.links.new(sep.outputs['Z'],r.inputs['Fac']); col=r.outputs['Color']
    if stars:
        v=nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=130; nt.links.new(tc.outputs['Generated'],v.inputs['Vector'])
        mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.09; mr.inputs['From Max'].default_value=.02; nt.links.new(v.outputs['Distance'],mr.inputs['Value'])
        ad=nt.nodes.new('ShaderNodeVectorMath'); ad.operation='ADD'; nt.links.new(col,ad.inputs[0]); nt.links.new(mr.outputs['Result'],ad.inputs[1]); col=ad.outputs['Vector']
    nt.links.new(col,bg.inputs['Color']); bg.inputs['Strength'].default_value=st
def camera(loc,target,lens=30,f=0,focus=None):
    cam=bpy.data.cameras.new('c'); cam.lens=lens; co=bpy.data.objects.new('c',cam); S=bpy.context.scene; S.collection.objects.link(co); S.camera=co
    aim(co,loc,target)
    if f: cam.dof.use_dof=True; cam.dof.aperture_fstop=f; cam.dof.focus_distance=(Vector(focus or target)-Vector(loc)).length
    return co
def aim(co,loc,target):
    co.location=loc; co.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()

# ---------------- exterior street ----------------
def glass(on,warm=True):
    if on:
        k='lit%d'%random.randrange(4); s=random.choice((2.2,3.0,4.0))
        return mat(k,(.3,.2,.1),.4,emit=random.choice(((1,.62,.26),(1,.72,.38),(1,.55,.2),(.9,.78,.55))),strength=s)
    return mat('glassoff',(.008,.012,.02),.06,.3)
def window(x,y,z,w,h,on,trim):
    box(x,y,z,w,.06,h,glass(on),0)
    for dx in (-w/2,0,w/2): box(x+dx,y-.045,z,.05 if dx==0 else .09,.05,h+.09,trim,.008)
    for dz in (-h/2,0,h/2): box(x,y-.045,z+dz,w+.09,.05,.05 if dz==0 else .09,trim,.008)
    box(x,y-.08,z-h/2-.08,w+.25,.14,.07,trim,.01)
def house(x,y,rz,w,d,h,color,roofc,on,name,porch=True):
    e=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(e); e.location=(x,y,0); e.rotation_euler.z=rz; G[0]=e
    wm=mat(name+'w',color,.75,bump=.5,scale=3,stretch=(.2,.2,14)); trim=mat('trim',(.55,.53,.48),.45)
    rm=mat(name+'r',roofc,.8,bump=.9,scale=14)
    box(0,d/2,h/2,w,d,h,wm,.02)
    rh=w*.36; o=.35
    mesh('gable',[(-w/2,0,h),(w/2,0,h),(0,0,h+rh)],[(0,1,2)],wm)
    for s in (-1,1):
        mesh('roof',[(s*(w/2+o),-o,h-o*.55),(0,-o,h+rh+.08),(0,d+o,h+rh+.08),(s*(w/2+o),d+o,h-o*.55)],[(0,1,2,3)],rm)
        wire([(s*(w/2+o),-o-.02,h-o*.55),(0,-o-.02,h+rh+.08)],.07,trim).parent=e
    box(w*.28,d*.6,h+rh*.8,.5,.5,1.1,mat('brick',(.18,.055,.03),.8,bump=1,scale=18),.02)
    ww=w*.24
    for dx in (-w*.26,w*.26): window(dx,-.02,h*.73,ww,1.05,on and random.random()<.8,trim)
    window(-w*.26,-.02,1.45,ww*1.25,1.25,on,trim)
    dm=mat(name+'door',(.09,.025,.02),.35)
    box(w*.25,-.03,1.1,.95,.1,2.2,dm,.02); box(w*.25+.3,-.11,1.05,.07,.07,.07,mat('brass',(.6,.4,.1),.25,1),.02)
    for dz in (.55,1.6): box(w*.25,-.09,dz,.65,.03,.65,dm,.012)
    if porch:
        box(w*.25,-.55,.09,1.9,1.1,.18,mat('conc',(.22,.21,.2),.85,bump=.4,scale=30),.02)
        box(w*.25,-.55,2.5,2.1,1.2,.12,rm,.02)
        for s in (-.9,.9): box(w*.25+s,-1.05,1.3,.09,.09,2.35,trim,.01)
        if on: light('POINT',(w*.25,-.4,2.3),22,(1,.66,.32),shadow_soft_size=.08)
    G[0]=None; return e
def tree(x,y,s):
    bark=mat('bark',(.045,.028,.018),.9,bump=1,scale=25,stretch=(1,1,.2)); leaf=mat('leaf',(.012,.035,.012),.8,bump=1,scale=30,color2=(.035,.075,.025))
    cyl(x,y,1.1*s,.14*s,2.2*s,bark)
    for i in range(7):
        ball(x+random.uniform(-.7,.7)*s,y+random.uniform(-.7,.7)*s,(2.5+random.uniform(-.3,.9))*s,random.uniform(.55,.9)*s,leaf,4,.45*s)
def car(x,y,color):
    pm=mat('car%d'%int(y),color,.18,.75); gm=mat('cglass',(.01,.015,.02),.04,.4); tire=mat('tire',(.008,.008,.008),.8); hub=mat('hub',(.5,.5,.52),.3,1)
    box(x,y,.62,1.8,4.2,.62,pm,.24); 
    mesh('cab',[(x+sx*.85,y+yy,.9) for sx,yy in ((-1,-1.35),(1,-1.35),(1,1.0),(-1,1.0))]+[(x+sx*.72,y+yy,1.46) for sx,yy in ((-1,-.7),(1,-.7),(1,.55),(-1,.55))],
         [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],gm,.06)
    box(x,y-.08,1.47,1.45,1.25,.08,pm,.04)
    for sx in (-.86,.86):
        for sy in (-1.35,1.35):
            cyl(x+sx,y+sy,.36,.36,.24,tire,(0,math.pi/2,0),.06); cyl(x+sx*1.15,y+sy,.36,.2,.04,hub,(0,math.pi/2,0))
    for sx in (-.6,.6): box(x+sx,y-2.1,.7,.34,.05,.13,mat('tail',(.3,.005,.005),.2,emit=(1,.02,.01),strength=.35),.02)
def exterior(on):
    reset(); random.seed(7); world()
    asphalt=mat('asph',(.012,.012,.014),.32,bump=.55,scale=42,color2=(.026,.026,.028))
    grass=mat('grass',(.006,.022,.008),.9,bump=1,scale=70,color2=(.02,.045,.016))
    side=mat('side',(.14,.135,.13),.7,bump=.4,scale=25)
    box(0,40,-.1,7,110,.2,asphalt,0); box(-30,40,-.13,53,110,.2,grass,0); box(30,40,-.13,53,110,.2,grass,0)
    yl=mat('yl',(.6,.42,.02),.6)
    for i in range(24): box(0,i*3-4,.004,.12,1.6,.004,yl,0)
    for s in (-1,1):
        box(s*3.62,40,.04,.22,110,.12,side,.02)
        for i in range(48): box(s*4.6,i*1.55-6,.0,1.5,1.52,.05,side,.015)
    random.seed(11)
    cols=[(.16,.19,.24),(.32,.25,.16),(.22,.07,.05),(.34,.33,.3),(.08,.15,.12),(.27,.2,.2),(.12,.13,.16)]
    roofs=[(.025,.022,.022),(.06,.022,.015),(.02,.028,.04)]
    house(7.4,11.0,math.radians(-58),5.6,6,4.3,(.25,.3,.38),(.03,.025,.025),on,'hero')
    for i,(x,y) in enumerate(((-9.3,8),(-9.6,17),(-9.4,26),(-9.8,35),(9.6,23),(9.3,32),(9.8,41),(-9.5,45),(9.5,51))):
        house(x,y,math.radians(90 if x<0 else -90)+random.uniform(-.08,.08),random.uniform(4.8,6),5.5,random.uniform(3.6,4.6),cols[i%7],roofs[i%3],on,'h%d'%i,porch=i<6)
    for x,y,s in ((-5.9,12.5,1.0),(-6.2,21.5,1.15),(6.3,18,1.1),(6,27.5,.95),(-6,31,1.0),(6.4,37,1.2),(10.8,3.0,1.1),(-6.3,41,1.1)): tree(x,y,s)
    car(2.45,16,(.25,.02,.02)); car(-2.45,24,(.05,.09,.2)); car(2.45,31,(.3,.3,.32))
    fence=mat('fence',(.4,.38,.34),.6)
    for k in range(30):
        box(5.55,-1+k*.22,.45,.04,.11,.9,fence,.008)
    box(5.55,2.2,.62,.05,6.4,.07,fence,.008)
    pole=mat('pole',(.05,.04,.032),.9,bump=.8,scale=20,stretch=(1,1,.1)); wm=mat('wire',(.004,.004,.004),.5)
    for y in (9,25,41,57):
        cyl(-3.95,y,4,.13,8,pole); box(-3.95,y,7.6,1.5,.1,.1,pole,.01)
    for dx in (-.65,0,.65):
        for y in (9,25,41): wire([(-3.95+dx,y,7.68),(-3.95+dx,y+8,7.2),(-3.95+dx,y+16,7.68)],.012,wm)
    lamp=mat('lamph',(.02,.02,.02),.4,.8)
    for x,y in ((4.0,7),(-3.95,17),(4.0,29),(-3.95,39),(4.0,50)):
        s=1 if x>0 else -1
        cyl(x,y,2.6,.07,5.2,lamp); wire([(x,y,5.15),(x-s*.5,y,5.45),(x-s*1.05,y,5.35)],.05,lamp); box(x-s*1.1,y,5.28,.5,.24,.14,lamp,.05)
        box(x-s*1.1,y,5.2,.34,.16,.03,mat('bulb',(1,.7,.35),.3,emit=(1,.66,.3),strength=30) if on else mat('bulboff',(.05,.05,.05),.2),0)
        if on: light('AREA',(x-s*1.1,y,5.12),140,(1,.62,.28),size=.35)
    random.seed(3)
    for i in range(14):
        x=-33+i*5+random.uniform(-1,1); y=random.uniform(68,82); hh=random.uniform(8,22); ww=random.uniform(4,6)
        box(x,y,hh/2,ww,4,hh,mat('tower%d'%(i%3),((.03,.035,.05),(.05,.04,.04),(.025,.03,.045))[i%3],.6),.05)
        for r in range(int(hh/1.3)-1):
            for c in range(3):
                lit=on and random.random()<.45
                box(x+(c-1)*ww*.28,y-2.02,1.5+r*1.3,ww*.17,.05,.7,glass(lit) if lit else mat('glassoff',(.008,.012,.02),.06,.3),0)
    light('SUN',(0,0,20),.55 if not on else .2,(.45,.6,1),(-6,9,8),angle=.03)
    ball(-16,88,38,2.0,mat('moon',(.8,.82,.85),.9,emit=(.75,.82,1),strength=4),4)
    cam=camera((-1.3,-5.5,2.5),(3.7,12,3.3),24)
    bpy.context.view_layer.update()
    h=bpy.data.objects['hero']; win=h.matrix_world@Vector((-5.6*.26,0,1.45)); front=h.matrix_world@Vector((-5.6*.26,-2.3,1.55))
    return cam,win,front

# ---------------- interior helpers ----------------
def room(wallc):
    world(False,.6)
    wall=mat('wall',wallc,.85,bump=.3,scale=60); fl=mat('floor',(.06,.032,.016),.35,color2=(.15,.085,.045),scale=3,stretch=(9,1,1),bump=.1)
    box(0,1.7,1.6,7,.1,3.4,wall,0); box(0,0,-.05,7,3.6,.1,fl,0)
    for i in range(-22,23): box(i*.16,0,.001,.006,3.5,.002,mat('gap',(.01,.006,.004),.8),0)
    box(0,1.63,.07,7,.04,.14,mat('base',(.6,.58,.54),.4),.01)
def nightwindow(x,y,z,w=.8,h=.95):
    night=mat('night',(.004,.008,.02),.05,emit=(.02,.05,.14),strength=1.3); fr=mat('fr',(.6,.58,.54),.4)
    box(x,y,z,w,.02,h,night,0)
    for dx in (-w/2,0,w/2): box(x+dx,y-.02,z,.045,.05,h+.05,fr,.008)
    for dz in (-h/2,0,h/2): box(x,y-.02,z+dz,w+.05,.05,.045,fr,.008)
    box(x,y-.07,z-h/2-.03,w+.18,.13,.04,fr,.008)
    roof=mat('nroof',(.001,.001,.002),1)
    box(x-.13,y-.012,z-h*.36,w*.42,.004,h*.24,roof,0)
    mesh('r',[(x-.13-w*.25,y-.015,z-h*.24),(x-.13+w*.25,y-.015,z-h*.24),(x-.13,y-.015,z-h*.08)],[(0,1,2)],roof)
    cu=mat('curtain',(.1,.13,.19),.95,bump=.5,scale=40)
    for s in (-1,1):
        for k in range(5): cyl(x+s*(w/2+.06+k*.045),y-.1,z-.02,.035,h+.35,cu)
    cyl(x,y-.1,z+h/2+.17,.012,w+.7,mat('rod',(.3,.22,.08),.3,1),(0,math.pi/2,0))
def cabinets(x0,n,upper=True):
    cm=mat('cab',(.33,.37,.36),.4); top=mat('top',(.05,.05,.055),.2,color2=(.12,.12,.12),scale=30); kn=mat('knob',(.55,.55,.57),.25,1)
    for i in range(n):
        x=x0+i*.6
        box(x,1.36,.45,.59,.55,.86,cm,.008); box(x,1.075,.42,.52,.02,.66,cm,.012); box(x,1.06,.72,.16,.025,.022,kn,.008)
        if upper:
            box(x,1.48,2.18,.59,.32,.72,cm,.008); box(x,1.31,2.18,.52,.02,.64,cm,.012); box(x+.18,1.29,1.96,.022,.025,.14,kn,.008)
    box(x0+(n-1)*.3,1.35,.9,n*.6+.04,.6,.045,top,.008)
    tile=mat('tile',(.45,.47,.46),.18)
    for i in range(int(n*.6/.152)):
        for j in range(5): box(x0-.3+.076+i*.152,1.642,1.0+j*.082,.147,.012,.077,tile,.004)
def flashlight(c,target,on):
    black=mat('black',(.012,.012,.014),.38,.6,bump=.06,scale=300); alu=mat('alu',(.45,.45,.47),.3,1)
    c=Vector(c); d=(Vector(target)-c).normalized(); rot=d.to_track_quat('Z','Y').to_euler()
    def along(t,r,h,m): p=c+d*t; return cyl(p.x,p.y,p.z,r,h,m,rot)
    along(-.03,.033,.20,black)
    for k in range(9): along(-.10+k*.014,.036,.006,black)
    along(.10,.048,.075,black); along(.142,.051,.012,alu)
    along(.149,.040,.002,mat('lens_on',(1,1,1),.05,emit=(1,.86,.62),strength=28) if on else mat('lens_off',(.25,.27,.3),.05,.8))
    if on:
        tip=c+d*.17
        light('SPOT',tip,95,(1,.84,.6),tip+d,spot_size=math.radians(46),spot_blend=.55,shadow_soft_size=.02)
        light('POINT',tip,2.5,(1,.82,.55),shadow_soft_size=.04)
        light('AREA',(.4,-.2,2.7),16,(1,.78,.52),(0,.7,.8),size=1.2)
def moonfill(e=1.0):
    light('AREA',(-1.5,.9,2.1),30*e,(.38,.54,1),(.2,.2,.7),size=1.0)
    light('AREA',(-1.2,-2.0,2.4),22*e,(.5,.64,1),(0,.4,.9),size=1.8)
    light('AREA',(2.2,-.6,1.9),9*e,(.55,.68,1),(.3,1.0,1.0),size=1.0)

def table(on):
    reset(); room((.34,.31,.27)); moonfill(1.0 if on else .4); cabinets(.05,4); nightwindow(-.88,1.63,1.68)
    wood=mat('wood',(.08,.036,.013),.3,color2=(.27,.14,.055),bump=.1,scale=5,stretch=(1,9,9))
    box(-.05,-.1,.76,1.55,.9,.055,wood,.014)
    for sx in (-.74,.64):
        for sy in (-.48,.28): box(sx,sy,.37,.07,.07,.74,wood,.01)
    chair=mat('chair',(.05,.022,.01),.35)
    box(-.55,.55,.46,.42,.42,.045,chair); [box(-.55+a,.74,.7,.045,.045,1.0,chair) for a in (-.19,.19)]; [box(-.55,.74,z,.42,.03,.08,chair) for z in (.9,1.12)]
    flashlight((-.2,-.22,.838),(.75,1.25,1.45),on)
    white=mat('white',(.72,.7,.64),.22)
    cyl(-.45,.05,.845,.047,.115,white,bev=.008)
    bpy.ops.mesh.primitive_torus_add(major_radius=.033,minor_radius=.009,location=(-.505,.05,.85),rotation=(math.pi/2,0,0)); reg(bpy.context.object,white,smooth=True)
    box(.3,-.3,.794,.09,.18,.011,mat('black',(.012,.012,.014),.38,.6),.006,rz=.35)
    box(.3,-.3,.801,.078,.162,.001,mat('screen',(0,0,0),.1,emit=(.12,.24,.5),strength=.8),0,rz=.35)
    for i,(x,y) in enumerate(((.02,-.39),(.066,-.405),(.11,-.36))):
        cyl(x,y,.802,.0125,.075,mat('cop',(.75,.33,.12),.25,1),(math.pi/2,0,.5+i*.25)); cyl(x,y,.802,.0129,.032,mat('black',(0,0,0)),(math.pi/2,0,.5+i*.25))
    cyl(.52,.08,.82,.1,.065,mat('bowl',(.1,.18,.3),.2),bev=.02)
    for a in range(4): ball(.52+.045*math.cos(a*1.6),.08+.045*math.sin(a*1.6),.868,.038,mat('fruit',(.6,.16,.015),.4,bump=.3,scale=80))
    cyl(.55,1.6,1.62,.15,.03,white,(math.pi/2,0,0)); box(.55,1.58,1.66,.008,.004,.09,mat('black',(0,0,0)),0); box(.58,1.58,1.62,.065,.004,.008,mat('black',(0,0,0)),0)
    return camera((-.5,-2.1,1.62),(.02,.3,1.08),33,2.2,(-.15,-.22,.85))

def fridge():
    reset(); room((.33,.3,.26)); moonfill(1.15); cabinets(-1.55,3); nightwindow(-1.05,1.63,1.45,.55,.6)
    st=mat('steel',(.55,.56,.58),.27,1,bump=.04,scale=6,stretch=(60,60,1)); alu=mat('alu',(.6,.6,.62),.22,1)
    box(.55,1.28,.98,.95,.66,1.96,st,.03); box(.55,.935,1.4,.93,.03,1.08,st,.018); box(.55,.935,.42,.93,.03,.8,st,.018)
    for z,h in ((1.4,.7),(.58,.32)):
        cyl(.19,.875,z,.018,h,alu); [box(.19,.9,z+s*h*.42,.02,.06,.03,alu,.006) for s in (-1,1)]
    for x,z,w,h,c,a in ((.45,1.62,.19,.24,(.75,.73,.68),.05),(.73,1.45,.17,.13,(.15,.35,.6),-.08),(.5,1.28,.12,.12,(.7,.5,.05),.1),(.78,1.72,.08,.08,(.5,.04,.03),0)):
        box(x,.916,z,w,.006,h,mat('mg%d'%int(z*100),c,.5),.002,ry=a)
    box(1.45,1.45,1.1,.6,.4,2.2,mat('cab',(.33,.37,.36),.4),.01)
    wd=mat('wood',(.1,.05,.02),.35,color2=(.27,.14,.055),scale=5,stretch=(1,9,9))
    box(-1.35,1.3,1.06,.3,.02,.26,wd,.006,rx=-.15)
    for x,h,c in ((-.72,.24,(.1,.2,.12)),(-.55,.17,(.4,.12,.05)),(-.4,.2,(.6,.58,.5))): cyl(x,1.38,.92+h/2,.055,h,mat('jar%d'%int(h*100),c,.15),bev=.02)
    # flashlight beam from the viewer's hand position
    tip=(-.7,-.9,1.5); light('SPOT',tip,110,(1,.84,.6),(.55,.9,1.25),spot_size=math.radians(38),spot_blend=.7,shadow_soft_size=.05)
    return camera((-.35,-2.05,1.45),(.2,1.0,1.14),36,3.5,(.45,.93,1.3))

def outlet(plugged):
    reset(); room((.2,.25,.27)); moonfill(1.0); nightwindow(-1.2,1.63,1.75,.7,.85)
    wd=mat('wood',(.06,.03,.012),.3,color2=(.18,.09,.035),scale=5,stretch=(1,9,9)); blk=mat('black',(.012,.012,.014),.35,.4)
    box(.5,1.38,.38,1.5,.45,.46,wd,.012); [box(.5+s*.68,1.38,.075,.05,.4,.15,blk,.006) for s in (-1,1)]
    for s in (-1,1): box(.5+s*.37,1.15,.38,.7,.015,.36,wd,.01); box(.5+s*.05,1.135,.38,.015,.02,.12,mat('knob',(.55,.55,.57),.25,1),.005)
    box(.5,1.45,1.16,1.3,.05,.75,blk,.012); box(.5,1.42,1.16,1.25,.004,.7,mat('tv',(.004,.005,.007),.06,.5),0); box(.5,1.45,.68,.07,.04,.2,blk); box(.5,1.43,.625,.45,.2,.02,blk,.008)
    sofa=mat('sofa',(.085,.1,.13),.95,bump=.7,scale=90)
    box(-1.25,.75,.28,.75,1.1,.36,sofa,.1); box(-1.55,.75,.62,.24,1.1,.66,sofa,.1); box(-1.25,.2,.5,.75,.2,.4,sofa,.09); box(-1.2,.75,.5,.55,.8,.16,sofa,.07)
    box(-1.35,.8,.7,.14,.4,.34,mat('pillow',(.35,.18,.06),.95,bump=.6,scale=70),.07,ry=-.25)
    cyl(1.5,1.35,.75,.015,1.5,mat('brass',(.5,.34,.09),.3,1)); cyl(1.5,1.35,1.55,.17,.26,mat('shade',(.6,.52,.38),.8))
    plate=mat('plate',(.75,.73,.66),.3); hole=mat('hole',(.005,.005,.005),.5); plug=mat('plug',(.55,.55,.53),.35)
    px,pz=-.42,.62
    box(px,1.63,pz,.17,.02,.27,plate,.008)
    for z in (pz+.062,pz-.062):
        box(px,1.617,z,.11,.006,.095,plate,.02)
        for s in (-.022,.022): box(px+s,1.612,z+.012,.008,.004,.034,hole,0)
        cyl(px,1.612,z-.022,.008,.004,hole,(math.pi/2,0,0))
    cord=mat('cord',(.02,.02,.022),.4)
    if plugged:
        box(px,1.575,pz+.062,.075,.07,.075,cord,.018)
        wire([(px,1.54,pz+.062),(px+.02,1.47,pz-.08),(px+.1,1.45,.08),(px+.3,1.42,.02),(.1,1.55,.05),(.25,1.55,.3)],.011,cord)
    else:
        box(px-.13,1.02,.07,.075,.075,.09,cord,.018,rz=.6,rx=1.57)
        for s in (-.018,.018): box(px-.155+s,.975,.07,.008,.05,.028,mat('prong',(.75,.6,.2),.25,1),0,rz=.6)
        wire([(px-.12,1.06,.07),(px-.02,1.2,.02),(px+.1,1.35,.015),(px+.3,1.42,.02),(.1,1.55,.05),(.25,1.55,.3)],.011,cord)
    tip=(.1,-.6,1.4); light('SPOT',tip,70,(1,.84,.6),(px+.05,1.6,.45),spot_size=math.radians(36),spot_blend=.75,shadow_soft_size=.05)
    return camera((.05,-1.55,1.2),(-.22,1.4,.66),38,3.2,(px,1.6,pz))

def generator():
    reset(); random.seed(5); world()
    grass=mat('grass',(.008,.028,.01),.9,bump=1,scale=70,color2=(.028,.06,.022)); conc=mat('conc',(.24,.23,.21),.85,bump=.5,scale=30)
    box(0,8,-.1,40,40,.2,grass,0)
    for i in range(2600):
        x=random.uniform(-3.5,3.5); y=random.uniform(-2.5,4)
        if abs(x-.45)<.85 and abs(y-.3)<.65: continue
        mesh('g',[(x-.006,y,0),(x+.006,y,0),(x+random.uniform(-.03,.03),y+random.uniform(-.03,.03),random.uniform(.05,.12))],[(0,1,2)],grass)
    house(-3.6,4.6,math.radians(38),5.2,5,3.9,(.25,.3,.38),(.03,.025,.025),False,'back',porch=False)
    house(9.5,17,math.radians(-20),5.6,5,4,(.32,.25,.16),(.02,.028,.04),False,'far',porch=False)
    house(1.0,24,0,5.6,5,4,(.22,.07,.05),(.02,.028,.04),False,'far2',porch=False)
    fm=mat('fence',(.11,.062,.03),.75,bump=.8,scale=15,stretch=(8,8,1))
    for k in range(70): box(-7+k*.21,8.2,.85,.19,.05,1.7,fm,.012)
    for x,y,s in ((4.6,11,1.3),(-1.5,13,1.1),(6.5,7,.9)): tree(x,y,s)
    box(.45,.3,.03,1.5,1.1,.08,conc,.02)
    red=mat('genred',(.42,.02,.012),.28,.2); blk=mat('black',(.014,.014,.016),.4,.5); alu=mat('alu',(.55,.55,.57),.3,1)
    cx,cy=.45,.3
    for sx in (-.48,.48):
        for sy in (-.3,.3): cyl(cx+sx,cy+sy,.43,.022,.64,blk)
    for z in (.13,.74):
        for sy in (-.3,.3): cyl(cx,cy+sy,z,.022,.96,blk,(0,math.pi/2,0))
        for sx in (-.48,.48): cyl(cx+sx,cy,z,.022,.6,blk,(math.pi/2,0,0))
    box(cx,cy,.62,.8,.46,.2,red,.08); cyl(cx-.15,cy,.735,.055,.035,blk)
    box(cx-.14,cy,.34,.42,.4,.34,blk,.05)
    for k in range(7): box(cx-.14,cy-.205,.22+k*.04,.36,.02,.015,alu,.003)
    box(cx+.22,cy-.05,.34,.28,.34,.34,mat('panel',(.04,.04,.045),.5),.02)
    for dx,dz in ((.16,.4),(.28,.4),(.16,.28),(.28,.28)): cyl(cx+dx,cy-.23,dz,.032,.02,alu,(math.pi/2,0,0))
    box(cx+.22,cy-.228,.47,.05,.012,.02,mat('led',(0,.3,0),.3,emit=(.1,1,.25),strength=8),0)
    cyl(cx-.34,cy+.05,.45,.075,.2,alu,(0,math.pi/2,0),.02)
    for sy in (-.34,.34): cyl(cx+.42,cy+sy,.13,.11,.06,blk,(math.pi/2,0,0),.02)
    light('SUN',(0,0,20),.8,(.45,.6,1),(-5,9,11),angle=.03)
    light('AREA',(2.4,-1.6,2.6),90,(.55,.68,1),(.3,.4,.3),size=1.2)
    tip=(-.9,-1.7,1.45); light('SPOT',tip,170,(1,.84,.6),(.45,.3,.4),spot_size=math.radians(40),spot_blend=.8,shadow_soft_size=.06)
    ball(9,45,17,1.1,mat('moon',(.8,.82,.85),.9,emit=(.75,.82,1),strength=4),4)
    return camera((.35,-3.35,1.75),(-.15,1.9,.95),31,4,(.45,0,.45))

# ---------------- render ----------------
def render(path,w,h,spp):
    S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=spp; S.cycles.use_denoising=True; S.cycles.max_bounces=5
    S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.02; S.render.use_persistent_data=True
    S.render.resolution_x,S.render.resolution_y=w,h; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
    S.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print('DONE',path,round(time.time()-t),flush=True)
STILLS={'ext_off':lambda:exterior(False),'ext_on':lambda:exterior(True),'tab_off':lambda:table(False),'tab_on':lambda:table(True),
 'fridge':fridge,'plug_in':lambda:outlet(True),'plug_out':lambda:outlet(False),'gen':generator}
if __name__=='__main__':
    mode=sys.argv[1]; names=sys.argv[2:] or list(STILLS)
    if mode in('draft','final'):
        for n in names:
            STILLS[n](); 
            render(f'/home/claude/real/{mode}_{n}.png',*((270,480,12) if mode=='draft' else (1080,1920,40)))
    elif mode=='dolly':
        cam,win,front=exterior(False); A=Vector((-1.3,-5.5,2.5)); TA=Vector((3.7,12,3.3))
        N=36
        for i in range(N):
            u=i/(N-1); e=u*u*(3-2*u)
            mid=A.lerp(front,e); aim(cam,mid,TA.lerp(win,min(1,e*1.6))); cam.data.lens=24+10*e
            render(f'/home/claude/real/dolly_{i:03d}.png',720,1280,20)
