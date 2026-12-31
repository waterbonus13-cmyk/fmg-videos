import bpy, math, sys, random, time, json
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view as w2c
sys.path.insert(0,'/home/claude/real'); import scenes as K
AS='/home/claude/snow/assets'

def snowmat(name,col,bump=.35,scale=9,rough=.55): return K.mat(name,col,rough,bump=bump,scale=scale)
def ground():
    xs=[-60,-30,-18,-12,-8]+[-5+i*.25 for i in range(49)]+[9,12,16,20,28,40,60]
    ys=[-12+i*.5 for i in range(100)]+[40+i*3 for i in range(30)]
    def hz(x,y):
        n=noise.noise(Vector((x*.45,y*.45,0)))*.14+noise.noise(Vector((x*1.7,y*1.7,3)))*.035
        if -3.6<=x<=1.9:
            z=.012*noise.noise(Vector((x*3,y*3,1)))
            for t in (-1.9,-.3,.5,1.25):
                if abs(x-t)<.14: z-=.03
            return z
        edge=min(1,max(0,(x-1.9)/.9 if x>0 else (-3.6-x)/.9))
        far=max(0,abs(x)-12)*.09
        return edge*(.28+n)+n*edge+far
    V=[(x,y,hz(x,y)) for y in ys for x in xs]; n=len(xs); F=[]; mi=[]
    for j in range(len(ys)-1):
        for i in range(n-1):
            F.append((j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i))
            cx=(xs[i]+xs[i+1])/2
            mi.append(2 if any(abs(cx-t)<.13 for t in (-1.9,-.3,.5,1.25)) else 1 if -3.6<cx<1.9 else 0)
    o=K.mesh('ground',V,F,snowmat('snow',(.72,.76,.84),.5,7))
    o.data.materials.append(K.mat('road',(.45,.49,.58),.45,bump=1,scale=9,color2=(.68,.72,.8))); o.data.materials.append(K.mat('track',(.22,.25,.32),.35,bump=1,scale=14,color2=(.5,.54,.63)))
    for p,m in zip(o.data.polygons,mi): p.material_index=m; p.use_smooth=True
    o['ground']=1; return o
def cone(z0,z1,r0,r1,m,seg=14,jag=0,name='c'):
    V=[];F=[]
    for k,(z,r) in enumerate(((z0,r0),(z1,r1))):
        for i in range(seg):
            a=i/seg*math.tau; rr=r*(1+(jag if i%2 else -jag)); V.append((rr*math.cos(a),rr*math.sin(a),z-(jag*.6 if (i%2 and k==0) else 0)))
    for i in range(seg): F.append((i,(i+1)%seg,seg+(i+1)%seg,seg+i))
    F.append(tuple(range(seg-1,-1,-1))); me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(m); return me
def forest():
    needle=K.mat('needle',(.012,.045,.03),.85,bump=1,scale=40,color2=(.03,.085,.055)); sn=snowmat('tsnow',(.66,.71,.8),.8,14); bark=K.mat('bark',(.05,.03,.02),.9)
    proto=[cone(0,1.0,.16,.13,bark,8,name='trunk')]
    for k in range(6):
        z=.55+k*.62; r=1.35-k*.19
        proto.append(cone(z,z+.95,r,.03,needle,20,.16)); proto.append(cone(z+.34,z+.99,r*.66,.02,sn,20,.2))
        proto.append(cone(z+.16,z+.34,r*.86,r*.66,sn,20,.3))
    def put(x,y,s):
        for me in proto:
            o=bpy.data.objects.new('pine',me); bpy.context.scene.collection.objects.link(o); o.location=(x,y,.1+max(0,abs(x)-12)*.09); o.scale=(s,s,s); o.rotation_euler.z=(x*7+y)%6.28
    r=random.Random(5)
    for y in range(-4,90,3):
        for base in (-8.5,8.0):
            for row in range(3):
                if r.random()<.82: put(base+math.copysign(row*3.2,base)+r.uniform(-1,1),y+r.uniform(-1.4,1.4),r.uniform(.8,1.55))
    for i in range(70): put(r.uniform(-22,22),r.uniform(92,120),r.uniform(1.2,2.2))
