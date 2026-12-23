"""Jamsil, 2010 – 2017. All construction sets are built from an empty scene, in metres."""
import bpy,random,os,time,json,math,gzip
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
from math import sin,cos,tau,pi,sqrt,atan2
import numpy as np
remote='INDEX' in globals()
if not remote:
    BASE=Path(__file__).resolve().parent
    OUTPUT_DIR=BASE/'work';INPUT_DIR=BASE/'plates'
    PARAMS=json.loads(os.getenv('PLAN','{}'));INDEX=0
if remote:
    import tempfile,zipfile
    archive=next(INPUT_DIR.glob("*jamsil.zip"))
    INPUT_DIR=Path(tempfile.mkdtemp())
    with zipfile.ZipFile(archive) as bundle:bundle.extractall(INPUT_DIR)
P=PARAMS
parts=P.get('parts',1)
ix=INDEX+P.get('offset',0)
shot,part=divmod(ix,parts)
if 'shots' in P:
    shot=P['shots'][shot];ix=shot*parts+part
titles=['Pit','Excavator','Transit','Raft','Mat','First floors','Climber','Rigging','River','Curtain','One hundred','Lift','Top out','Lantern','Skin','Completion','Seoul','Fireworks']
start=time.time();random.seed(118+shot);rand=random.random
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.name=titles[shot]
N=s.frame_end=[96,120,96,120,72,96,96,120,168,96,144,96,120,96,96,144,120,144][shot]
s.render.engine='CYCLES';s.render.fps=24;s.render.resolution_percentage=100
s.render.resolution_x=W=P.get('width',704);s.render.resolution_y=W*9//16
s.cycles.samples=P.get('samples',6);s.cycles.adaptive_min_samples=min(s.cycles.samples,12);s.cycles.adaptive_threshold=.016
s.cycles.max_bounces=7;s.cycles.transmission_bounces=6;s.cycles.glossy_bounces=3;s.cycles.sample_clamp_indirect=4;s.cycles.use_denoising=True
# Adaptive sampling and path depths are set per shot, before OptiX device selection.
high=shot in [3,9,14]
if P.get('master'):
    s.cycles.samples=384 if high else 256
    s.cycles.adaptive_min_samples=36 if high else 24
    s.cycles.adaptive_threshold=.0095 if high else .012
    s.cycles.use_adaptive_sampling=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_prefilter='ACCURATE'
    s.render.use_persistent_data=True
s.cycles.max_bounces=16 if high else 12
s.cycles.transmission_bounces=12 if high else 9
s.cycles.glossy_bounces=7 if high else 5
s.cycles.diffuse_bounces=4
s.cycles.transparent_max_bounces=12
s.cycles.sample_clamp_indirect=9
s.cycles.caustics_reflective=False;s.cycles.caustics_refractive=False
if shot in [1,2,7,9]:s.render.use_motion_blur=True;s.render.motion_blur_shutter=.34
s.view_settings.look='AgX - Medium High Contrast'
s.render.film_transparent=False
def key(o,k,f,v):
    setattr(o,k,v);o.keyframe_insert(data_path=k,frame=f)
def obj(name,data=None,parent=None):
    o=bpy.data.objects.new(name,data);s.collection.objects.link(o);o.parent=parent;return o
def rig(name,p=(0,0,0),par=None,ang=0):
    o=obj(name,None,par);o.location=p;o.rotation_euler.z=ang;return o
def move(o,a,b,t=1,u=N):
    key(o,'location',t,a);key(o,'location',u,b)
def rot(o,k,a,b,t=1,u=N):
    for frame,angle in [(t,a),(u,b)]:
        o.rotation_euler[k]=angle;o.keyframe_insert(data_path='rotation_euler',index=k,frame=frame)
def at(o,a,b=None):
    if a>1:key(o,'hide_render',a-1,True);key(o,'hide_render',a,False)
    if b and b<N:key(o,'hide_render',b,False);key(o,'hide_render',b+1,True)
def load(name):
    return bpy.data.images.load(str(INPUT_DIR/name),check_existing=True)
def shade(name,c,metal=0,rough=.66,pattern=None,repeat=3,grain=0,transmit=0,glow=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    tr=m.node_tree;n=tr.nodes;lk=tr.links.new
    bs=n.get('Principled BSDF');p=bs.inputs
    m.diffuse_color=(*c,1)
    for k,x in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough),('Transmission Weight',transmit),('IOR',1.51),('Emission Color',(*c,1)),('Emission Strength',glow)]:p[k].default_value=x
    if transmit:
        p['Coat Weight'].default_value=.19
        p['Coat Roughness'].default_value=.041
        # Preserve daylight contribution behind sealed panels with a transmission shadow path.
        ray=n.new('ShaderNodeLightPath');transparent=n.new('ShaderNodeBsdfTransparent')
        transparent.inputs[0].default_value=(.67,.765,.81,1)
        mx=n.new('ShaderNodeMixShader')
        lk(ray.outputs['Is Shadow Ray'],mx.inputs[0]);lk(bs.outputs[0],mx.inputs[1]);lk(transparent.outputs[0],mx.inputs[2]);lk(mx.outputs[0],n['Material Output'].inputs[0])
    if pattern or grain:
        tex=n.new('ShaderNodeTexCoord')
        scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=1/repeat
        lk(tex.outputs['Object'],scale.inputs[0])
        if pattern:
            src=n.new('ShaderNodeTexImage');src.image=load(pattern+'.jpg');src.projection='BOX';src.projection_blend=.2
        else:
            src=n.new('ShaderNodeTexNoise');src.inputs['Scale'].default_value=3;src.inputs['Detail'].default_value=5
        lk(scale.outputs[0],src.inputs[0])
        co=n.new('ShaderNodeMixRGB');co.blend_type='MULTIPLY';co.inputs[0].default_value=.95 if pattern else .43;co.inputs[1].default_value=(*c,1);lk(src.outputs[0],co.inputs[2]);lk(co.outputs[0],p[0])
        if grain:
            b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.38;b.inputs['Distance'].default_value=grain
            lk(src.outputs[0],b.inputs['Height']);lk(b.outputs[0],p['Normal'])
    return m
def plate(photo,gain):
    m=bpy.data.materials.new(photo);m.use_nodes=True;tr=m.node_tree;node=tr.nodes.new
    pic=node('ShaderNodeTexImage');pic.image=load(photo+'.jpg')
    glow=node('ShaderNodeEmission');glow.inputs[1].default_value=gain
    tr.links.new(pic.outputs[0],glow.inputs[0]);tr.links.new(glow.outputs[0],tr.nodes['Material Output'].inputs[0])
    return m,glow
sky=s.world=bpy.data.worlds.new('October');sky.use_nodes=True
tree=sky.node_tree;env=tree.nodes.new('ShaderNodeTexEnvironment');env.image=load('kloppenheim_06_puresky_2k.hdr')
bg=tree.nodes['Background'];tree.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.47
sun=bpy.data.lights.new('Late afternoon','SUN');sun.energy=3.75;sun.angle=.064;sun.color=(1,.82,.62)
orb=obj('Sun',sun);orb.rotation_euler=V((.77,.46,-.65)).to_track_quat('-Z','Y').to_euler()
camera=bpy.data.cameras.new('Full frame');s.camera=cam=obj('Flight',camera);camera.clip_end=18000;camera.clip_start=.045;camera.sensor_width=36
cam.rotation_mode='QUATERNION'
def shoot(a,b,c,d,lens=42,last=None,aperture=8):
    camera.dof.use_dof=True;camera.dof.aperture_fstop=aperture;camera.dof.aperture_blades=9
    for f in list(range(1,N,9))+[N]:
        t=(f-1)/(N-1);u=.67*t+.33*(3*t*t-2*t**3)
        pos=V(a).lerp(V(b),u);aim=V(c).lerp(V(d),u)
        key(cam,'location',f,pos);key(cam,'rotation_quaternion',f,(aim-pos).to_track_quat('-Z','Y'))
        key(camera,'lens',f,lens+((last or lens)-lens)*u);key(camera.dof,'focus_distance',f,(aim-pos).length)