def mountains():
    rock=K.mat('mount',(.09,.12,.19),.9,bump=1,scale=.25,color2=(.55,.6,.72))
    r=random.Random(9)
    for x,y,h,w in ((-60,190,55,70),(5,215,75,85),(68,185,48,62),(-120,170,45,70),(130,180,55,75)):
        V=[(0,0,h)]+[(w*math.cos(i/24*math.tau)*r.uniform(.8,1.15),w*math.sin(i/24*math.tau)*.6,0) for i in range(24)]
        F=[(0,1+i,1+(i+1)%24) for i in range(24)]
        o=K.mesh('mt',V,F,rock); o.location=(x,y,-2)
        md=o.modifiers.new('s','SUBSURF'); md.subdivision_type='SIMPLE'; md.levels=md.render_levels=5
        t=bpy.data.textures.new('mtn','CLOUDS'); t.noise_scale=14; d=o.modifiers.new('d','DISPLACE'); d.texture=t; d.strength=9; d.texture_coords='GLOBAL'
def extrude(name,prof,width,m,bev=.09):
    n=len(prof); V=[(-width/2,y,z) for y,z in prof]+[(width/2,y,z) for y,z in prof]
    F=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)]
    o=K.mesh(name,V,F,m); md=o.modifiers.new('b','BEVEL'); md.width=bev; md.segments=4
    for p in o.data.polygons: p.use_smooth=True
    return o
def car(x,y,yaw,night,dome,blocked,flag,lights=True):
    e=bpy.data.objects.new('carroot',None); bpy.context.scene.collection.objects.link(e); e.location=(x,y,0); e.rotation_euler.z=yaw; K.G[0]=e
    paint=K.mat('paint',(.02,.09,.24),.22,.55); blk=K.mat('cblk',(.008,.008,.009),.55); glass=K.mat('cglass',(.015,.025,.04),.04,.35)
    if dome: glass=K.mat('domeglass',(.1,.06,.03),.08,emit=(1,.55,.18),strength=.75)
    sn=snowmat('roofsnow',(.74,.78,.86),.8,14)
    extrude('body',[(-2.3,.42),(-2.34,.82),(-2.05,.99),(-.95,1.1),(2.12,1.14),(2.3,.95),(2.3,.45),(2.0,.34),(-2.0,.34)],1.9,paint,.14)
    extrude('green',[(-.98,1.08),(-.3,1.68),(1.78,1.72),(2.14,1.1)],1.72,glass,.07)
    extrude('roof',[(-.4,1.66),(-.22,1.77),(1.72,1.8),(1.86,1.69)],1.76,paint,.05)
    for s in (-1,1):
        for y0,z0,y1,z1 in ((-.92,1.1,-.3,1.7),(.55,1.1,.55,1.72),(1.55,1.1,1.55,1.72),(2.08,1.12,1.76,1.72)):
            K.wire([(s*.865,y0,z0),(s*.865,y1,z1)],.038,paint).parent=e
        for yy in (-1.45,1.45):
            K.cyl(s*.9,yy,.42,.47,.08,blk,(0,math.pi/2,0),.02)
            K.cyl(s*.93,yy,.38,.39,.26,blk,(0,math.pi/2,0),.08); K.cyl(s*1.07,yy,.38,.23,.03,K.mat('rim',(.5,.52,.55),.25,1),(0,math.pi/2,0),.008)
            for a in range(5): K.box(s*1.09,yy+.1*math.cos(a*1.256),.38+.1*math.sin(a*1.256),.02,.17,.035,blk,.005,rx=a*1.256)
        K.box(s*1.06,-.82,1.16,.2,.1,.13,paint,.04)
        K.box(s*.955,.5,.98,.02,.16,.035,blk,.008)
        K.box(s*.62,-2.33,.76,.42,.05,.14,K.mat('hl',(1,.95,.8),.2,emit=(1,.93,.75),strength=14) if lights else K.mat('hloff',(.6,.65,.7),.1,.8),.03)
        K.box(s*.72,2.31,.92,.3,.04,.2,K.mat('tl',(.35,.01,.01),.2,emit=(1,.03,.02),strength=1.5),.03)
    K.box(0,-2.34,.55,1.2,.04,.26,blk,.02); K.box(0,2.32,.62,.55,.02,.16,K.mat('plate',(.75,.75,.72),.4),.008)
    K.cyl(.55,2.33,.3,.065,.28,K.mat('pipe',(.35,.35,.37),.3,1),(math.pi/2,0,0),.01); K.cyl(.55,2.475,.3,.045,.01,blk,(math.pi/2,0,0),.002)
    for k in range(26):
        rr=random.Random(k); o=K.ball(rr.uniform(-.62,.62),rr.uniform(-.1,1.6),1.79,rr.uniform(.2,.34),sn,4,.18); o.scale.z=.32
    for k in range(14):
        rr=random.Random(50+k); o=K.ball(rr.uniform(-.7,.7),rr.uniform(-1.95,-1.15),1.02+rr.uniform(0,.03),rr.uniform(.14,.26),sn,4,.25); o.scale.z=.28
    K.cyl(-.62,1.55,2.22,.009,.95,blk,bev=.002)
    if flag:
        red=K.mat('flag',(.75,.01,.01),.7,emit=(.7,0,0),strength=.35)
        V=[];F=[]
        for i in range(11):
            u=i/10; V+= [(-.62+u*.5,1.55+.07*math.sin(u*8)*u,2.68-u*.04),(-.62+u*.5,1.55+.07*math.sin(u*8+.8)*u,2.36+u*.12-u*.05)]
        for i in range(10): F.append((2*i,2*i+2,2*i+3,2*i+1))
        K.mesh('flagm',V,F,red)
    if blocked:
        for dx,dy,r,sz in ((.55,2.55,.34,.3),(.2,2.6,.3,.2),(.95,2.5,.3,.22)):
            o=K.ball(dx,dy,.2,r,sn,5,.12); o.scale.z=sz/r
    for dx,dy,r,sz in ((1.0,-1.9,.75,.34),(.35,-2.55,.6,.22),(1.15,-.6,.5,.2)):
        o=K.ball(dx,dy,.18,r,sn,5,.2); o.scale.z=sz/r
    if lights:
        for s in (-1,1): K.light('SPOT',(s*.62,-2.42,.76),130,(1,.9,.7),(s*.8,-9,.1),spot_size=math.radians(55),spot_blend=.6,shadow_soft_size=.08)
    if dome: K.light('POINT',(0,.6,2.05),35,(1,.65,.3),shadow_soft_size=.3)
    K.G[0]=None; return e
def plow(x,y,lit=True):
    e=bpy.data.objects.new('plowroot',None); bpy.context.scene.collection.objects.link(e); e.location=(x,y,0); K.G[0]=e
    org=K.mat('orange',(.85,.25,.01),.35,.2); blk=K.mat('cblk',(.008,.008,.009),.55); glass=K.mat('pglass',(.02,.04,.06),.05,.4)
    K.box(0,.4,1.65,2.3,1.7,1.5,org,.2); K.box(0,-.47,1.95,2.0,.06,.7,glass,.02); K.box(0,-.49,1.95,.07,.06,.74,org,.01)
    K.box(0,-1.05,1.15,2.0,1.1,.75,org,.2); K.box(0,2.4,1.7,2.4,2.2,1.3,org,.08); K.box(0,1.2,.75,2.1,4.6,.25,blk,.03)
    for s in (-1,1):
        for yy in (-1.0,1.9,3.0): K.cyl(s*1.05,yy,.55,.55,.4,blk,(0,math.pi/2,0),.1)
        K.box(s*.7,-1.63,1.2,.3,.05,.18,K.mat('phl',(1,.95,.8),.2,emit=(1,.93,.75),strength=18),.03)
        K.light('SPOT',(s*.7,-1.75,1.25),260,(1,.92,.75),(s,-12,0),spot_size=math.radians(50),spot_blend=.6,shadow_soft_size=.1)
    blade=K.box(-.1,-2.15,.6,3.1,.14,.85,K.mat('blade',(.7,.2,.01),.3,.5),.05); blade.rotation_euler=(math.radians(-10),0,math.radians(14))
    K.box(0,.4,2.46,1.5,.25,.1,blk,.02)
    for s in (-.55,0,.55):
        K.box(s,.4,2.6,.22,.2,.17,K.mat('amber',(1,.45,0),.2,emit=(1,.4,0),strength=30),.06)
    K.light('POINT',(0,.4,3.0),220,(1,.45,.03),shadow_soft_size=.2)
    K.G[0]=None; return e