def backdrop(name,center,horiz,vert,w,h,strength=1,reflect=False):
    # Physically separated reflection cards off the camera axis.
    m,e=plate(name,strength)
    v=[V(center)+V(horiz)*(x*w/2)+V(vert)*(y*h/2) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    data=bpy.data.meshes.new(name);data.from_pydata(v,[],[(0,1,2,3)]);data.materials.append(m);uv=data.uv_layers.new()
    for i,p in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=p
    o=obj(name,data);o.visible_shadow=o.visible_diffuse=o.visible_volume_scatter=False;o.visible_camera=not reflect
    o.visible_glossy=reflect;o.visible_transmission=not reflect
    return e
def horizon(name='north',height=0,offset=.24,gain=1.23,angle=0,span=1.22):
    # Camera projection, with overscan and a slow pan as the lens changes bearing.
    w=12500
    shift={5:180,6:80,11:445,13:475}.get(shot,0)
    m=backdrop(name,(0,0,-3200),(1,0,0),(0,1,0),w,w,gain)
    o=s.collection.objects[-1];o.parent=cam
    tr=m.id_data
    pic=next(a for a in tr.nodes if a.type=='TEX_IMAGE')
    uv=tr.nodes.new('ShaderNodeTexCoord');sc=tr.nodes.new('ShaderNodeVectorMath');sc.operation='MULTIPLY';sc.inputs[1].default_value=(.91,.815 if shot in (8,10,12,15,16) else .6825,1)
    ofs=tr.nodes.new('ShaderNodeVectorMath');ofs.operation='ADD'
    rx={6:.032,11:-.036,13:.042}.get(shot,0)
    y={6:.036,11:.02,13:.06,5:.074}.get(shot,.006 if shot in (8,10,12,15,16) else .222)
    for f,t in [(1,-1),(N,1)]:key(ofs.inputs[1],'default_value',f,(.045+rx*t,y,0))
    tr.links.new(uv.outputs['Window'],sc.inputs[0]);tr.links.new(sc.outputs[0],ofs.inputs[0]);tr.links.new(ofs.outputs[0],pic.inputs[0])
    return m
def mirror(height):
    for i,photo in enumerate(['north','east','northeast','south']):
        a=i*pi/2
        backdrop(photo,(cos(a)*2900,sin(a)*2900,height+320),(-sin(a),cos(a),0),(0,0,1),6020,4515,3.85,True)
pool={}
def mesh(m,points,polys):
    v,f=pool.setdefault(m,([],[]));k=len(v);v.extend(points);f.extend(tuple(k+i for i in face) for face in polys)
def finish(name,parent=None,b=.0,frm=1,until=None,smooth=False):
    out=[]
    for m,(v,f) in pool.items():
        data=bpy.data.meshes.new(name);data.from_pydata(v,[],f);data.materials.append(m);data.update()
        o=obj(name+' / '+m.name,data,parent)
        if b:
            mod=o.modifiers.new('Fillet','BEVEL');mod.width=b;mod.segments=2
        if smooth:data.polygons.foreach_set('use_smooth',[True]*len(f))
        at(o,frm,until);out.append(o)
    pool.clear()
    return out
def loft(m,a,b,cap=True):
    k=len(a)
    faces=[(i,(i+1)%k,(i+1)%k+k,k+i) for i in range(k)]
    if cap:faces.extend([tuple(reversed(range(k))),tuple(range(k,k*2))])
    mesh(m,[*a,*b],faces)
def block(m,x,y,z,w,d,h,ang=0):
    co=cos(ang);si=sin(ang)
    xy=[(x+u*w*co-v*d*si,y+v*d*co+u*w*si) for u,v in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    loft(m,[(a,b,z-h*.5) for a,b in xy],[(a,b,z+h*.5) for a,b in xy])
def rod(m,a,b,r,n=8,r2=None):
    a,b=V(a),V(b);v=(b-a).normalized();u=v.orthogonal().normalized();w=v.cross(u)
    pp=[u*cos(i*tau/n)+w*sin(i*tau/n) for i in range(n)]
    loft(m,[a+k*r for k in pp],[b+k*(r if r2==None else r2) for k in pp])
def line(m,points,r,n=8):
    for a,b in zip(points,points[1:]):rod(m,a,b,r,n)
def pillar(m,x,y,z,r,h,n=12):rod(m,(x,y,z-h/2),(x,y,z+h/2),r,n)
def strut(m,a,b,w,d=None):
    a,b=V(a),V(b);v=(b-a).normalized();u=v.cross(V((0,0,1)))
    if u.length<.001:u=V((0,1,0))
    u.normalize();p=v.cross(u)
    offsets=[u*k*w+p*l*(d or w) for k,l in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    loft(m,[a+t for t in offsets],[b+t for t in offsets])
def ball(m,center,r,n=12):
    for j in range(6):
        def row(k):
            a=pi*(k/6-.5);return [(center[0]+r[0]*cos(i*tau/n)*cos(a),center[1]+r[1]*sin(i*tau/n)*cos(a),center[2]+r[2]*sin(a)) for i in range(n)]
        loft(m,row(j),row(j+1),False)
def ibeam(m,a,b,h):
    for k in [-1,1]:
        v=V((0,0,k*h*.47));strut(m,V(a)+v,V(b)+v,h*.48,h*.06)
    strut(m,a,b,h*.036,h*.90)
con=shade('Poured wall',(.87,.88,.88),0,.84,'precast_concrete_wall_Diffuse',4.8,.029)
deck=shade('Slab',(.83,.83,.82),0,.85,'gravel_concrete_02_diff',6,.036)
rust=shade('Mill scale',(.48,.44,.42),.36,.56,'rusty_metal_04_diff',2,.008)
red=shade('Red oxide',(.39,.067,.038),.2,.52,grain=.006)
ochre=shade('Safety yellow',(.96,.55,.036),.08,.54,grain=.005)
orange=shade('Traffic orange',(.89,.128,.012),0,.53,grain=.003)
blue=shade('Safety blue',(.028,.148,.46),.15,.57,grain=.003)
green=shade('Safety mesh',(.012,.217,.143),0,.76,grain=.008)
black=shade('Rubber',(.018,.022,.025),.08,.71,grain=.004)
char=shade('Steel',(.096,.122,.14),.47,.53,grain=.004)
silver=shade('Galvanized',(.54,.596,.61),.59,.33,grain=.002)
paint=shade('White paint',(.85,.84,.77),.08,.42,grain=.003)
window=shade('Cab glass',(.18,.35,.4),.14,.082,transmit=.69)
glasses=[shade('Low-e glass %d'%i,(.59+i*.033,.77+i*.018,.85+i*.011),(.085 if shot in [9,14] else .26),.009+i*.002,transmit=.99) for i in range(4)]
back=shade('Shadow',(.019,.035,.046),.03,.68)
spandrel=shade('Frit',(.146,.222,.281),.21,.23)
signal=shade('Beacon',(1,.09,.015),.1,.23,glow=4)

def crane(x,y,low,high,theta,end,reach=52,dz=0,frame1=1,frame2=N):
    base=rig('Mast carriage',(x,y,high));move(base,(x,y,high),(x,y,high+dz),frame1,frame2)
    def corner(i,h):return ((1 if i%4 in (0,1) else -1)*1.125,(1 if i%4 in (1,2) else -1)*1.125,h)
    for i in range(4):
        for j in range(math.ceil((high-low)/3.2)):
            h=-j*3.2
            strut(ochre,corner(i,h),corner(i,h-3.2),.18)
            strut(ochre,corner(i,h),corner(i+1,h),.129)
            strut(ochre,corner(i,h),corner(i+1,h-3.2),.097)
        for h in [-3.08,-2.44]:
            strut(red,corner(i,h),corner(i+1,h),.22)
    for h in range(-6,int(low-high),-15):
        block(silver,0,0,h,2.28,2.32,.12)
        for sign in (-1,1):strut(char,(0,sign,h),(-x*.54,-y*.54+sign,h+.7),.24)
    pillar(char,0,0,.35,1.62,.59,32)
    finish('Tower crane • lattice',base)
    turntable=rig('Counter jib',(0,0,.9),base)
    rot(turntable,2,theta,end)
    block(ochre,-3.9,0,.35,13,3.03,1.24)
    for i in range(6):block(con,-10+i*.736,0,-.67,.684,3.12,3.63)
    for i in [-1,1]:
        block(blue,1.16,i*1.78,1.37,2.24,1.31,2.39)
        block(window,1.57,i*1.8,1.67,1.56,1.43,1.46)
        block(paint,1.1,i*1.8,2.57,2.54,1.48,.143)
        for j in range(16):
            block(ochre,j*.72-9,i*1.52,1.51,.051,.051,1.18)
        for h in [1.49,2.04]:block(ochre,-3.6,i*1.52,h,10.89,.066,.064)
        strut(red,(-6,i,1),(-2.71,0,9.77),.25)
        strut(ochre,(1,i,1),(-2.71,0,9.77),.25)
    ball(signal,(-2.71,0,9.8),(.17,)*3)
    for j in range(18):
        def p(t,k):return (1+t*reach/18,k*.95,1.33+t*.089+(1.81 if k==0 else 0))
        m=red if j%6>2 else paint
        for k in [-1,0,1]:
            strut(m,p(j,k),p(j+1,k),.137)
            if k:
                strut(m,p(j,k),p(j+1,0),.089)
                strut(m,p(j,k),p(j,0),.065)
        strut(m,p(j,-1),p(j,1),.092)
    for i in [10,17]:rod(black,(-2.71,0,9.77),p(i,0),.055)
    ball(signal,p(18,0),(.14,)*3)
    finish('Jib and counterweights',turntable)
    hoist=rig('Trolley',(reach*.68,0,0),turntable);move(hoist,(reach*.69,0,0),(reach*.39,0,0))
    block(ochre,0,0,1.3,1.82,2.21,.88)
    for k in [-.31,.31]:rod(black,(k,0,1),(k,0,-18),.047)
    block(red,0,0,-18,.89,.57,1.37)
    rod(black,(0,0,-18),(0,0,-19.76),.088)
    finish('Block and tackle',hoist)
    for child in (base,turntable,hoist):
        for o in child.children:
            if o.type=='MESH':at(o,frame1,frame2)
def Z(i):
    return (i*4.8 if i<=16 else 76.8+(i-16)*4.55 if i<=19 else 90.45+(i-19)*3.99 if i<=100 else 413.64+(i-100)*4.369)
def width(z):
    u=z/555
    return 38-13.55*u-12.5*u*u
def face(z,i,n=96,recess=0):
    a=tau*i/n
    # Rounded square to oval, split down the centre of the two primary elevations.
    r=width(z)-recess
    k=2/(5.3-3.15*(z/555))
    co,si=cos(a),sin(a)
    norm=(abs(co)**(2/k)+abs(si)**(2/k))**(-.5*k)
    cut=max(0,1-abs(co)*12)*(.96+max(0,(z-454)/17))
    return V((r*co*norm,si*(r*norm-cut),z))
def head(i,n=96):
    return 555-5*abs(sin(i*tau/n))**3-37*max(0,1-abs(cos(i*tau/n))*2)**1.35
def facade(minz,maxz,n=96):
    for i in range(n):
        if minz>head(i,n) or minz>head(i+1,n):continue
        a=face(minz,i,n);b=face(minz,i+1,n);c=face(min(maxz,head(i+1,n)),i+1,n);d=face(min(maxz,head(i,n)),i,n)
        m=glasses[(i//3+int(rand()*3))%4]
        # Closed glass lights, finite thickness and independent frame profiles.
        v=(b-a).cross(d-a).normalized()
        loft(m,[p-v*.024 for p in (a,b,c,d)],[p+v*.005 for p in (a,b,c,d)])
        strut(silver,a,d,.197,.239)
        strut(silver,(a+b)*.5,(c+d)*.5,.086,.132)
        if minz<517:
            strut(spandrel,a-v*.18,b-v*.18,.27,.918)
            strut(silver,a-v*.06,b-v*.06,.124,.129)
            strut(char,a,b,.101,.096)
        if i%n in [n//4-1,n//4+1,3*n//4-1,3*n//4+1]:strut(paint,a,d,.36,.32)
def diag():
    for j in range(9):
        h=434.5+j*13.34
        for i in range(16):
            for k in [-1,1]:
                if shot==13 and i==13 and j==6 and k==1:continue
                if h>head(i,16) or h+13.34>head(i+k,16)+.7:continue
                a=face(h,i,16,.84);b=face(h+13.34,i+k,16,.84)
                rod(paint,a,b,.472,12);rod(silver,a,a.lerp(b,.054),.513,12)
                if k==1:rod(char,a,face(h,i+1,16,.84),.28)
    for i in range(96):
        a=face(head(i),i);b=face(head(i+1),i+1)
        strut(paint,a,b,.41)
def screen(height,i0,i1,start,stop):
    o=rig('Climbing windbreak')
    move(o,(0,0,0),(0,0,Z(i1)-height),start,stop)
    for i in range(56):
        a=face(height,i,56,-.75);b=face(height,i+1,56,-.75)
        t=(a+b)/2;v=b-a;angle=atan2(v.y,v.x)
        block(ochre,t.x,t.y,height-10,v.length*.975,.156,17.4,angle)
        for h in (1.4,3.5,7.7,12.1,16.4,18.8):
            block(blue if h<4 else char,t.x,t.y,height-h,v.length,.191,.18,angle)
        block(green,t.x,t.y,height-.4,v.length,.141,1.77,angle)
        pillar(char,a.x,a.y,height-9,.092,20.31)
    finish('Yellow Xclimb screens',o,frm=start,until=stop)
def sliding_core(level,z1,t,u):
    o=rig('Core travelling forms')
    move(o,(0,0,level),(0,0,z1),t,u)
    for q in range(4):
        angle=q*pi/2
        for j in range(7):
            x=14*cos(angle)-(j-3)*4*sin(angle);y=14*sin(angle)+(j-3)*4*cos(angle)
            block(ochre,x,y,-3,1.47,3.91,9.57,angle)
            for dy in [-1,0,1]:
                for h in [-6,-4,-2,0]:
                    block(char,x+cos(angle)*.765-dy*1.21*sin(angle),y+sin(angle)*.765+dy*1.21*cos(angle),h,.091,.15,.096,angle)
            for h in [-6.8,-4.8,-2.8,-.8,1.2]:block(red,x+cos(angle)*.751,y+sin(angle)*.751,h,.071,3.93,.055,angle)
            for k in [-1,1]:
                block(char,x+cos(angle)*.81-sin(angle)*1.7*k,y+sin(angle)*.81+cos(angle)*1.7*k,-3,.2,.185,9.81,angle)
            block(silver,x,y,1.7,2.45,4,.24,angle)
            for k in [-1,0,1]:pillar(rust,x+k*sin(angle),y-k*cos(angle),2.76,.046,2.57)
        for j in range(14):
            x=15.45*cos(angle)-(j-6.5)*2.2*sin(angle);y=15.45*sin(angle)+(j-6.5)*2.2*cos(angle)
            block(char,x,y,-2,.093,.11,10.7,angle)
            for h in [-7.8,-6.7,-4.6,-1.7,1.7,2.3,2.86]:
                block(ochre if h>1 else silver,x,y,h,.132,2.21,.086,angle)
            if j%4==0:
                block(blue,x+.19*cos(angle),y+.19*sin(angle),-3.6,.19,.68,2.59,angle)
                for k in [-1,1]:
                    pillar(silver,x+.4*cos(angle)-.26*k*sin(angle),y+.4*sin(angle)+.26*k*cos(angle),-3.6,.082,4.18)
                    pillar(char,x+.4*cos(angle)-.26*k*sin(angle),y+.4*sin(angle)+.26*k*cos(angle),-4.6,.128,2.19)
            for h in range(4):
                pillar(rust,x*.78+sin(angle)*h*.26,y*.78-cos(angle)*h*.26,1.66,.025,3.46+rand())
        for k in [-1,1]:
            for i in range(23):
                block(rust,k*6.8,-8.2+i*.7,1.15,.1,.083,2.41)
            block(con,k*6.8,0,.31,.5,17,1.01)
            for i in range(2):
                block(blue,k*3,4+i*2,.81,3.42,1.43,1.72)
        for i in range(3):
            block(silver,9-i,-6,1.14,.49,7,1.61)
    finish('Travelling forms',o,frm=t,until=u)
def top_time(h,lo,hi,ending):
    if h<=lo:return 1
    if h>hi:return N+1
    return max(2,round(1+(ending-1)*(h-lo)/(hi-lo)))
def tower(lo,hi,stop,detail=False):
    a,b,c=lo;A,B,C=hi
    for i in range(1,A+1):
        z=Z(i);prev=Z(i-1);h=z-prev;mid=(z+prev)*.5
        t=top_time(i,a,A,stop)
        corew=min(25.3,width(z)*1.28)
        block(con,0,0,mid,corew,corew,h-.012)
        for k in [-1,1]:
            for j in [-2,-1,0,1,2]:
                block(back,j*corew*.158,k*corew*.5,mid,1.28,.082,h*.61)
        if i>=a-6:
            for k in range(-11,12):
                for zt in [-1,1]:
                    rod(char,(k, -corew/2-.02,mid+zt),(k,-corew/2+.02,mid+zt),.057)
            for sign in [-1,1]:
                for j in [-2,-1,0,1,2]:block(back,corew*.5*sign,j*corew*.16,mid,.08,1.46,h*.64)
            block(char,0,-corew/2,z,corew,.054,.032)
        finish('Core %03d'%i,frm=t)
        if i<=B:
            t=top_time(i,b,B,stop)
            for j in (2,6,10,14,18,22,26,30):
                p=face(mid,j,32,2.78)
                block(con,p.x,p.y,mid,2.88,2.88,h)
            if i>c:
                for j in range(32):
                    p=face(z,j,32,.59);q=face(z,j+1,32,.59)
                    strut(red,p,q,.48,.88)
                    strut(red,p,V((p.x*.31,p.y*.31,z)),.35,.6)
                    strut(red,p,face(prev,j,32,.59),.39)
                    if 39<=i<=44 or 72<=i<=76 or 104<=i<=107:strut(red,p,face(prev,j+1,32,.59),.38)
            loft(deck,[face(z-.442,j,48,.51) for j in range(48)],[face(z-.13,j,48,.51) for j in range(48)])
            if i>=b and i>4 and i<B+1 and shot in (5,6,8,10,11,12):
                for k in range(72):
                    p=face(z,k,72,.5)
                    q=face(z,k+1,72,.5)
                    rod(ochre,p,p+V((0,0,1.49)),.048)
                    for ht in (.56,1.35):rod(ochre,p+V((0,0,ht)),q+V((0,0,ht)),.032)
                for k in range(156):
                    x=rand()*(width(z)-3)*2-width(z)+3;y=random.choice([-1,1])*(14+rand()*max(0,width(z)-17))
                    if abs(x)>width(z)*.7 or width(z)<17:continue
                    length=rand()*2+2
                    if k%2==0:
                        for l in range(5):
                            block(rust if k%3 else char,x+l*.136,y,z+.29,.121,length,.31)
                    else:
                        for l in range(6):block(silver,x,y,z+.216+l*.066,.82,length,.052)
            finish('Floor %03d'%i,frm=t)
        if i<=C:
            t=top_time(i,c,C,stop)
            facade(prev,z)
            finish('Clear skin %03d'%i,frm=t)
    if A>=108:
        diag()
        finish('Crown steel',frm=top_time(111,a,A,stop))
    if C==123:
        for j in range(10):facade(Z(123)+4.12*j,Z(123)+4.12*(j+1))
        finish('Glazed fins',frm=stop)
    if b>5 and (c<b and shot!=13):screen(Z(b),b,B,1,stop)
    if A<123 or a!=A:
        sliding_core(Z(a),Z(A),1,stop)
        for k in [-1,1]:crane(k*16.4,k*5.8,Z(a)-23,Z(a)+26,1.13*k,k*3.78,50,Z(A)-Z(a),1,stop)
        for k in [-1,1]:
            x=k*(width(Z(b))+.64)
            for j in range(1,B+1):
                z=Z(j);h=z-Z(j-1)
                x=k*(width(z)+.99)
                block(red,x,-3,z-h/2,1.33,3.6,h)
                for y in [-4,-2]:block(char,x+k*.81,y,z-h/2,.23,.19,h)
                finish('Hoist tower',frm=top_time(j,b,B,stop),until=stop)

def locality():
    random.seed(201105)
    earth=shade('Compacted fill',(.68,.59,.49),0,.93,'aerial_mud_1_diff',35,.09)
    road=shade('Asphalt',(.097,.103,.11),0,.94,grain=.08)
    foliage=[shade('Leaves '+str(j),c) for j,c in enumerate([(.088,.14,.046),(.13,.17,.075),(.247,.231,.069),(.09,.119,.052)])]
    grass=shade('Park turf',(.064,.074,.038),0,.914,'aerial_mud_1_diff',50,.06)
    block(grass,0,0,-1.2,2300,1500 if shot==5 else 720,1.98)
    block(road,0,0,-.58,2100,272,1)
    block(road,0,0,-.612,284,672,1)
    for side in [-1,1]:
        block(road,side*455,0,-.533,32,770,.99)
        block(road,0,side*292,-.51,2100,34,.99)
    homes=shade('Local apartment facades',(.92,.76,.62),0,.82,'daechi-balconies',28,.04)
    for side in [-1,1]:
        for band in range(-2,3):
            for j in range(10):
                x=side*(218+90*j+rand()*18)
                y=band*102+rand()*24
                if abs(abs(y)-113)<21 or 425<abs(x)<478:continue
                h=random.choice([18,24,36,42,51,63]) if j>1 else random.choice([21,39,48,51])
                w=random.choice([34,53,62]);d=21
                block(deck,x,y,-.15,w+19,d+23,.32)
                block(homes,x,y,h/2,w,d,h)
                for k in range(0,h,3):
                    block(spandrel,x,y-10.68,k+1.56,w,.48,1.97)
                    block(deck,x,y,k,w+.3,d+.44,.27)
                for k in range(0,w,4):block(con,x-w/2+k,y-10.94,h/2,.71,.55,h)
                for k in range(0,h,3):
                    block(back,x,y-10.99,k+1.61,w-.66,.066,1.12)
                    for side2 in [-1,1]:
                        block(spandrel,x+side2*w*.5,y,k+1.39,.18,d-.21,1.84)
                for k in range(0,w,12):block(con,x-w/2+k,y-11.1,h/2,1.8,.54,h)
                for k in range(0,d,3):block(con,x,y-d/2+k,h/2,w+.7,.61,h)
                block(deck,x,y,h,w+.8,d+.8,.73)
                for k in [-1,1]:block(con,x+k*w*.26,y,h+2,7,9,4)
    for j in range(950):
        x=rand()*2100-1050;y=rand()*496-111
        if abs(x)<151 and y<144:continue
        if abs(abs(y)-115)<21:continue
        h=6+rand()*14
        ball(random.choice(foliage),(x,y,h*.52),(h*.53,h*.52,h*.73),6)
    finish('Jamsil streets beyond the fence')

    block(deck,0,0,-.12,272,213,.27)
    block(earth,0,0,.023,242,189,.049)
    for q in (-1,1):
        for j in range(-27,28):
            for line_y in [113,117,125,129]:
                block(paint,8*j,q*line_y,-.062,3,.13,.022)
        for i in range(48):
            x=i*5-117.5
            if not -37<x<-17:
                block(paint,x,q*94,1.51,4.96,.2,3)
                block(blue,x,q*94,.6,4.96,.23,.6)
        for i in range(37):block(paint,q*120,5*i-90,1.51,.22,4.99,3)
        finish("Fixed ground")
        for i in range(14):
            x=-189+i*27+rand()*13
            y=q*random.choice([111,115,119,123,127])
            block(random.choice([paint,char,black,blue,silver]),0,0,.55,4.51,1.92,1.12)
            block(window,0,0,1.26,2.87,1.74,.67)
            block(paint,0,0,1.64,2.21,1.61,.12)
            car=rig('Passing traffic');finish('Traffic',car)
            dx=45*q*(1 if abs(y)>121 else -1)
            move(car,(x+dx*(shot==16),y,0),(x+dx*(1+(shot==16)),y,0))
    for i in range(610):
        x=rand()*464-232;y=random.choice([-1,1])*(137+rand()*44)
        if i%3==0:x=random.choice([-1,1])*(142+rand()*80);y=rand()*274-137
        h=5+rand()*12
        rod(char,(x,y,-.5),(x,y,h),.36,5)
        ball(random.choice(foliage),(x,y,h*.72),(h*.46,h*.39,h*.5),6)
    for k in (-1,1):
        block(road,k*51,0,.057,12,160,.024)
        block(road,0,k*49,.058,119,10,.025)
        for j in range(29):
            block(paint,k*44.5,j*3-42,.557,.56,2.72,1)
            block(orange,k*44.5,j*3-42,.84,.62,2.78,.34)
    if shot in (5,8,10,12):
        for q in (-1,1):
            for i in range(10):
                x=q*(64+5.3*i)
                for j in range(2 if q<0 else 3):
                    y=59+8*j
                    block(random.choice([blue,paint,green]),x,y,1.51,3.2,6.4,2.96)
                    block(silver,x,y,3.02,3.36,6.53,.16)
                    block(back,x,y-3.23,1.86,2,.06,.91)
            for j in range(9):
                for k in range(8):
                    x=q*(64+5.62*k);y=-73+13*j
                    if rand()<.4:continue
                    if j in [1,5,7]:
                        block(random.choice([blue,green,silver]),x,y,1.04,4,9,2)
                        for u in range(6):block(char,x,y+u*1.5-3.85,2.06,4.1,.062,.077)
                    else:
                        for u in range(7):
                            h=.41+rand()*.66
                            block(random.choice([rust,red,deck]),x+u*.5-1.5,y,h/2,.37,7.4+rand()*3,h)
            for j in range(4):
                for u in range(4):
                    x=q*(3+u*5);y=64+j*6
                    pillar(char,x,y,1.11,1.81,2.17)
                    pillar(rust,x,y,2.22,1.62,.09)
            for j in range(4):
                block(ochre,q*51,j*25-40,1.38,2.71,3,2.64)
                block(window,q*51,j*25-41.51,1.87,2.3,.19,.89)
                block(silver,q*51,j*25-34,1.32,2.81,8.1,2.57)
        for i in range(25):
            block(deck,22+i*.79,-72,.64,.66,14,1.13)
    else:
        for q in [-1,1]:
            for k in range(5):
                block(deck,q*(64+k*11),0,.114,10.95,152,.115)
            for i in range(56):
                x=q*(62+random.randrange(5)*11);y=rand()*146-73
                pillar(earth,x,y,.23,3.16,.33)
                rod(char,(x,y,0),(x,y,4.1),.2)
                ball(random.choice(foliage),(x,y,5.1),(3,3,3.9),7)
        for j in range(-7,8):
            block(deck,5*j,-70,.132,4.96,28,.16)
    finish('Work yard and ring road')
    if shot!=5:
        # The photographic distance takes over behind the arterial, never through the site.
        for base in (road,grass,homes,con,deck,spandrel,char,back,*foliage):
            nt=base.node_tree;make=nt.nodes.new;link=nt.links.new
            xyz=make('ShaderNodeSeparateXYZ')
            link(make('ShaderNodeNewGeometry').outputs['Position'],xyz.inputs[0])
            fade=make('ShaderNodeMapRange');fade.inputs[1].default_value=141;fade.inputs[2].default_value=335
            link(xyz.outputs['Y'],fade.inputs[0])
            mix=make('ShaderNodeMixShader');link(fade.outputs[0],mix.inputs[0])
            link(nt.nodes['Principled BSDF'].outputs[0],mix.inputs[1]);link(make('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2])
            link(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
def day_cycle(tempo):
    for j in range(tempo+1):
        f=round(1+(N-1)*j/tempo)
        key(orb,'rotation_euler',f,V((sin(j*1.13),.24+cos(j*1.13),-.44-.62*abs(sin(j*.91)))).to_track_quat('-Z','Y').to_euler())
        key(sun,'energy',f,[2.34,4.15,1.66,3.2][j%4])
        key(sun,'color',f,[(1,.85,.68),(1,.92,.86),(1,.68,.45),(1,.84,.67)][j%4])
        key(s.view_settings,'exposure',f,[-.28,.1,-.09,.21][j%4])
if shot in [5,8,10,12,15,16]:
    mirror(342)
    sun.energy=4.58;bg.inputs[1].default_value=.61
    locality()
    if shot==5:
        tower((4,1,0),(21,17,3),N)
        horizon('east',0,.20,1.52,0,1.87)
        shoot((42,-135,243),(42,-135,243),(0,0,41),(0,0,41),37,37,11)
        day_cycle(5)
    elif shot in (8,10,12):
        first,last={8:((22,17,3),(70,63,48)),10:((70,63,48),(100,93,81)),12:((101,93,81),(123,120,102))}[shot]
        tower(first,last,N)
        horizon('north',100,.22,1.34,0,1.38)
        day_cycle(8)
    elif shot==15:
        tower((123,120,102),(123,123,123),99)
        horizon('north',100,.22,1.34,0,1.38)
    else:
        tower((123,123,123),(123,123,123),1)
        horizon('north',100,.22,1.34,0,1.38)
    if shot!=5:
        shoot((84,-738,428),(84,-738,428),(0,0,262),(0,0,262),22.6,22.6,11)
    if shot in [15,16]:
        for f,u in [(1,0),(N,1)]:
            v=(shot-15+u)*.5
            key(sun,'color',f,(1,.84-.37*v,.69-.5*v))
            key(sun,'energy',f,4.4-2*v)
            key(orb,'rotation_euler',f,V((.77,.46,-.65+.46*v)).to_track_quat('-Z','Y').to_euler())
if shot in [6,11,13]:
    mirror(370)
    if shot==6:
        tower((21,17,3),(22,17,3),N)
        shoot((24,-67,108),(6,-48,96),(0,0,85),(0,-10,91),45,45,8)
        horizon('east',35,.124,1.55,.21,1.24)
    if shot==11:
        tower((100,93,81),(101,93,81),N)
        horizon('north',90,.15,1.39,.28,1.5)
        shoot((18,-73,473),(68,-104,476),(0,0,409),(0,0,410),39,35,10)
    if shot==13:
        tower((123,123,105),(123,123,106),N)
        lift=rig('Crown closure')
        # Outer diagonal from the near face, rigged from a balancing sling.
        a=face(514.54,13,16,.84);b=face(527.88,14,16,.84)
        rod(paint,a,b,.44,28)
        for v,w in [(a,b),(b,a)]:
            rod(silver,v,v.lerp(w,.048),.498,24)
            rod(char,v,v.lerp(w,.009),.514,24)
        hub=(a+b)*.5+V((0,0,14))
        for k in [.22,.77]:
            q=a.lerp(b,k)
            rod(black,q,hub,.024)
            rod(ochre,q,q.lerp(b,.037),.477,16)
        block(ochre,*hub,.6,.55,1.37)
        for k in [-1,1]:rod(black,hub+V((k*.183,0,0)),hub+V((k*.183,0,45)),.032)
        finish('Suspended splice',lift)
        move(lift,(1,-3,16),(.0,.0,.0),1,88)
        crane(-14,5,473,553,-.87,-.83,42,0)
        horizon('north',420,.16,1.13,.31,1.48)
        shoot((79,-128,557),(17,-145,537),(0,0,506),(0,0,525),34,39,10)
if shot in [0,1,2,3,4,6,7,9,11,13,14]:
    uniform=shade('Overalls',(.129,.232,.42),0,.8,'denim_fabric_03_diff',.52,.002)
    skin=shade('Skin',(.493,.251,.14),0,.55,grain=.0004)
    yellow=shade('Hi-vis',(1,.81,.043),0,.52,grain=.001)
    reflect=shade('Scotchlite',(.86,.88,.82),.16,.31)
    gloves=shade('Work gloves',(.62,.55,.421),0,.7,grain=.002)
    with gzip.open(INPUT_DIR/'worker_body_hm08.json.gz') as f:hm=json.load(f)
def worker(x,y,z,angle=0,task='guide',coat=None,cap=None,lean=.12,seed=0):
    finish('Equipment')
    coat=coat or orange;cap=cap or paint
    root=rig('Worker',(x,y,z),ang=angle)
    torso=rig('Hip hinge',(0,0,.914),root)
    for i,a in enumerate([lean,lean+.079,lean-.025,lean+.035]):
        key(torso,'rotation_euler',1+i*(N-1)/3,(a,.037*sin(seed+i*2),.029*cos(i+seed)))
    # The HM08 face and neck use their original scale and head proportions.
    v=hm['vertices']
    ids=[i for i,p in enumerate(v) if p[2]>1.46 and abs(p[0])<.114]
    remap={a:i for i,a in enumerate(ids)}
    mesh(skin,[(v[i][0],v[i][1],v[i][2]-.914) for i in ids],[tuple(remap[i] for i in f) for f in hm['faces'] if all(i in remap for i in f)])
    ball(black,(0,.011,.706),(.094,.085,.096))
    block(blue,0,.107,.78,.11,.026,.026)
    ball(cap,(0,-.033,.794),(.121,.138,.095),22)
    ball(cap,(0,-.053,.766),(.133,.181,.013),24)
    for k in [-1,1]:
        line(cap,[(k*.039,-.154,.806),(k*.039,-.076,.883),(k*.039,.014,.881),(k*.039,.083,.819)],.009)
        line(black,[(k*.085,-.042,.769),(k*.083,-.046,.67),(k*.034,-.109,.616)],.008)
        ball(char,(k*.044,-.14,.715),(.056,.015,.024))
    finish('Face • chinstrap • hard hat',torso,smooth=True)
    # Fitted work jacket with pleats at the waist.
    def row(h,w,d):
        return [(w*cos(i*tau/24),d*sin(i*tau/24)-.021,h) for i in range(24)]
    profile=[(-.081,.17,.136),(.01,.173,.126),(.058,.179,.141),(.089,.166,.129),(.123,.174,.132),(.222,.167,.128),(.34,.195,.139),(.482,.225,.106),(.522,.178,.09),(.558,.067,.076)]
    for a,b in zip(profile,profile[1:]):loft(coat if a[0]>.01 else uniform,row(*a),row(*b),False)
    for a in [.15,.283]:
        loft(reflect,row(a,.191,.146),row(a+.034,.192,.146),False)
    for k in [-1,1]:
        for sign in [-1,1]:
            strut(reflect,(k*.105,sign*.117-.022,.31),(k*.156,sign*.089-.019,.508),.041,.015)
        strut(char,(k*.131,.096,.484),(-k*.079,.122,.08),.044,.013)
        block(char,k*.168,-.016,.015,.091,.15,.179)
        block(silver,k*.16,-.099,.017,.05,.027,.034)
        for t in range(4):block(black,k*.146,.095,.109+t*.024,.021,.021,.013)
        block(char,k*.156,.061,.513,.057,.047,.019)
        block(black,k*.174,-.022,.069,.104,.164,.029)
    ball(silver,(0,.145,.255),(.027,.018,.029))
    rod(black,(0,-.016,-.012),(0,-.016,.04),.174,22)
    finish('Harness and jacket',torso)
    ball(uniform,(0,0,.866),(.183,.138,.134))
    finish('Coveralls',root,smooth=True)
    for k in [-1,1]:
        ankle=(.199*k,-.021*k,.142);knee=(k*.166,-.073-k*.031,.497)
        rod(uniform,(k*.087,.017,.922),knee,.112,16,.084)
        ball(uniform,knee,(.091,.095,.091))
        rod(uniform,knee,ankle,.087,14,.073)
        ball(black,(ankle[0],ankle[1]-.048,.094),(.084,.157,.093))
        block(black,ankle[0],ankle[1]-.058,.024,.166,.279,.046)
        for j in range(5):block(char,ankle[0],ankle[1]-.064+j*.023,.16,.103,.01,.009)
        for j in range(3):pillar(uniform,ankle[0]-k*.003*j,ankle[1]-.005*j,.167+j*.036,.078+j*.003,.039)
        block(uniform,k*.25,-.013,.711,.057,.122,.197)
    finish('Trousers, pockets, safety boots',root,.006)
    for k in (-1,1):
        upper=rig('Shoulder',(.196*k,-.019,.465),torso)
        fore=rig('Elbow',(0,0,-.289),upper)
        hand=rig('Wrist',(0,0,-.269),fore)
        for j in range(7):
            u=j/6;t=1+(N-1)*u
            if task=='guide' and k>0:
                bend=-1.78-.34*sin(4*pi*u+seed);elbow=-.62-.42*cos(4*pi*u)
            elif task=='hose':
                bend=-.39+.072*sin(tau*u);elbow=-.59+.08*cos(tau*u)
            elif task=='reach':
                bend=-1.09-.096*sin(tau*u+seed);elbow=-.53+.092*cos(tau*u)
            else:bend=-.146+.16*sin(u*pi*3+seed);elbow=-.346
            key(upper,'rotation_euler',t,(bend,-k*(.184 if task=='guide' else .055),0))
            key(fore,'rotation_euler',t,(elbow,k*(.34 if task=='hose' else .097),0))
        ball(uniform,(0,0,0),(.084,.089,.086))
        rod(uniform,(0,0,0),(0,0,-.29),.084,16,.069)
        pillar(reflect,0,0,-.103,.084,.041)
        ball(uniform,(0,0,-.276),(.077,.077,.078))
        finish('Sleeve',upper,smooth=True)
        rod(uniform,(0,0,0),(0,0,-.26),.073,16,.044)
        for j in range(4):pillar(uniform,0,0,-.046*j-.041,.071-.005*j,.031)
        pillar(gloves,0,0,-.251,.051,.051)
        finish('Cuffs',fore)
        ball(gloves,(0,0,-.054),(.049,.039,.079))
        for j in range(4):line(gloves,[(-.032+j*.021,0,-.071),(-.032+j*.021,-.009,-.135),(-.032+j*.021,-.031,-.149)],.011)
        rod(gloves,(-k*.033,0,-.038),(-k*.054,-.044,-.094),.017)
        finish('Gloves',hand,smooth=True)
    return root
if shot in [6,11]:
    for i in range(3):
        w=worker(i*2.49-1.1,-16.83,Z(17 if shot==6 else 93)+.054,i*.76+2.1,coat=yellow if i==1 else orange,task='guide' if i==1 else 'idle',seed=i)

def railing(y,z,length):
    for k in range(int(length/1.5)+1):
        x=-length/2+k*1.5
        pillar(ochre,x,y,z+.586,.028,1.2)
        block(char,x,y,z+.078,.126,.147,.149)
    for h in [.54,1.15]:rod(ochre,(-length/2,y,z+h),(length/2,y,z+h),.027)
    block(red,0,y,z+.092,length,.054,.184)
if shot in (7,9,14):
    mirror(0)
    horizon('north' if shot!=9 else 'east',0,.23,1.24)
    # actual separate panes with a cavity, backpan, mullion caps, silicone, sill flashing, brackets
    def unit(width=1.53,height=4.04):
        w=width;h=height
        for sign in [-1,1]:
            x=sign*(w*.5-.041)
            block(silver,x,0,0,.078,.172,h)
            block(black,x,-.091,0,.082,.018,h)
            block(silver,x,-.109,0,.057,.028,h)
            block(silver,0,0,sign*(h*.5-.046),w-.14,.182,.091)
            block(black,0,-.091,sign*(h*.5-.064),w-.07,.012,.044)
            block(silver,x,.113,-h/2+.176,.093,.156,.149)
            for j in [-1,1]:rod(char,(x,.147,-h/2+.164+j*.042),(x,.213,-h/2+.164+j*.042),.016,6)
        block(glasses[int(rand()*4)],0,-.074,0,w-.145,.012,h-.124)
        block(glasses[1],0,-.036,0,w-.144,.01,h-.124)
        block(spandrel,0,.043,-h/2+.484,w-.153,.068,.87)
        block(silver,0,-.015,-h/2+.925,w-.14,.17,.062)
        block(silver,0,-.098,-h/2+.08,w,.128,.026)
    if shot==7:
        block(deck,0,-3.68,-.143,33,7.42,.284)
        for j in range(32):
            ibeam(red,(-12,j*.78+.23,-.439),(12,j*.78+.23,-.439),.75)
            for k in range(-5,6):
                rod(rust,(-11,j*.78+k*.07+.3,-.025),(11,j*.78+k*.07+.3,-.025),.014)
        for k in [-1,1]:
            x=k*4.24
            block(red,x,.9,1,.71,.818,7.95)
            for p in [-1,1]:block(red,x+p*.31,.89,1,.128,1.08,7.95)
            block(red,k*3.61,.89,.54,.667,.79,.093)
            for j in range(4):strut(red,(k*3.87,.62+j*.18,.087),(k*3.34,.62+j*.18,.496),.064,.107)
            for j in range(7):rod(silver,(x,.432,j*.088+.437),(x,.51,j*.088+.437),.036,6)
        railing(.041,0,6)
        for i in range(14):
            block(char,3.17+i*.13,-2.1,.069,.116,3.84,.128)
        finish('Bay 35',b=.004)
        beam=rig('Lift')
        ibeam(red,(-3.824,0,.404),(3.824,0,.404),.808)
        for k in [-1,1]:
            block(char,k*3.572,-.037,.417,.47,.039,.647)
            for i in range(2):
                for j in range(5):rod(silver,(k*(3.49+i*.166),-.085,j*.114+.184),(k*(3.49+i*.166),.065,j*.114+.184),.034,6)
            for side in [-1,1]:
                line(black,[(k*2.41,0,-.017),(k*2.41,side*.226,-.013),(k*2.41,side*.233,.846),(0,0,6.41)],.021,10)
        finish('Slings and splice plates',beam,.003)
        move(beam,(0,.95,3.38),(0,.95,.588),1,106)
        worker(-1.58,-.57,0,3.23,coat=orange,lean=.066)
        worker(2.43,-.49,0,2.81,coat=yellow,cap=ochre,seed=2)
        for x in [-1.58,2.43]:
            line(black,[(x,-.64,1.16),(x+.16,-.74,.82),(x+.19,-.84,.391),(x+.137,-1.27,.062),(x+.06,-1.81,.064)],.013)
            block(silver,x,-1.81,.041,.192,.19,.08)
        for i in range(6):
            block(blue,5.2-i*.101,-2.11,.093,.084,3.12,.148)
            rod(char,(-7.86,.64+i*.118,.13),(-4.53,.64+i*.118,.13),.057)
        for k in range(46):
            x=rand()*12-6;y=-rand()*2.46-1
            block(rust,x,y,.013,.071,.042,.026,rand()*3)
        for k in range(19):
            rod(rust,(-11,k*.16+1.54,.083),(11,k*.16+1.54,.083),.015)
            for j in range(-3,4):rod(rust,(k*.16+j*3.05,1.21,.118),(k*.16+j*3.05,19,.118),.014)
        for k in [-1,1]:
            block(con,k*6.71,7.71,1.75,1.53,1.64,5.76)
            ibeam(red,(k*6.72,7.72,3.78),(k*6.72,.71,3.78),.66)
        finish('Deck prep')
        shoot((-4.42,-6.61,2.19),(-2.1,-5.11,1.89),(-.61,.14,2.26),(-.43,.04,1.19),34,36,5)
    if shot==9:
        block(deck,0,-2.97,-.168,27,6,.334)
        for x in [-5.32,4.63]:
            block(con,x,-.31,1.58,.61,.63,5.67)
        finish('Edge and columns')
        for k in [-1,1]:
            for j in range(3):
                p=rig('Closed glazing',(k*(1.77+1.55*j),.392,1.42));unit();finish('Anchor',p,.002)
        for k in [-1,1]:
            x=k*1.09
            block(ochre,x,.15,.55,.063,.064,1.12)
            block(silver,x,0,.09,.17,.39,.162)
        finish('Slab edge')
        o=rig('Unit');unit(1.99)
        for k in [-1,1]:
            rod(black,(k*.826,0,1.94),(0,0,4.9),.013)
            for h in [-.88,.31]:
                rod(black,(k*.58,-.083,h),(k*.58,-.16,h),.128,24)
                block(orange,k*.58,-.207,h,.041,.097,.304)
            block(orange,k*.58,-.171,-.247,.066,.059,1.31)
        finish('Vacuum lifter',o,.0016);move(o,(0,.684,3.3),(0,.39,1.42),1,85)
        worker(-.814,-.315,0,pi+.22,task='reach',lean=.21)
        worker(.914,-.339,0,pi-.32,task='reach',coat=yellow,cap=ochre,lean=.22)
        for x in [-.814,.914]:
            line(black,[(x,-.31,1.17),(x+.19,-.51,.726),(x+.08,-.92,.052),(x+.02,-1.87,.061)],.013)
            block(silver,x,-1.87,.057,.198,.175,.09)
        for j in range(20):rod(rust,(2.91,-2.64+j*.069,.025),(5.24,-2.64+j*.069,.025),.023)
        finish('Anchors')
        shoot((2.34,-4.6,1.22),(-1.9,-4.4,1.8),(0,.2,1.57),(0,.14,1.14),33,39,7)
    if shot==14:
        for i in range(-16,17):
            for j in range(-3,4):
                o=rig('Curtain wall',(i*1.531,.026*i*i,j*4.05),ang=.035*i)
                unit();finish('IGU',o,.001)
        for j in range(-3,4):
            block(deck,0,6,j*4.05-1.58,35,10,.31)
            for i in range(-3,4):block(con,i*5,4,j*4.05,1.3,1.28,4.1)
        finish('Office interior')
        for j in range(-2,3):
            for k in range(-7,8):
                block(paint,k*1.43,3.4,j*4.05+1.92,.029,6.12,.084)
                block(silver,k*1.43,1.92,j*4.05-.624,1.27,.1,.026)
                block(char,k*1.43,1.82,j*4.05-.261,.63,.19,.378)
                block(char,k*1.43,1.85,j*4.05-.578,.054,.11,.32)
        finish('Fit out')
        shoot((9.71,-4.59,2.06),(-2.71,-6.36,1.02),(3.21,.18,.11),(-2.99,.15,-.46),36,34,13)


def truck(x,y,z,route,ang=0,tip=False,tone=None):
    finish('Yard')
    o=rig('Lorry',(x,y,z),ang=ang);tone=tone or paint
    move(o,(x,y,z),(x+route*cos(ang),y+route*sin(ang),z))
    block(black,-.24,0,.81,7.79,1.55,.37)
    block(tone,2.56,0,1.66,2.17,2.43,1.16)
    block(tone,3.46,0,1.17,.56,2.5,.616)
    block(tone,2.56,0,3.26,2.19,2.47,.18)
    block(window,2.57,0,2.68,2.08,2.36,1.05)
    block(char,3.675,0,1.754,.081,1.71,.638)
    for j in range(8):block(silver,3.73,0,1.49+.077*j,.055,1.63,.024)
    for k in [-1,1]:
        for xx in [1.58,2.14,3.614]:block(tone,xx,k*1.16,2.69,.103,.108,1.16)
        block(black,2.11,k*1.24,2,.24,.044,.083)
        block(tone,3.184,k*1.249,1.88,1.21,.035,.54)
        block(silver,2.72,k*1.261,2.15,1.62,.042,.042)
        for zz in [1.29,1.42,1.53]:block(char,1.81,k*1.235,zz,.491,.041,.051)
        for xx in [1.945,3.47]:block(char,xx,k*1.246,1.96,.017,.018,.46)
        block(orange,3.428,k*1.255,1.873,.136,.032,.069)
        block(blue,2.71,k*1.267,1.726,1.47,.023,.061)
        block(black,1.371,k*1.039,.907,.102,.536,.938)
        for xx in [-.14,.31,.88]:block(black,xx,k*1.153,.944,.071,.057,.811)
        block(black,-2.36,k*1.12,1.252,2.831,.595,.134)
        block(red,-2.36,k*1.41,1.242,2.828,.032,.063)
        rod(black,(1.38,k*.87,1.32),(1.38,k*.87,3.42),.056,12)
        for z1 in [1.47,2.56,3.19]:pillar(silver,1.38,k*.87,z1,.087,.073)
        for j in range(9):block(char,-1.129,k*1.43,.961-j*.081,.064,.036,.078)
        block(black,3.38,k*1.41,2.66,.21,.147,.444)
        rod(black,(3.51,k*1.17,3.06),(3.39,k*1.4,2.76),.032)
        for i in range(3):block(silver,1.984,k*1.13,.76+i*.217,.64,.342,.064)
        block(paint,3.75,k*.964,1.29,.066,.433,.176)
        block(orange,3.749,k*1.067,1.12,.07,.204,.128)
        block(red,-4.14,k*.98,1.04,.144,.368,.148)
        pillar(orange,2.44,k*.84,3.43,.108,.19)
        for ax in [-2.96,-1.69,2.87]:
            wh=rig('Axle',(ax,k*1.049,.569),o)
            rot(wh,1,0,route/.552)
            finish('Body',o,.015)
            rod(black,(0,-.224,0),(0,.224,0),.557,28)
            rod(silver,(0,.202*k,0),(0,.249*k,0),.321,28)
            rod(char,(0,.241*k,0),(0,.254*k,0),.217,24)
            for a in range(10):
                xx=.176*cos(a*tau/10);zz=.176*sin(a*tau/10)
                rod(silver,(xx,.25*k,zz),(xx,.29*k,zz),.032,6)
            for a in range(28):
                h=a*tau/28
                rod(black,(.544*cos(h),-.2,.544*sin(h)),(.544*cos(h+.019),.2,.544*sin(h+.019)),.028,5)
            finish('Michelin tread',wh,.004)
        block(silver,.49,k*.851,.917,1.618,.577,.711)
        block(char,.76,k*.872,.928,.083,.605,.72)
    if tip:
        block(ochre,-1.31,0,1.39,5.31,2.44,.342)
        for side in [-1,1]:
            block(ochre,-1.28,side*1.24,2.13,5.43,.108,1.58)
            block(red,-1.28,side*1.29,2.87,5.46,.124,.127)
            for k in range(10):block(ochre,-3.91+k*.581,side*1.328,2.11,.12,.132,1.59)
            block(ochre,-1.31+side*2.69,0,2.15,.143,2.49,1.51)
        for j in range(31):ball(soil,(-3.18+rand()*3.48,(rand()-.5)*1.83,2.55),(.76,.538,rand()*.363+.136),8)
        finish('Haul box',o,.021)
    else:
        for k in [-1,1]:
            strut(blue,(-3.4,k*.87,1),(-3.43,k*.41,2.93),.171)
            rod(char,(-4.15,k*.66,1.09),(-4.15,k*.66,3.57),.027)
        for i in range(9):rod(silver,(-4.15,-.68,1.1+i*.31),(-4.15,.68,1.1+i*.31),.024)
        rod(char,(-3.84,0,3.06),(-4.71,0,1.23),.23)
        finish('Mixer ladder',o)
        drum=rig('Turning drum',(-1.31,0,2.46),o);drum.rotation_euler.y=.213
        rot(drum,0,0,tau*.77)
        contour=[(-2.52,.44),(-2.43,.49),(-1.01,1.175),(-.77,1.208),(.79,1.208),(1.37,1.09),(2.17,.63),(2.29,.411)]
        for (a,r),(b,rr) in zip(contour,contour[1:]):
            rod(paint,(a,0,0),(b,0,0),r,92,rr)
        for j in range(5):
            pts=[]
            for i in range(30):
                t=j*tau/5+i*.037
                pts.append((-.76+i*.052,1.211*cos(t),1.211*sin(t)))
            line(red if j%2 else blue,pts,.079)
        for j in [-.78,.74]:rod(blue,(j,0,0),(j+.061,0,0),1.228,48)
        for j in range(4):
            for k in range(32):
                a=k*tau/32;zz=[.826,1.135,-.91,-.79][j]
                rod(black,(zz,1.173*cos(a),1.173*sin(a)),(zz,1.212*cos(a),1.212*sin(a)),.015)
        finish('Mixing shell',drum)
    return o
def digger(x,y,z,ang):
    finish('Drive')
    o=rig('Tracked excavator',(x,y,z),ang=ang)
    for k in [-1,1]:
        block(black,0,k*1.089,.573,4.96,.711,.998)
        for j in range(6):
            a=j*.824-2.04
            rod(char,(a,k*1.348,.566),(a,k*1.496,.566),.42,18)
            rod(rust,(a,k*1.412,.566),(a,k*1.511,.566),.226,16)
        for j in range(29):
            for h in [.067,1.086]:block(rust,j*.174-2.46,k*1.089,h,.144,.81,.124)
    pillar(black,0,0,1.166,1.31,.26)
    finish('Tracks',o,.034)
    house=rig('Slew',(0,0,1.36),o)
    rot(house,2,.91,.314,78,120)
    block(ochre,-.64,0,.59,3.679,2.803,1.164)
    block(black,-1.88,0,1.13,1.31,2.14,.443)
    for j in range(21):block(char,-2.498+j*.064,-1.409,.68,.029,.046,.668)
    pillar(black,-1.446,.64,1.537,.074,1.29)
    block(window,.566,-.736,1.527,1.698,1.26,1.822)
    for xx in [-.279,.29,1.41]:
        for yy in [-1.35,-.09]:block(black,xx,yy,1.511,.057,.071,1.869)
    block(ochre,.577,-.73,2.467,1.804,1.378,.143)
    block(black,.59,-.689,1.097,.622,.64,.853)
    for i in range(5):
        rod(black,(-.25,-1.411,1.19+i*.219),(.31,-1.411,1.19+i*.219),.017)
    block(char,-1.125,-1.43,.615,1.24,.041,.418)
    for j in range(5):block(black,-1.53+j*.194,-1.46,.582,.041,.018,.29)
    block(char,-1.23,1.43,.66,1.632,.04,.44)
    for j in range(4):block(black,-2.29,1.43,.421+.09*j,.51,.041,.066)
    pillar(orange,.22,-.681,2.652,.103,.266)
    ball(ochre,(.65,-.67,1.91),(.132,.139,.118))
    ball(uniform,(.644,-.671,1.47),(.211,.193,.366))
    ball(skin,(.65,-.653,1.813),(.111,.119,.145))
    rod(black,(1.441,-1.316,1.41),(1.441,-.61,2.239),.016)
    finish('Cab and vents',house,.034)
    boom=rig('Boom',(.96,.131,.873),house)
    def pose(part,values):
        for f,v in zip([1,28,52,80,120],values):key(part,'rotation_euler',f,(0,v,0))
    pose(boom,[-.575,-.43,-.455,-.78,-.79])
    strut(ochre,(0,0,0),(2.65,0,1.22),.631,.824)
    strut(ochre,(2.48,0,1.21),(5.793,0,.03),.562,.62)
    rod(char,(2.73,0,1.51),(5.77,0,.54),.141)
    for k in [-1,1]:
        line(black,[(.15,k*.317,.39),(2.54,k*.317,1.677),(5.68,k*.317,.39)],.039)
        rod(ochre,(.31,k*.424,-.24),(2.316,k*.424,.862),.139)
        rod(silver,(2.316,k*.424,.862),(2.713,k*.424,1.11),.078)
        rod(char,(5.77,-.426,0),(5.77,.426,0),.166)
    finish('Boom and hoses',boom,.04)
    stick=rig('Dipper',(5.77,0,0),boom);pose(stick,[1.72,1.87,2.129,2.39,2.40])
    strut(ochre,(-.488,0,0),(3.257,0,0),.48,.52)
    rod(char,(0,0,.358),(2.117,0,.467),.134)
    rod(silver,(2.117,0,.467),(3.254,0,.367),.081)
    finish('Stick and cylinder',stick,.025)
    bucket=rig('Bucket',(3.25,0,0),stick);pose(bucket,[.43,.87,1.42,1.64,1.65])
    profile=[(-.12,.17),(.06,-.37),(.91,-.39),(1.29,-.21),(1.49,.12),(1.49,1.07)]
    profile=[(x,-z) for x,z in profile]
    for y0 in [-.845,.804]:
        loft(rust,[(a,y0,b) for a,b in profile],[(a,y0+.055,b) for a,b in profile])
    for (a,b),(c,d) in zip(profile,profile[1:]):
        loft(rust,[(a,y,b) for y in [-.842,.842]]+[(a+.046,y,b-.05) for y in [.842,-.842]],[(c,y,d) for y in [-.842,.842]]+[(c+.046,y,d-.05) for y in [.842,-.842]])
    rod(char,(0,-.98,0),(0,.98,0),.161,12)
    for k in range(7):strut(silver,(1.48,-.757+k*.25,-.95),(1.53,-.757+k*.25,-1.33),.129)
    finish('Teeth',bucket,.016)
    q=rig('Captured soil',(.92,0,-.31),bucket)
    ball(soil,(0,0,0),(.639,.803,.61),12)
    for k in range(46):
        ball(soil,(rand()*.58-.39,rand()*1.31-.64,rand()*.53-.13),(.18,.163,.17),6)
    finish('Earth',q)
    key(q,'scale',27,(.001,)*3);key(q,'scale',49,(1,)*3)
def earthsite():
    block(ground,0,0,-.276,161,152,.5)
    for j in range(-42,43):
        for k in [-1,1]:
            x=j*1.57
            pillar(con,x,k*52,7.94,.794,16.72)
            pillar(con,k*57,x,7.94,.794,16.72)
            if j%3==0:
                block(rust,x,k*51.19,7.96,.326,.27,16)
                block(rust,k*56.19,x,7.96,.27,.326,16)
                pillar(ochre,x,k*52,16.77,.062,1.33)
        if j%2==0:
            block(blue,x,54,17.1,3.14,.24,2.21)
    for h in [2,6.5,11,15.54,17.16]:
        for k in [-1,1]:
            ibeam(rust if h<16 else ochre,(-56,k*50.85,h),(56,k*50.85,h),.56 if h<16 else .142)
            ibeam(rust,(k*55.9,-52,h),(k*55.9,52,h),.58)
            for j in [-1,1]:
                for r in [0,4,8]:strut(rust,(j*(37-r),k*50.7,h),(j*55.8,k*(31-r),h),.52)
    for k in [-1,1]:
        for i in range(7):
            block(blue if i%2 else paint,k*49,-23+i*6.5,1.39,2.46,6.15,2.8)
            for n in range(13):block(char,k*47.70,-25.94+i*6.5+n*.48,1.32,.088,.058,2.61)
        for i in range(38):
            x=rand()*72-36
            pillar(orange,x,k*39,.298,.126,.59,7)
            block(blue if i%3 else paint,x,k*48,.81,2.7,3.1,1.66)
    for i in range(80):
        rod(rust,(-35,34+.057*i,.181),(-24,34+.057*i,.181),.049)
        x=rand()*78-39
        block(black,x,-42+rand()*5,.042,.08+rand()*.26,.185,.115)
    finish('Shoring and site offices')
    crane(-37,35,0,43,-.51,-1.28,51)
    crane(36,37,0,48,3.42,4.08,48)
if shot in [0,1,2,3,4]:
    ground=shade('Tyre ruts',(.94,.87,.73),0,.906,'aerial_mud_1_diff',12,.19)
    soil=shade('Spoil',(.79,.73,.64),0,.88,'excavated_soil_wall_diff',4.6,.29)
    if shot!=3:earthsite()
    horizon('east',0,.18,1.51)
    sun.energy=4.5
    if shot in [0,1,2]:
        truck(7,12,.02,13,0,True)
        truck(-22,21,.02,11,pi/2,True)
        truck(26,9,.02,17,-pi/2)
        digger(-1,1,0,.13)
        digger(-18,19,0,-.7)
        finish('Excavation plant')
        for cx,cy,w,d,h in [(3.7,8.3,12,4.7,1.66),(-12,17,10.5,5,2.47),(28,31,6.17,5.3,2.72),(-22,-25,11,3,1.8)]:
            vs=[];fs=[]
            for j in range(94):
                for i in range(146):
                    u=i/72.5-1;v=j/46.5-1
                    height=max(0,1-u*u-v*v)*(.81+.19*sin(13*u+3*v)+.17*sin(v*8+4*u)+.07*cos(v*19-u*26))
                    vs.append((cx+w*u,cy+d*v,height*h+.094*rand()-.096))
                    if i*j:
                        k=j*146+i;fs.append((k-147,k-146,k,k-1))
            mesh(soil,vs,fs)
        for i in range(1160):
            x=rand()*28-10;y=rand()*15-6
            r=.023+.11*rand()**4
            rod(soil,(x,y,-.018),(x+.016,y,r*.61),r,5,.53*r)
        for j in range(5):
            for i in range(38):
                x=rand()*38-18;y=rand()*19-8
                r=.1+rand()*.23
                rod(soil,(x,y,-.023),(x+.062,y,.033),r,7,r*.66)
        for j in (1,2,3):
            truck(-34+j*9,-33,.05,0,0,j%2==0)
        for i in range(18):
            for k in range(5):
                block(rust,-29+i*.16,-9, .11+k*.17,.14,11,.161)
        for j in range(25):
            block(con,23+j*.527,-27,.632,.461,4,1.26)
            block(orange,23+j*.527,-27,1.124,.497,.32,.27)

        finish('Excavated soil')
        worker(3.11,-4,.013,2.76,cap=ochre)
        worker(4.32,-4.75,.013,3.43,coat=yellow,task='idle')
        worker(-8,-3,.013,2.07,task='idle')
    if shot==0:
        shoot((24,-48,39),(7,-36,31),(1,5,0),(-2,4,1),24,28,11)
    if shot==1:
        shoot((14,-8,5.48),(14,-8,5.48),(1.0,3.45,2.64),(1.0,3.45,2.64),36,36,11)
    if shot==2:
        truck(-9,-13,.046,21,tone=paint)
        truck(-23,-13,.046,22,tone=blue)
        worker(-.66,-17,.013,pi+.13,cap=paint)
        shoot((7,-26,2.1),(-2,-24,2.47),(-5,-13,1.4),(8,-13,1.57),39,37,6)
    if shot==4:
        truck(42,18,0,14,-pi/2)
        truck(-17,-41,0,25,0)
        for j in range(12):
            for i in range(16):
                block(rust,-32+j*5+i*.115,-21,.06+6.5,.102,12,.141)
        for j in range(3):
            for k in range(-7,8):
                block(blue if k%2 else con,k*2.26,23+j*3,7,1.45,1.97,.938)
        block(deck,0,0,3.296,71.7,71.7,6.5)
        for k in range(8):
            a=pi/8+k*tau/8
            x=cos(a)*29;y=sin(a)*29
            for j in range(28):
                h=tau*j/28
                pillar(rust,x+cos(h)*1.46,y+sin(h)*1.46,7.9,.035,3.27)
            for j in range(14):
                line(rust,[(x+1.48*cos(i*tau/28),y+1.48*sin(i*tau/28),6.65+j*.189) for i in range(29)],.022,5)
        for k in range(4):
            a=tau*k/4
            for i in range(92):
                pillar(rust,cos(a)*11+sin(a)*(i-46)*.24,sin(a)*11-cos(a)*(i-46)*.24,8,.026,3.41)
        finish('Starter bars')
        for i in range(8):worker(14+i*.85,-13+rand()*5,6.55,i,cap=ochre if i%2 else paint,task='idle')
        shoot((21,-41,65),(-3,-26,84),(0,0,5),(0,0,6),26,24,11)


if shot==3:
    # Mat pour, suspended pump line with a continuous stream and spreading wet surface.
    earthsite()
    grey=shade('Wet concrete',(.45,.469,.457),.03,.27,grain=.034)
    block(con,0,0,-.33,62,68,.66)
    for i in range(-73,74):
        g=i*.208
        for z in [.073,.427]:
            rod(rust,(g,-15,z),(g,15,z),.024)
            rod(rust,(-15,g,z+.05),(15,g,z+.05),.023)
        for j in range(-28,29,3):rod(rust,(g,j*.408,0),(g,j*.408,.449),.013)
    for j in range(9):
        block(deck,-2.046,-2.05-.281*j,.96,4.82,.262,.077)
    for j in range(6):block(deck,-1.481+j*.239,3.47,.966,.21,3.16,.064)
    for x in (-1.42,-.31):
        for y in (-3,-2.12,2.05,3.1):
            rod(char,(x,y,0),(x,y,.94),.051)
            block(char,x,y,.9,1.52,.12,.115)
    finish('Two reinforcement layers')
    pipe=rig('Concrete distributor')
    for f in range(1,N+1,4):
        t=f/N;key(pipe,'location',f,(.608*cos(t*3.48),.215*sin(t*5.62),.045*sin(t*8)))
    rod(black,(0,0,.98),(0,0,5.61),.132,24)
    rod(ochre,(0,0,5.54),(0,0,9),.11,18)
    for z in [1.07,1.12,1.751,1.88,4.74,4.94]:pillar(silver,0,0,z,.151,.038,24)
    for j in range(12):
        a=tau*j/12
        rod(grey,(.049*cos(a),.049*sin(a),1),(.057*cos(a),.057*sin(a),.12),.061,10)
    finish('Delivery hose',pipe)
    vs=[];fs=[]
    for i in range(105):
        for j in range(168):
            a=tau*j/168
            r=.001+i*.033*(1+.064*cos(7*a)+.04*sin(a*13))
            h=.635-.079*r-.059*r*r+.026*sin(15*r+a)+.012*rand()
            vs.append((cos(a)*r,sin(a)*r,h))
            if i:
                k=i*168+j;l=i*168+(j+1)%168
                fs.append((k-168,k,l,l-168))
    mesh(grey,vs,fs)
    surface=rig('Pour')
    finish('Advancing front',surface,smooth=True)
    for f in range(1,N+1,4):
        t=f/N
        key(surface,'location',f,(.608*cos(t*3.48),.215*sin(t*5.62),-.36+.347*t))
    key(surface,'scale',1,(.46,.5,1));key(surface,'scale',N,(1.78,1.31,1))
    for b in range(12):
        for i in range(13):
            a=rand()*tau;r=.098+rand()*.131;h=rand()*.049
            ball(grey,(r*cos(a),r*sin(a),h),(.009,.008,.009),5)
        splash=rig('Mortar',par=pipe);finish('Splash',splash)
        for f in range(-12+b,N+13,2):
            t=((f-b)%12)/12
            key(splash,'location',f,(0,0,.262+.465*(f/N)+.49*t-.48*t*t))
            key(splash,'scale',f,(.77+t,.77+t,min(1,t*6,(1-t)*5)))
    worker(-.48,2.22,.998,.078,task='hose',lean=.37)
    worker(-1.35,-2.31,.998,2.56,coat=yellow,cap=ochre,task='reach',lean=.49)
    bar=rig('Screed');rod(silver,(-.79,-1.86,1.99),(-.22,-.23,.36),.024)
    rod(char,(-.54,-.23,.36),(.03,-.23,.36),.054)
    finish('Float',bar);move(bar,(0,0,0),(-.25,-.12,.239))
    shoot((3.93,-1.02,3.35),(2.87,-.66,2.51),(.02,0,.859),(-.51,0,.73),39,46,6)



if shot==17:
    # Looking across the lake. Animated shells, fountains and their reflections.
    tree.links.remove(bg.inputs[0].links[0]);bg.inputs[0].default_value=(.014,.024,.062,1);bg.inputs[1].default_value=.59
    sun.energy=.136;sun.color=(.32,.46,.95)
    shoot((0,-1030,13),(0,-1030,13),(-238,0,253),(-238,0,253),26,26,11)
    def lamp(name,rgb,power):
        m=bpy.data.materials.new(name);m.use_nodes=True
        nt=m.node_tree;e=nt.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value=(*rgb,1);e.inputs[1].default_value=power
        nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
        return m,e.inputs[1]
    cool=lamp('Ice',(.45,.71,1),3.4)[0]
    warm=lamp('Interior',(1,.634,.314),2.5)[0]
    amber=lamp('Sodium',(1,.392,.061),8)[0]
    steel=shade('Night curtain',(.026,.062,.129),.36,.22,glow=.079)
    water=shade('Lake',(.015,.026,.055),.48,.169)
    nt=water.node_tree;noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.64
    crd=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(.32,1.73,1)
    nt.links.new(crd.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],noise.inputs[0])
    move_input=mp.inputs[1];key(move_input,'default_value',1,(0,0,0));key(move_input,'default_value',144,(.44,1.41,0))
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.31;bump.inputs['Distance'].default_value=.117
    nt.links.new(noise.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
    block(water,0,-692,-3.3,3200,946,1)
    block(char,0,250,-2.5,3800,1000,5)
    for j in range(168):
        x=j*12-1260
        block(warm if j%5 else amber,x,-250,1.2,3,.6,.31)
        if j%3==0:rod(char,(x,-249,0),(x,-249,6),.16);ball(warm,(x,-249,6),(.43,.43,.51),7)
    for j in range(72):
        x=j*35-1600;y=rand()*354+38
        if abs(x)<66:continue
        h=random.randrange(5,24)
        block(steel,x,y,h*1.7,32,38,h*3.4)
        for k in range(h):
            for l in range(7):
                if rand()<.37:block(random.choice([cool,warm,warm]),x+l*4.3-13,y-19.1,1.87+3.4*k,2.67,.16,1.31)
    for i in range(132):
        z=i*4.2
        for j in range(48):
            if min(head(j,48),head(j+1,48))<z:continue
            a=face(z,j,48);b=face(z,j+1,48)
            d=face(min(z+4.2,head(j,48)),j,48);c=face(min(z+4.2,head(j+1,48)),j+1,48)
            mesh(steel,[a,b,c,d],[(0,1,2,3)])
            if j>=24 and rand()<.36 and i<122:
                u=(a+b)*.5;v=(a-b)*.409;dv=V((0,0,1.76))
                u+=V((0,-.34,1.84))
                mesh(random.choice([warm,cool,warm]),[u-v,u+v,u+v+dv,u-v+dv],[(0,1,2,3)])
            if j in [24,28,35,37,44,47]:rod(cool,a,d,.243,4)
            if i in [8,40,74,104,118,121] or z+4.2>=head(j,48):rod(warm,a,b,.4,5)
    state=random.getstate()
    for j in range(190):
        x=j*8-1010;h=rand()*10+3
        ball(char,(x,-223+rand()*26,h*.52),(h*.52,h*.41,h*.6),7)
        if j%3==0:
            block(random.choice([warm,cool]),x,-241,3.3,2.13,1,.38)
    for j in range(65):
        x=rand()*2100-1420;h=rand()*31+8
        block(steel,x,-103,h/2,31,16,h)
        for k in range(int(h//3)):
            block(random.choice([warm,cool]),x,-111.3,k*3,rand()*20,.4,.39)
    random.setstate(state)
    finish('Seokchon lights')
    def embers(origin,start,reach,qty,color,fan=0,duration=42):
        mat,strength=lamp('Flare',color,0)
        for df,p in [(-1,0),(0,112),(4,44),(13,23),(duration*.74,6),(duration,0)]:key(strength,'default_value',start+df,p)
        root=rig('Starburst',origin)
        for k in range(qty):
            a=k*2.399963;z=1-2*(k+.5)/qty;r=sqrt(1-z*z)
            direction=V((cos(a)*r,sin(a)*r,z))
            if fan:direction=V((fan*(.66+rand()*.54),rand()-.7,.3+rand()*.88)).normalized()
            dist=reach*(.51+.49*rand());d=direction*dist
            # Short interrupted incandescent trails with a brighter head.
            for l in range(6):
                t=(.073+.163*l if fan else .44+.089*l)+rand()*.03
                p=d*t+V((0,0,dist*.17*(1-t)*(.4 if fan else 1)))
                q=d*(t+.021+rand()*.049)+V((0,0,dist*.17*(.94-t)*(.4 if fan else 1)))
                rod(mat,p,q,.084+.118*t,3,.046)
            rod(mat,d*.977,d,.34,4,.18)
        objs=finish('Falling sparks',root,frm=max(1,start),until=min(N,start+duration))
        for o in objs:o.visible_shadow=False;o.visible_diffuse=False
        for dt in range(0,duration+4,3):
            t=dt/duration;u=.004+1.02*(1-math.exp(-3.72*t))
            key(root,'scale',start+dt,(u,u,u*(1-.135*t*t)))
            key(root,'location',start+dt,V(origin)+V((t*t*5,0,-.5*9.81*(dt/24)**2-11*t*t)))
    gold=(1,.46,.092);pearl=(1,.829,.571);rose=(1,.093,.061)
    for j in range(10):
        z=113+j*39
        for sign in [-1,1]:
            embers((sign*width(z),-12,z),j*4-6,46+j*3,20,pearl if j%2 else gold,sign,29)
    for x,z,f,r,col in [(-147,398,3,79,gold),(124,347,19,76,rose),(-26,534,38,94,pearl),(159,480,58,93,gold),(-193,491,71,82,rose),(-72,357,85,81,gold),(58,443,93,77,pearl),(3,557,101,88,gold)]:
        embers((x,-47,z),f,r,117,col)
        embers((x,-47,z),f+2,r*.47,43,pearl,duration=26)
        lt=bpy.data.lights.new('Flash','POINT');lt.color=col;lt.shadow_soft_size=12
        obj('Flash',lt).location=(x,-84,z)
        for df,powr in [(-1,0),(1,230000),(6,56000),(19,0)]:key(lt,'energy',f+df,powr)
    for sign in [-1,1]:
        for k in range(8):embers((sign*width(194+k*41),-18,194+k*41),98-k*2,58,17,gold,sign,41)
    comp=s.compositing_node_group=bpy.data.node_groups.new('Halation','CompositorNodeTree')
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rgb=comp.nodes.new('CompositorNodeRLayers');gl=comp.nodes.new('CompositorNodeGlare');gl.inputs['Type'].default_value='Fog Glow';gl.inputs['Quality'].default_value='High';gl.inputs['Size'].default_value=.29
    out=comp.nodes.new('NodeGroupOutput')
    comp.links.new(rgb.outputs[0],gl.inputs[0]);comp.links.new(gl.outputs[0],out.inputs[0])
finish('Residual')
if P.get('save'):
    bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_DIR/(f'{shot:02}-'+s.name+'.blend')),compress=True)
if remote:
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
    for gpu in prefs.devices:gpu.use=gpu.type=='OPTIX'
    assert any(g.use for g in prefs.devices)
    s.cycles.device='GPU'
if P.get('movie'):
    s.frame_start=1+N*part//parts;s.frame_end=N*(part+1)//parts
    s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG';ff=s.render.ffmpeg
    ff.format='MPEG4';ff.codec='H264';ff.constant_rate_factor='PERC_LOSSLESS';ff.ffmpeg_preset='GOOD'
    s.render.filepath=str(OUTPUT_DIR/f'site{ix:03}.mp4')
    bpy.ops.render.render(animation=True)
elif not P.get('skip'):
    for f in P.get('frames',[N//2]):
        s.frame_set(f);s.render.filepath=str(OUTPUT_DIR/f's{shot:02}-{f:03}.jpg')
        s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=96
        bpy.ops.render.render(write_still=True)
(OUTPUT_DIR/f'render-{ix:03}.json').write_text(json.dumps(dict(shot=shot,take=ix,start=s.frame_start,end=s.frame_end,samples=s.cycles.samples,minimum=s.cycles.adaptive_min_samples,threshold=s.cycles.adaptive_threshold,bounces=s.cycles.max_bounces,transmission=s.cycles.transmission_bounces,glossy=s.cycles.glossy_bounces,seconds=time.time()-start,device=s.cycles.device,blender=bpy.app.version_string)))
print('JAMSIL',shot,part,len(bpy.data.objects),time.time()-start)