def sky(night):
    W=bpy.data.worlds.new('w'); bpy.context.scene.world=W; W.use_nodes=True; nt=W.node_tree; bg=nt.nodes['Background']
    tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.5; nz.inputs['Detail'].default_value=10
    mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,3.5); nt.links.new(tc.outputs['Generated'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],nz.inputs['Vector'])
    ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.5; nt.links.new(nz.outputs['Fac'],ad.inputs[0]); nt.links.new(sep.outputs['Z'],ad.inputs[2])
    r=nt.nodes.new('ShaderNodeValToRGB'); E=r.color_ramp.elements
    if night: E[0].position=.22; E[0].color=(.17,.23,.38,1); E[1].position=.75; E[1].color=(.02,.035,.09,1)
    else: E[0].position=.22; E[0].color=(.62,.66,.74,1); E[1].position=.75; E[1].color=(.11,.19,.36,1)
    mid=r.color_ramp.elements.new(.42); mid.color=(.09,.13,.25,1) if night else (.27,.35,.52,1)
    nt.links.new(ad.outputs[0],r.inputs['Fac']); nt.links.new(r.outputs['Color'],bg.inputs['Color'])
    if night:
        K.light('SUN',(0,0,30),1.3,(.45,.6,1),(-8,6,12),angle=.05)
    else:
        K.light('SUN',(0,0,30),2.0,(1,.86,.7),(-12,-4,22),angle=.08)
def build(night=False,dome=False,blocked=True,flag=False,lights=True,plowy=None):
    K.reset(); sky(night); ground(); forest(); mountains()
    car(2.75,10.6,math.radians(-9),night,dome,blocked,flag,lights)
    if plowy is not None: plow(-1.4,plowy)
CAMS={'A':((-.7,.6,1.55),(1.25,9.0,1.15),40),'B':((-.55,5.2,1.55),(1.7,9.6,1.1),40),'E':((-.9,3.9,1.35),(2.55,9.6,1.05),50),
 'C':((2.2,16.9,1.4),(3.6,12.7,.62),42),'D':((-2.6,8.6,1.8),(2.4,11.6,1.6),44),'P':((.3,-.6,1.9),(.2,11,1.5),36)}
def cam(name):
    loc,t,lens=CAMS[name]; return K.camera(loc,t,lens)
def settings(spp,w=1080,h=1920):
    S=bpy.context.scene; S.render.engine='CYCLES'; C=S.cycles; C.samples=spp; C.use_denoising=True; C.max_bounces=4; C.use_adaptive_sampling=True; C.adaptive_threshold=.03
    S.render.use_persistent_data=True; S.render.resolution_x,S.render.resolution_y=w,h; S.render.fps=30
    S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.image_settings.file_format='PNG'
def shoot(path):
    S=bpy.context.scene; S.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print('DONE',path.split('/')[-1],round(time.time()-t),flush=True)
# ---------- character
def load_man(acts):
    before=set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=AS+'/man.fbx')
    new=set(bpy.data.objects)-before
    arm=[o for o in new if o.type=='ARMATURE'][0]
    root=bpy.data.objects.new('manroot',None); bpy.context.scene.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent=root
    import glob,os
    for img in bpy.data.images:
        f=AS+'/tex/'+os.path.basename(img.filepath.replace('\\','/'))
        if os.path.exists(f): img.filepath=f; img.reload()
    for m in bpy.data.materials:
        if m.name.startswith('m009'):
            b=m.node_tree.nodes.get('Principled BSDF')
            if b:
                b.inputs['Roughness'].default_value=.6
                for l in list(b.inputs['Specular IOR Level'].links): m.node_tree.links.remove(l)
                b.inputs['Specular IOR Level'].default_value=.3
                for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
    if arm.animation_data: arm.animation_data_clear()
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    A={}
    for n in acts:
        ob=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f'{AS}/anim/{n}.fbx')
        imp=set(bpy.data.objects)-ob; a=[o for o in imp if o.type=='ARMATURE'][0]
        act=a.animation_data.action
        for o in imp:
            if o!=a: bpy.data.objects.remove(o)
        a.parent=root; a.hide_render=True; A[n]=(a,act)
    return root,arm,A
FACE=('Eye','Mouth','Brow','Cheek','Lip','lip','Jaw','Nose','Tongue','Masseter','Caninus')
def retarget(arm,src):
    for pb in arm.pose.bones:
        nm=pb.name.replace('Bip01 ','')
        if any(f in nm for f in FACE) or nm not in [x.name.replace('Bip01 ','') for x in src.pose.bones]: continue
        for c in list(pb.constraints): pb.constraints.remove(c)
        sb=[x for x in src.pose.bones if x.name.replace('Bip01 ','')==nm][0]
        kinds=['COPY_ROTATION']+(['COPY_LOCATION'] if nm in('Pelvis','Bip01') else [])
        for k in kinds:
            c=pb.constraints.new(k); c.target=src; c.subtarget=sb.name
def pose(root,arm,clip,f,pos,heading,walk):
    src,act=clip
    n=int(act.frame_range[1]-act.frame_range[0]); cyc=f//n if walk else 0
    if not arm.pose.bones[1].constraints or arm.pose.bones[1].constraints[0].target!=src: retarget(arm,src)
    bpy.context.scene.frame_set(int(act.frame_range[0])+(f%n))
    h=math.radians(heading); step=1.214*cyc
    root.location=(pos[0]+math.sin(h)*step, pos[1]-math.cos(h)*step, pos[2]); root.rotation_euler.z=h
    bpy.context.view_layer.update()
    if bpy.context.scene.get('phone'): phone(arm)
def phone(arm):
    o=bpy.data.objects.get('phone')
    if not o:
        o=K.box(0,0,0,.075,.014,.152,K.mat('pbody',(.01,.01,.012),.3),.006); o.name='phone'
        sc=K.box(0,0,0,.064,.002,.136,K.mat('pscreen',(.1,.2,.35),.2,emit=(.45,.65,1),strength=2.2),.001); sc.name='pscreen'; sc.parent=o; sc.location=(0,.0085,0)
    M=arm.matrix_world; P=lambda n:M@arm.pose.bones['Bip01 '+n].head
    p=(P('R Finger0')+P('R Finger11'))/2; head=P('Head')+Vector((0,0,.06))
    d=(head-p).normalized(); o.location=p+d*.03; o.rotation_euler=d.to_track_quat('Y','Z').to_euler(); bpy.context.view_layer.update()
def bbox(camo,arm,pad=.09):
    S=bpy.context.scene; us=[];vs=[]
    for pb in arm.pose.bones:
        if 'Footsteps' in pb.name: continue
        p=arm.matrix_world@pb.head
        for dx,dz in ((-.3,0),(.3,0),(0,.28),(0,-.12),(.55,-.05)):
            c=w2c(S,camo,p+Vector((dx,0,dz))); us.append(c.x); vs.append(c.y)
    R=S.render; R.use_border=True; R.use_crop_to_border=False
    R.border_min_x=max(0,min(us)-pad); R.border_max_x=min(1,max(us)+pad); R.border_min_y=max(0,min(vs)-pad*.2); R.border_max_y=min(1,max(vs))
    # head position in picture pixels, for breath
    hp=[pb for pb in arm.pose.bones if pb.name.endswith('Head')]
    if hp:
        c=w2c(S,camo,arm.matrix_world@hp[0].head); return (c.x,1-c.y)
    return (0,0)
def holdout_static(keep):
    for o in bpy.data.objects:
        if o.type in('MESH','CURVE') and o not in keep:
            o.is_shadow_catcher=True
    bpy.context.scene.render.film_transparent=True
BG={'A':('A',{}),'B':('B',{}),'E':('E',{}),'Cb':('C',{}),'Cc':('C',{'blocked':False}),'D':('D',{'blocked':False,'flag':True}),
 'Nn':('A',{'night':True,'lights':False,'blocked':False}),
 'An':('A',{'night':True,'lights':False,'blocked':False,'flag':True}),'En':('E',{'night':True,'dome':True,'lights':False,'blocked':False,'flag':True}),
 'Pn':('P',{'night':True,'dome':True,'lights':False,'blocked':False,'flag':True}),'H':('P',{'night':True,'dome':True,'lights':False,'blocked':False,'flag':True,'plowy':16.5})}
if __name__=='__main__':
    mode=sys.argv[1]
    if mode in('draft','bg'):
        for n in (sys.argv[2:] or ['A','B','E','Cb','Cc','D','Nn','En','Pn','H']):
            c,kw=BG[n]; build(**kw); cam(c); settings(10 if mode=='draft' else 30,*((270,480) if mode=='draft' else (1080,1920)))
            shoot(f'/home/claude/snow/{mode}_{n}.png')
    else:   # layers: timeline.json -> character / plow frames
        T=json.load(open('/home/claude/snow/timeline.json'))
        for L in T['layers']:
            if len(sys.argv)>2 and L['name'] not in sys.argv[2:]: continue
            c,kw=BG[L['bg']]; kw=dict(kw)
            if L['name']=='plow': kw['plowy']=16.5
            build(**kw); camo=cam(c); settings(10 if mode=='layers' else 6,*((810,1440) if mode=='layers' else (270,480)))
            meta={}
            if L['name']=='plow':
                holdout_static(set(bpy.data.objects['plowroot'].children))
                shoot('/home/claude/snow/L_plow_000.png')
                S_=bpy.context.scene
                pts={k:(lambda c_:(c_.x,1-c_.y))(w2c(S_,camo,Vector(p))) for k,p in (('vp',(-1.4,3000,1.9)),('hl',(-2.1,14.87,1.2)),('hr',(-.7,14.87,1.2)),('beacon',(-1.4,16.9,2.6)))}
                json.dump(pts,open('/home/claude/snow/plow.json','w')); continue
            root,arm,A=load_man(sorted({s[0] for s in L['seq']}))
            if L['name']=='call': bpy.context.scene['phone']=1; phone(arm)
            keep=set(o for o in bpy.data.objects if o.type=='MESH' and (o.name in('phone','pscreen') or (o.parent and (o.parent==arm or o.parent==root or o.parent.parent==root))))
            holdout_static(keep)
            i=0
            for act,nf,pos,head,walk,f0 in L['seq']:
                for k in range(nf):
                    if mode=='test' and i>0: break
                    pose(root,arm,A[act],f0+k*2,pos,head,walk); meta[i]=bbox(camo,arm,.05)
                    fp=f"/home/claude/snow/L_{L['name']}_{i:03d}.png"
                    slow=L['name'] in('white','call')
                    if mode=='layers':
                        S_=bpy.context.scene; S_.cycles.samples=8
                        if slow: S_.render.resolution_x,S_.render.resolution_y=720,1280
                    if mode=='test' or not (__import__('os').path.exists(fp) or (slow and i%2 and i<nf-1)): shoot(fp)
                    i+=1
            json.dump(meta,open(f"/home/claude/snow/head_{L['name']}.json",'w'))
