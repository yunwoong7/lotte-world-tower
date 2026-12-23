"""Metre-scale Lotte World Tower for the chronological film.

Kim Jong-ho (Chang Minwoo Structural Consultants), MIDAS SQUARE 24, pp 14–19,
32–33: typical floors, mega-columns, crown diagonal and joint study.
Lee Byeong-gu (Lotte E&C), same event, pp 10, 20, 24, 26–28: heights and
erection sequence, 71.7 m square mat, lantern system and wall assemblies.
The outer half-widths were profiled against KPF's published orthographic
elevation. Floor heights and the diagonal seam between control sections are
interpolated. The animated rebar bay and hoist travel are filming studies.
"""
import bpy
from mathutils import Vector
from math import pi, tau, cos, sin, sqrt, exp, ceil
from functools import lru_cache
from random import Random

N = 112
AZ = .69
WEST = 3*pi/2
EAST = pi/2
WIDTH = [(0,35.8),(55,35.8),(150,35.65),(195,35.1),(230,33.9),
         (260,32.6),(295,30.5),(325,28.45),(355,26.1),(385,23.6),
         (414,20.9),(435,19.15),(460,17.05),(480,15.1),(510,12.85),
         (523,11.7),(540,10.65),(555,10.0)]
LEVELS = [(0,0),(1,5.9),(12,59.0),(38,176.0),(44,202.96),(71,308.26),
          (74,320.18),(76,324.0),(99,409.93),(100,413.65),(101,417.25),
          (107,434.6),(117,474.2),(118,478.0),(121,498.5),(123,514.25)]
PROGRESS = [(198,0),(260,105),(350,295),(377,347),(430,413.65),(480,446),
            (550,507),(570,514.25),(650,541),(690,555)]
NIGHT = (794,904)


def light_socket(socket, night):
    for f,k in ((1,0.0),(794,0.0),(850,night*.34),(904,night),(1152,night)):
        socket.default_value=k;socket.keyframe_insert('default_value',frame=f)

def interp(value, keys):
    if value<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if value<=b:return x+(y-x)*(value-a)/(b-a)
    return keys[-1][1]

def stage(z):
    return int(round(interp(z,[(h,f) for f,h in PROGRESS])))

def hlevel(n):return interp(n,LEVELS)
def radius(z):return interp(z,WIDTH)

def skin_time(z):
    return int(round(interp(z,[(0,246),(105,324),(295,417),(375,490),(414,552),
                               (435,590),(478,650),(507,711),(514.3,741),(555,790)])))

def cross_limit(z,t):
    value=abs(cos(t))
    half_gap=interp(z,[(510,0),(515,.035),(523,.16),(537,.22),(555,.28)])
    return z<515 or value>=half_gap

@lru_cache(maxsize=220000)
def perimeter(z,t,offset=0.0):
    # Four radial sectors are split uniformly in arc angle. The polar form of a
    # superellipse keeps the curves smooth across the rounded rectangular faces.
    angle=t%tau
    n=interp(z,[(0,5.1),(140,5.0),(315,4.1),(432,3.15),(510,2.54),(555,2.45)])
    d=radius(z)/(abs(cos(angle))**n+abs(sin(angle))**n)**(1/n)
    # North-west and south-east grooves carry the seam through the retail,
    # office and hotel floors; the opening separates into two fins above roof.
    seam_shift=-.39*(1-min(1,z/515))**1.25
    closest=min(abs(((angle-a-seam_shift+pi)%tau)-pi) for a in (WEST,EAST))
    notch=(.32+1.26*min(z/460,1))*exp(-(closest/.049)**2)
    r=d+offset-notch
    return (r*cos(t+AZ),r*sin(t+AZ),z)

def pt(z,i,o=0):return perimeter(z,tau*i/N,o)
def plus(p,v):return tuple(a+b for a,b in zip(p,v))
def mix(a,b,t):return tuple(x*(1-t)+y*t for x,y in zip(a,b))

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.mi=[];self.soft=[]
    def face(self,vertices,material,soft=False):
        i=len(self.v);self.v.extend(vertices)
        self.f.append(tuple(range(i,i+len(vertices))))
        self.mi.append(material);self.soft.append(soft)
    def group(self,vertices,faces,material,soft=False):
        k=len(self.v);self.v.extend(vertices)
        for f in faces:
            self.f.append(tuple(k+i for i in f));self.mi.append(material);self.soft.append(soft)
    def box(self,c,s,m):
        x,y,z=c;a,b,h=(k*.5 for k in s)
        self.group([(x+u*a,y+v*b,z+w*h) for w in (-1,1) for v in (-1,1) for u in (-1,1)],
                   [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m)
    def bar(self,a,b,r,m,n=6,r2=None,smooth=True,cap=True):
        p=Vector(a);v=Vector(b)-p
        if v.length_squared<1.e-10:return
        v.normalize();u=v.cross(Vector((0,0,1)) if abs(v.z)<.94 else Vector((0,1,0))).normalized()
        l=v.cross(u);points=[tuple(p+u*(r*cos(tau*j/n))+l*(r*sin(tau*j/n))) for j in range(n)]
        q=Vector(b);r2=r if r2 is None else r2
        points.extend(tuple(q+u*(r2*cos(tau*j/n))+l*(r2*sin(tau*j/n))) for j in range(n))
        index=len(self.v);self.v.extend(points)
        for j in range(n):
            self.f.append((index+j,index+(j+1)%n,index+n+(j+1)%n,index+n+j));self.mi.append(m);self.soft.append(smooth)
        if cap:
            self.f.extend([tuple(index+j for j in reversed(range(n))),tuple(index+n+j for j in range(n))]);self.mi.extend([m,m]);self.soft.extend([False,False])
    def outer_band(self,z0,z1,o,m,n=N):
        for j in range(n):
            a,b=tau*j/n,tau*(j+1)/n
            if cross_limit((z0+z1)/2,(a+b)/2):
                self.face((perimeter(z0,a,o),perimeter(z0,b,o),perimeter(z1,b,o),perimeter(z1,a,o)),m)
    def object(self,section,name,show=1,hide=None):
        if not self.f:return None
        used=list(dict.fromkeys(self.mi)); mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for mat in used:mesh.materials.append(mat)
        indices={m:i for i,m in enumerate(used)}
        mesh.polygons.foreach_set('material_index',[indices[m] for m in self.mi])
        mesh.polygons.foreach_set('use_smooth',self.soft);mesh.update()
        ob=bpy.data.objects.new(name,mesh);section.objects.link(ob)
        if show>1 or hide is not None:
            keys=[]
            if show>1:keys.extend(((1,True),(show-1,True),(show,False)))
            else:keys.append((1,False))
            if hide is not None:keys.extend(((hide-1,False),(hide,True)))
            for f,v in keys:
                ob.hide_render=v;ob.hide_viewport=v;ob.keyframe_insert('hide_render',frame=f);ob.keyframe_insert('hide_viewport',frame=f)
        else:ob.hide_render=False
        return ob

def mat(name,color,rough=.55,metal=0,secondary=None,scale=1.0, bump=0):
    m=bpy.data.materials.new('Tower | '+name);m.diffuse_color=(*color,1);m.use_nodes=True
    t=m.node_tree;p=t.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if secondary:
        tc=t.nodes.new('ShaderNodeTexCoord');tc.location=(-740,96)
        n=t.nodes.new('ShaderNodeTexNoise');n.location=(-550,96);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=4
        t.links.new(tc.outputs['Object'],n.inputs['Vector'])
        cr=t.nodes.new('ShaderNodeValToRGB');cr.location=(-290,96)
        cr.color_ramp.elements[0].position=.26;cr.color_ramp.elements[0].color=(*secondary,1)
        cr.color_ramp.elements[1].position=.80;cr.color_ramp.elements[1].color=(*color,1)
        t.links.new(n.outputs[0],cr.inputs[0]);t.links.new(cr.outputs[0],p.inputs['Base Color'])
        if bump:
            bn=t.nodes.new('ShaderNodeBump');bn.inputs['Distance'].default_value=bump;bn.inputs['Strength'].default_value=.22
            t.links.new(n.outputs[0],bn.inputs['Height']);t.links.new(bn.outputs[0],p.inputs['Normal'])
    return m

def emissive(name,color,power,base,rough=.3,metal=.32):
    m=mat(name,base,rough,metal)
    s=m.node_tree.nodes['Principled BSDF']
    s.inputs['Emission Color'].default_value=(*color,1)
    key=s.inputs['Emission Strength']
    for f,val in ((1,0.),(NIGHT[0],0.),(850,power*.34),(NIGHT[1],power),(1152,power)):
        key.default_value=val;key.keyframe_insert('default_value',frame=f)
    return m

def materials():
    d={}
    for n,c,r,me,c2,scale,bump in [
        ('fresh concrete',(.34,.335,.303),.82,.06,(.163,.176,.172),.24,.005),
        ('exposed slab edge',(.42,.425,.408),.8,.02,(.242,.258,.251),.65,.003),
        ('earth',(.104,.067,.049),.97,0,(.045,.037,.032),.65,.095),
        ('oxidised bar',(.127,.062,.035),.67,.60,(.032,.028,.024),11,.0018),
        ('rolled steel',(.198,.228,.249),.50,.71,(.082,.096,.11),.45,0),
        ('primer',(.25,.126,.066),.70,.53,(.105,.062,.041),2.5,.002),
        ('flange',(.213,.207,.19),.54,.64,(.111,.109,.105),4,.001),
        ('seal',(.011,.019,.029),.62,.36,None,1,0),
        ('seam',(.075,.114,.145),.39,.61,(.042,.061,.075),.62,0),
        ('spandrel',(.099,.16,.186),.36,.57,(.066,.107,.127),.6,0),
        ('form orange',(.64,.184,.037),.57,.25,(.267,.068,.028),.28,0),
        ('safety yellow',(.80,.44,.064),.49,.29,(.36,.19,.03),3,0),
        ('blue net',(.038,.114,.141),.81,.09,None,1,0),
        ('mud steel',(.18,.163,.125),.69,.46,(.082,.079,.073),4,0),
        ('pump red',(.52,.115,.051),.45,.54,None,1,0),
        ('waterproofing',(.064,.074,.067),.66,.1,None,1,0),
        ('slurry',(.201,.211,.19),.39,.13,(.091,.089,.075),2.8,.016),
        ('lamp off',(.053,.074,.082),.50,.5,None,1,0)]:
        d[n]=mat(n,c,r,me,c2,scale,bump)
    d['fin']=emissive('fritted silver edge',(.63,.75,.94),.43,(.63,.685,.69),.33,.63)
    d['mullion']=emissive('powder-coated aluminium',(.43,.56,.73),.23,(.285,.349,.379),.40,.70)
    d['seamlight']=emissive('seam edge light',(.55,.73,1),1.05,(.31,.383,.409),.35,.55)
    d['lanternlight']=emissive('lantern anodised screen',(.80,.861,1.0),.79,(.58,.624,.60),.35,.68)
    d['red beacon']=emissive('aviation warning lens',(1,.055,.009),3.1,(.20,.025,.018))
    d['glass']=[]
    tints=[(.203,.321,.358),(.174,.286,.326),(.155,.257,.30),(.229,.342,.37),(.17,.268,.299),(.244,.353,.378)]
    for i,c in enumerate(tints):
        m=mat('insulating glass %02d'%i,c,.205+i%3*.016,.54)
        s=m.node_tree.nodes['Principled BSDF'];s.inputs['Coat Weight'].default_value=.44;s.inputs['Coat Roughness'].default_value=.11
        s.inputs['IOR'].default_value=1.48;s.inputs['Specular IOR Level'].default_value=.46
        s.inputs['Emission Color'].default_value=(.26,.40,.57,1);light_socket(s.inputs['Emission Strength'],.034+(i%3)*.004)
        d['glass'].append(m)
    d['window']=[emissive('office vision '+str(i),col,pw,tints[i%len(tints)],.18,.38)
                  for i,(col,pw) in enumerate([((1,.68,.36),.52),((1,.81,.58),.80),((.78,.88,1),.60),((1,.94,.79),1.01),((.91,.68,.48),.32)])]
    return d

def subcoll(parent,name):
    c=bpy.data.collections.new(name);parent.children.link(c);return c

def foundation(c,d):
    rng=Random(132);floor=-17.65;top=-11.15
    soil=Mesh();soil.box((0,0,floor-1.1),(88,88,2.0),d['earth'])
    # Retained sides of the pit are separate faces; the hero mat remains visible from above.
    for side in (-1,1):
        for axis in (0,1):
            def xy(a,b,z):return (a,b,z) if axis==0 else (b,a,z)
            soil.face([xy(-44,side*43.5,floor),xy(44,side*43.5,floor),xy(44,side*43.5,.10),xy(-44,side*43.5,.10)],d['earth'])
            for i in range(17):
                pos=-41+i*5.1
                soil.bar(xy(pos,side*42.95,floor),xy(pos,side*42.95,.2),.16,d['mud steel'],7)
            for z in (-3.3,-8.4,-13.4):
                soil.bar(xy(-43,side*42.8,z),xy(43,side*42.8,z),.34,d['mud steel'],8)
    soil.object(c,'Excavation | exposed walls, piles and wales',1,205)
    piles=Mesh()
    for iy in range(10):
        for ix in range(11):
            x=-30.5+ix*6.1+(iy%2)*.27;y=-27.4+iy*6.1
            piles.bar((x,y,floor-.06),(x,y,floor+.51+rng.random()*.11),.66,d['fresh concrete'],14)
            for k in range(8):
                a=k*tau/8;dx=.43*cos(a);dy=.43*sin(a)
                piles.bar((x+dx,y+dy,floor+.34),(x+dx,y+dy,floor+1.35+rng.random()*.17),.027,d['oxidised bar'],6)
    piles.object(c,'Foundation | exposed pile caps and starter cages',1,114)
    for zone in range(8):
        z0=-35.85+zone*71.7/8; z1=z0+71.7/8
        base=Mesh();base.box((0,(z0+z1)/2,floor+.08),(71.7,z1-z0,.33),d['waterproofing'])
        base.object(c,'Mat | blinding and membranes %02d'%zone,24+zone*5,201)
        reb=Mesh()
        for k in range(3):
            z=top-.10-k*.31
            for j in range(19):
                y=z0+(j+.5)*(z1-z0)/19
                reb.bar((-35.50,y,z),(35.50,y,z),.026,d['oxidised bar'],6)
            for j in range(151):
                x=-35.55+j*.472
                reb.bar((x,z0,z-.053),(x,z1,z-.053),.026,d['oxidised bar'],6)
        for j in range(12):
            x=-32+j*5.6;y=z0+2.1
            for k in range(3):
                reb.bar((x+.48*k,y,floor+.3),(x+.48*k,y,top-.68),.034,d['oxidised bar'],6)
        reb.object(c,'Mat | layered reinforcement %02d'%zone,60+zone*4,201)
        poured=Mesh();poured.box((0,(z0+z1)*.5,(top+floor)*.5),(71.7,z1-z0,top-floor),d['slurry'])
        poured.object(c,'Mat | low heat concrete placing strip %02d'%zone,(180 if zone==1 else 146+zone*6))
    # Macro section photographed from x−23 y−24: bent chairs, wire ties and ribbing at real scale.
    hero=Mesh()
    for i in range(-4,5):
        y=-20+i*.39
        hero.bar((-21.1,y,top+.025),(-15.15,y,top+.025),.025,d['oxidised bar'],14)
        for j in range(112):
            x=-21.05+j*.052
            hero.bar((x-.003,y,top+.025),(x+.005,y,top+.025),.029,d['oxidised bar'],9)
    for j in range(-6,7):
        x=-18+j*.40
        hero.bar((x,-22,top-.022),(x,-18.0,top-.022),.025,d['oxidised bar'],12)
        for k in range(75):
            y=-21.95+k*.052
            hero.bar((x,y-.004,top-.022),(x,y+.003,top-.022),.029,d['oxidised bar'],9)
        for i in range(-4,5):
            y=-20+i*.39
            path=[(x-.038,y-.033,top-.060),(x-.039,y-.032,top+.038),(x+.038,y+.026,top+.045),
                  (x+.040,y+.024,top-.055),(x-.038,y-.033,top-.060)]
            for a,b in zip(path,path[1:]):hero.bar(a,b,.0032,d['mud steel'],5)
            hero.bar((x-.038,y-.033,top-.060),(x-.079,y-.06,top-.015),.0038,d['mud steel'],5)
    for x in (-20.5,-18,-15.5):
        for y in (-21.65,-19.6):
            for a,b in zip([(x-.28,y,top-.65),(x-.18,y,top-.07),(x+.18,y,top-.07)],[(x-.18,y,top-.07),(x+.18,y,top-.07),(x+.28,y,top-.65)]):
                hero.bar(a,b,.019,d['oxidised bar'],9)
    hero.object(c,'Close study | tied full-size deformed bars and chairs',85,158)
    pump=Mesh()
    pts=[(-34,-42,2.6),(-31,-35,11.8),(-24,-27,11.1),(-21,-21,4.8),(-18.8,-19.9,1.0)]
    for k,(p,q) in enumerate(zip(pts,pts[1:])):
        pump.bar(p,q,.25-k*.039,d['pump red'],8,smooth=False)
        pump.bar(plus(p,(.19,0,.18)),plus(q,(.19,0,.18)),.10,d['mud steel'],9)
    # Bent pump hose, ribbed collar and the cord that lets workers guide the nozzle.
    line=[pts[-1],(-18.86,-20.13,-2.85),(-18.73,-20.18,-5.90),(-18.56,-20.19,-8.95),(-18.30,-20.12,-10.03),(-18.15,-20.05,top+.8)]
    for a,b in zip(line,line[1:]):pump.bar(a,b,.14,d['waterproofing'],18)
    for t in (.21,.35,.48,.58,.86,.95):
        a=mix(line[-2],line[-1],t-.009);b=mix(line[-2],line[-1],t+.009)
        pump.bar(a,b,.149,d['mud steel'],20)
    pump.bar((-18.41,-20.16,-9.37),(-19.28,-21.01,-10.5),.009,d['mud steel'],7)
    pump.bar((-18.15,-20.05,top+.8),(-18.15,-20.05,top-.35),.093,d['slurry'],13)
    pump.object(c,'Mat placement | placing boom, rubber end hose, concrete',131,201)
    # Two connected batches spread under the nozzle; very shallow lobes form a wet edge.
    for k in range(12):
        wet=Mesh();x=-18.15;y=-20.05;n=64;r=.31+k*.32
        v=[(x,y,top+.186)];fs=[];bands=9
        for rad in range(1,bands+1):
            frac=rad/bands
            for j in range(n):
                a=(j+.17*sin(rad*1.2))*tau/n
                rr=r*frac*(1+.10*sin(5*a+.23*k)+.044*sin(13*a+1.5)+.019*sin(25*a+.81*rad))
                ripple=.017*sin(29*rr-3*a)*exp(-rr*.75)+.009*sin(rr*15+a)+.0045*cos(j*2.16+rad)
                h=top+.16*(1-frac*frac)+.021+ripple
                if rad==bands:h=top+.008+.006*sin(j*.84)
                v.append((x+rr*cos(a),y+rr*.70*sin(a),h))
            if rad==1:fs.extend((0,1+j,1+(j+1)%n) for j in range(n))
            else:
                prev=1+(rad-2)*n;cur=prev+n
                fs.extend((prev+j,cur+j,cur+(j+1)%n,prev+(j+1)%n) for j in range(n))
        wet.group(v,fs,d['slurry'],True)
        wet.object(c,'Mat placement | ridged advancing wet edge %02d'%k,132+k*4,136+k*4 if k<11 else 201)
    # Broken aggregate at a pour joint along the surface, and a levelled band.
    finish=Mesh()
    for k in range(1400):
        x=rng.uniform(-28,-12);y=rng.uniform(-28,-15)
        sz=rng.uniform(.006,.034)
        finish.bar((x,y,top-.002),(x+.002,y,top+rng.uniform(.005,.016)),sz,d['fresh concrete'] if k%3 else d['slurry'],5,sz*.64,smooth=False)
    finish.object(c,'Mat placement | aggregate at newly levelled joint',180,201)
    slab=Mesh();slab.box((0,0,-5.56),(71.65,71.65,11.16),d['fresh concrete'])
    slab.object(c,'Basement | six-storey substructure brought through datum',201)
    plaza=Mesh();plaza.box((0,0,-.11),(86.7,86.7,.23),d['exposed slab edge']);plaza.object(c,'Podium | ground level at the former works',202)

def local_xy(u,v,z):
    return (u*cos(AZ)-v*sin(AZ),u*sin(AZ)+v*cos(AZ),z)

def horizontal_disk(b,z,radial,m,step=4):
    points=[pt(z,i,radial) for i in range(0,N,step)]
    b.face(points,m);return points

def tower_structure(c,d):
    columns=[(-.43,-.92),(.43,-.92),(.92,-.43),(.92,.43),(.43,.92),(-.43,.92),(-.92,.43),(-.92,-.43)]
    for level in range(1,124):
        lo,hi=hlevel(level-1),hlevel(level);th=hi-lo;im=(lo+hi)/2
        f=max(201,stage(hi))
        if level<=106:
            concrete=Mesh();r=radius(im)
            corehalf=min(16.45,.458*r-.08)
            if level>72:corehalf=min(corehalf,12.95)
            wall=1.1 if level<=42 else .76
            for side in (-1,1):
                for axis in (0,1):
                    # A genuine open shaft, subdivided around lift lobby doors and broad walls.
                    for u,v in ((-corehalf,-4.7),(-2.99,3.1),(4.85,corehalf)):
                        if v<=u:continue
                        xi,yi=(side*corehalf,(u+v)/2) if not axis else ((u+v)/2,side*corehalf)
                        sx,sy=(wall,v-u) if not axis else (v-u,wall)
                        rect=[local_xy(xi+a*sx/2,yi+b*sy/2,z) for z in (lo,hi) for b in (-1,1) for a in (-1,1)]
                        concrete.group(rect,[(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5),(4,5,7,6)],d['fresh concrete'])
                    # lintel across the two hall openings
                    for u in (-3.83,3.97):
                        xi,yi=(side*corehalf,u) if not axis else (u,side*corehalf)
                        sx,sy=(wall,1.76) if not axis else (1.76,wall)
                        rect=[local_xy(xi+a*sx/2,yi+b*sy/2,z) for z in (hi-.8,hi) for b in (-1,1) for a in (-1,1)]
                        concrete.group(rect,[(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5),(4,5,7,6)],d['fresh concrete'])
            for u,v in columns:
                w=interp(level,[(1,3.50),(38,2.8),(71,2.0),(103,1.35),(106,1.15)])
                x=radius(im)*u;y=radius(im)*v
                rect=[local_xy(x+a*w/2,y+b*w/2,z) for z in (lo,hi) for b in (-1,1) for a in (-1,1)]
                concrete.group(rect,[(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5),(4,5,7,6)],d['fresh concrete'])
            concrete.object(c,'Tower structure | core and eight mega-columns L%03d'%level,max(200,f-8))
        steel=Mesh();rim=[pt(hi-.15,i,-.73) for i in range(0,N,4)]
        lower=[(x,y,z-.27) for x,y,z in rim]
        steel.group(lower+rim,[tuple(range(len(rim),2*len(rim)))]+[(i,(i+1)%len(rim),(i+1)%len(rim)+len(rim),i+len(rim)) for i in range(len(rim))],d['exposed slab edge'])
        for j in range(0,N,8):
            a=pt(hi-.51,j,-.97);b=pt(hi-.51,j+8,-.97)
            steel.bar(a,b,.185,d['rolled steel'],4,smooth=False)
            u=Vector((a[0],a[1],0));u*=.55
            steel.bar((u.x,u.y,hi-.40),a,.19,d['rolled steel'],4,smooth=False)
        steel.object(c,'Floor system | L%03d slab and perimeter girders'%level,f)
        if 72<=level<=106:
            pillars=Mesh()
            for j in range(0,N,7):
                a=pt(lo,j,-1);b=pt(hi,j,-1)
                pillars.bar(a,b,.29,d['rolled steel'],4,smooth=False)
            pillars.object(c,'Hotel | perimeter posts L%03d'%level,max(201,f-3))
        if level in [39,40,41,42,72,73,74,75,76,104,105,106]:
            belt=Mesh()
            for j in range(0,N,7):
                a=pt(lo+.15,j,-1.23);b=pt(hi-.2,j+7,-1.23)
                belt.bar(a,b,.32,d['rolled steel'],4,smooth=False)
                belt.bar(pt(hi-.2,j,-1.23),pt(lo+.15,j+7,-1.23),.31,d['rolled steel'],4,smooth=False)
            belt.object(c,'Outrigger and belt truss | L%03d'%level,f)
        if level in range(3,123,3):
            form=Mesh();r=radius(hi);ch=min(16.45,r*.458)
            next_cycle=stage(hlevel(min(123,level+3)))
            for side in (-1,1):
                for axis in (0,1):
                    def xyz(k,n,z):
                        return local_xy(k,side*(ch+n),z) if not axis else local_xy(side*(ch+n),k,z)
                    for j in range(11):
                        a=-ch+j*2*ch/11;b=a+2*ch/11-.07
                        form.face([xyz(a,.41,hi-.36),xyz(b,.41,hi-.36),xyz(b,.41,hi+3.2),xyz(a,.41,hi+3.2)],d['form orange'])
                        form.bar(xyz(a,.43,hi-.70),xyz(a,.43,hi+3.8),.074,d['safety yellow'],6)
                        form.face([xyz(a,.24,hi-2.22),xyz(b,.24,hi-2.22),xyz(b,1.46,hi-2.22),xyz(a,1.46,hi-2.22)],d['mud steel'])
                        form.bar(xyz(a,1.47,hi-2.22),xyz(a,1.47,hi-.95),.041,d['safety yellow'],7)
                        form.bar(xyz(a,.25,hi-3.21),xyz(a,1.43,hi-2.18),.061,d['rolled steel'],6)
                    for o,z in ((.45,hi+3.66),(1.45,hi-1.00),(1.45,hi-1.50)):
                        form.bar(xyz(-ch,o,z),xyz(ch,o,z),.051,d['safety yellow'],7)
            for i in range(0,N,2):
                z=hi-.17
                a0=pt(z,i,.54);b0=pt(z,i+2,.54)
                form.face((a0,b0,plus(b0,(0,0,1.25)),plus(a0,(0,0,1.25))),d['blue net'])
                form.bar(plus(a0,(0,0,1.26)),plus(b0,(0,0,1.26)),.045,d['safety yellow'],6)
                if i%4==0:form.bar(pt(z,i,-.05),plus(a0,(0,0,1.38)),.052,d['rolled steel'],6)
            # Temporary formwork climbs one floor in a cycle, continuously from
            # the last installation to the next. Shutters never detach spatially.
            ob=form.object(c,'Climbing screens | ACS and edge platforms L%03d'%level,max(202,f-4),min(571,max(f-3,next_cycle-4)))
            for fr,z in ((max(202,f-4),0),(max(f-3,next_cycle-5),hlevel(min(123,level+2))-hi)):
                ob.location=(0,0,z);ob.keyframe_insert('location',frame=fr)

def facade(c,d):
    # Folded vertical fins, horizontal transoms, narrow opaque bands and a genuine
    # seam with recessed dark panels; pane colours repeat in locally correlated runs.
    for level in range(1,124):
        lo,hi=hlevel(level-1),hlevel(level)
        go=max(215,skin_time(hi))
        b=Mesh();frame=Mesh()
        clamped=max(lo,0)
        for j in range(N):
            phi=tau*(j+.5)/N
            def pol(z,s,off=0):return perimeter(z,tau*(j+s)/N,off)
            seam_shift=-.39*(1-min(1,(lo+hi)*.5/515))**1.25
            gap=min(abs(((phi-t-seam_shift+pi)%tau)-pi) for t in (WEST,EAST))
            rng=Random(70159+level*919+j*127)
            glass=d['glass'][((j//4)*7+(level//5)*3+(j//19)+rng.choice((0,0,0,1)))%len(d['glass'])]
            # Occupancy belongs to short groups of neighbouring rooms on one floor.
            # Interior luminaires are narrow strips behind the silver outlines.
            nr=Random(17337+level*8801+(j//3)*613)
            illumin=nr.random() < (.20 if 76<=level<=101 else .38)
            if level in (40,41,73,74,105,106):illumin=False
            ix=(j//3+level*2)%len(d['window'])
            if gap<.06:glass=d['seam']
            split=lo+(hi-lo)*(.23 if 76<=level<=101 else .17)
            def quad(z0,z1,o,mat,a=.009,bx=.991):
                b.face((pol(z0,a,o),pol(z0,bx,o),pol(z1,bx,o),pol(z1,a,o)),mat)
            quad(lo+.045,max(split,lo+.36),-.012,d['spandrel'] if gap>.06 else d['seam'])
            quad(max(split,lo+.36)+.018,hi-.055,-.012,glass)
            if illumin and gap>.068:
                lamp_low=split+.21*(hi-split)
                lamp_top=lamp_low+(.19 if level>=75 else .12)*(hi-lo)
                quad(lamp_low,lamp_top,-.0009,d['window'][ix],.105,.86)
                if (j+level)%4==0:quad(lamp_top+.10,lamp_top+.18,-.0009,d['window'][ix],.155,.79)
            if level in (40,41,73,74,105,106,121) and gap>.07:
                for t in (1,2,3,4,5):
                    z=lo+(hi-lo)*t/6
                    frame.face((pol(z,0,.105),pol(z,1,.105),pol(z+.115,1,.09),pol(z+.115,0,.09)),d['mullion'])
            frame.face((pol(lo+.012,0,.028),pol(lo+.012,1,.028),pol(lo+.102,1,.045),pol(lo+.102,0,.045)),d['mullion'])
            # Aluminium cap and two tapered return faces produce narrow highlights,
            # whereas vision glass stays slightly behind the daylight surface.
            thick=.155 if j%2==0 else .063
            if gap<.066:thick*=.61
            width=.053 if j%2==0 else .019
            for za,zb in ((lo+.067,hi-.04),):
                a=pol(za,-width,.016);b1=pol(za,0,thick);cc=pol(za,width,.019)
                aa=pol(zb,-width,.016);bb=pol(zb,0,thick);ccc=pol(zb,width,.019)
                frame.face((a,b1,bb,aa),d['fin'] if gap>.06 else d['seamlight'])
                frame.face((b1,cc,ccc,bb),d['mullion'])
            if gap<.07 and level%4==0:
                frame.face((pol(lo+.18,.05,.03),pol(lo+.18,.95,.03),pol(lo+.36,.95,.03),pol(lo+.36,.05,.03)),d['seamlight'])
        b.object(c,'Curtain wall | L%03d vision units and spandrels'%level,go)
        frame.object(c,'Curtain wall | L%03d profiled fins and transoms'%level,go)
    # Outward flared lobby fascia read in the KPF sectional elevations. Offices
    # above it regain the main square footprint. Ground glazing sits behind.
    pl=Mesh()
    for s in (-1,1):
        for j in range(30):
            x0=-38+j*76/30;x1=x0+76/30-.026
            for side in (0,1):
                def f(u,h,off):return local_xy((u if not side else s*off),(s*off if not side else u),h)
                pl.face((f(x0,.06,38.8),f(x1,.06,38.8),f(x1,8.4,36.6),f(x0,8.4,36.6)),d['glass'][(j+side)%6])
                pl.bar(f(x0,.06,38.9),f(x0,8.43,36.7),.066,d['mullion'],7)
                pl.bar(f(x0,8.44,36.7),f(x1,8.44,36.7),.09,d['fin'],7)
    pl.object(c,'Lobby | splayed glazing, canopy fascias',710)

def column_height(p):
    # Both crown tips end on a slightly curved parapet. The slit is open all
    # the way across the roof, rather than dark paint on a closed cone.
    return 554.45+.55*abs(cos(p))

def tube_mouth(mesh,start,end,r,wall,d):
    a=Vector(start);b=Vector(end);axis=(b-a).normalized();u=axis.orthogonal().normalized();v=axis.cross(u)
    n=52;rows=[]
    for center,radius_here in [(a,r),(b-axis*.014,r),(b,r-.012),(b,r-wall+.008),(b-axis*.011,r-wall),(a,r-wall)]:
        rows.extend(tuple(center+radius_here*(u*cos(tau*j/n)+v*sin(tau*j/n))) for j in range(n))
    for k,material in enumerate([d['primer'],d['flange'],d['flange'],d['flange'],d['mud steel']]):
        points=rows[k*n:(k+2)*n]
        mesh.group(points,[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],material,True)
    mesh.face(rows[-n:],d['mud steel'])

def crown(c,d):
    levels=[434.6,449.9,465.25,480.0,494.9,509.0,520.6,531.2,541.0,548.5,555.0]
    for k,(z0,z1) in enumerate(zip(levels,levels[1:])):
        seg=Mesh()
        # Eight nodes on each full transfer ring. Slant-struts join staggered
        # ring nodes; ties wrap the perimeter and stop at the crown opening.
        for j in range(8):
            i=j*14+(7 if k%2 else 0)
            p=pt(z0,i,-.99)
            for delta in (-7,7):
                tu=tau*(i+delta/2)/N
                if not cross_limit((z0+z1)*.5,tu) or (z0>=514 and not cross_limit(z0,tau*i/N)):continue
                q=pt(z1,i+delta,-1)
                rr=.305 if z0<=514.25 else .216
                seg.bar(p,q,rr,d['rolled steel'],16)
                # Tube couplers are proud of the leg to catch grazing light.
                a,b=mix(p,q,.024),mix(p,q,.044)
                seg.bar(a,b,rr+.038,d['flange'],18)
                seg.bar(mix(p,q,.477),mix(p,q,.486),rr+.018,d['flange'],18)
                seg.bar(mix(p,q,.950),mix(p,q,.968),rr+.030,d['flange'],18)
        for dz in (0,.43):
            z=min(z0+dz,555)
            for i in range(0,N,4):
                if not cross_limit(z,tau*(i+2)/N):continue
                seg.bar(pt(z,i,-1),pt(z,i+4,-1),.15 if dz==0 else .068,d['rolled steel'],8)
        seg.object(c,'Diagrid | paired diagonals and collar ring %02d'%k,stage(z1))
    hero_z=520.6;anchor=pt(hero_z,56,-1)
    direction=(-.789,-.614,0.0)
    radial=Vector((anchor[0],anchor[1],0)).normalized()
    tang=Vector((-radial.y,radial.x,0))
    A=Vector(anchor)
    def lab(x,y,z):return tuple(A+tang*x+radial*y+Vector((0,0,z)))
    assembl=Mesh()
    # Replace the local mounting fixture seen in Kim's shop and installation
    # photographs: thick steel table, actual fit-up guides, welded sloping stubs.
    for z in (-.25,-.075):
        pts=[lab(x,y,z) for x,y in ((-1.17,-.84),(1.12,-.84),(1.12,.75),(-1.17,.75))]
        vv=pts+[plus(q,(0,0,.095)) for q in pts]
        assembl.group(vv,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],d['primer'])
    for side in (-1,1):
        p=lab(.16*side,-.06,0);q=lab(1.18*side,-.27,2.3)
        tube_mouth(assembl,p,q,.31,.062,d)
        # Weld beads and heat tint stay registered with the circumferential joint.
        vec=(Vector(q)-Vector(p)).normalized();u=vec.orthogonal().normalized();v=vec.cross(u)
        for k in range(32):
            th=k*tau/32
            e0=Vector(p)+vec*.23+.311*(u*cos(th)+v*sin(th))
            th+=tau/32
            e1=Vector(p)+vec*.23+.311*(u*cos(th)+v*sin(th))
            assembl.bar(e0,e1,.0105,d['flange'],6)
        for t in (.04,.11,.55,.82):
            a=mix(p,q,t-.008);b=mix(p,q,t+.008)
            assembl.bar(a,b,.321,d['flange'],30)
        for y in (-.36,.32):
            uv=[lab(side*.20,y,.0),lab(side*1.02,y,.0),lab(side*.38,y,.55)]
            assembl.face(uv,d['primer']);assembl.face([plus(v,tuple(radial*.026)) for v in uv],d['primer'])
    # Grated maintenance landing under the fixture, framed back to the ring.
    for xx in (-1.24,0.,1.24):
        assembl.bar(lab(xx,-1.5,-.4),lab(xx,.88,-.28),.072,d['flange'],4,smooth=False)
    for i in range(31):
        xx=-1.24+i*.081
        assembl.bar(lab(xx,-1.37,-.288),lab(xx,.84,-.278),.018,d['rolled steel'],4,smooth=False)
    for sx in (-1,1):
        for sy in (-1,1):
            tip=lab(sx*.88,sy*.55,-.08)
            assembl.bar(tip,plus(tip,(0,0,.22)),.052,d['flange'],10)
            assembl.bar(plus(tip,(0,0,.105)),plus(tip,(0,0,.158)),.081,d['mud steel'],6,smooth=False)
    assembl.object(c,'Crown connection | gussets, witness welds, four guides',563)
    # The lifted 2.4m upper member remains parallel to the stub throughout fit-up.
    p,q=lab(1.18,-.27,2.3),lab(2.51,-.53,5.36)
    lift=Mesh();tube_mouth(lift,p,q,.308,.061,d)
    lift.bar(p,mix(p,q,.013),.319,d['flange'],36)
    lift.bar(mix(p,q,.94),mix(p,q,.949),.316,d['flange'],36)
    ob=lift.object(c,'Diagrid splice | incoming upper steelwork',572)
    for f,v in [(572,(.63,-.21,3.60)),(583,(.46,-.14,2.60)),(606,(.07,-.01,.38)),(618,(.0,0,.025)),(624,(0,0,0))]:
        ob.location=v;ob.keyframe_insert('location',frame=f)
    rig=Mesh()
    pick=mix(p,q,.81);top=plus(pick,(-.12,.02,3.05))
    for k in (-1,1):
        rig.bar(plus(pick,(0,k*.31,0)),top,.019,d['mud steel'],10)
        rig.bar(plus(pick,(0,k*.31,0)),plus(pick,(0,k*.31,.11)),.054,d['safety yellow'],8)
    rig.bar(top,plus(top,(0,0,28)),.026,d['mud steel'],9)
    rope=rig.object(c,'Crane | loaded sling locked to incoming chord',572,626)
    rope.parent=ob
    guard=Mesh()
    for x in (-3.8,-2.2,-.6,1.0,2.6,4.2):
        guard.bar(lab(x,1.73,-1.2),lab(x,1.73,-.14),.027,d['safety yellow'],8)
    for z in (-.14,-.69):guard.bar(lab(-3.9,1.73,z),lab(4.3,1.73,z),.033,d['safety yellow'],8)
    guard.face([lab(-4,1.8,-1.19),lab(4.4,1.8,-1.19),lab(4.4,-.8,-1.19),lab(-4,-.8,-1.19)],d['mud steel'])
    guard.object(c,'Steel erection | access grate and temporary guardrail',562,679)
    # Crown ribs are discrete folded screens letting sky through. The inboard
    # edge posts and the two banks of stiffeners bound the open central split.
    upper=[514.25,519,524,529,534,539,544,549,555]
    for k,(z0,z1) in enumerate(zip(upper,upper[1:])):
        b=Mesh()
        for j in range(N):
            t=tau*j/N;t1=tau*(j+1)/N;t_mid=(t+t1)/2
            if not cross_limit((z0+z1)/2,t_mid):continue
            hot=d['lanternlight'] if j%4!=1 else d['fin']
            outer=.17 if j%2==0 else .06
            w=.22 if j%2==0 else .16
            def edge(z,n,o):return perimeter(z,tau*(j+n)/N,o)
            zend=column_height(t) if z1==555 else z1
            patches=[(edge(z0,-w,-.11),edge(z0,0,outer),edge(zend,0,outer),edge(zend,-w,-.11),hot),
                     (edge(z0,0,outer),edge(z0,w,-.11),edge(zend,w,-.11),edge(zend,0,outer),d['mullion'])]
            for a,bb,cc,dd,mm in patches:b.face((a,bb,cc,dd),mm)
            if k<2:
                b.face((edge(z0,.22,-.18),edge(z0,.78,-.18),edge(zend,.78,-.18),edge(zend,.22,-.18)),d['glass'][(j//6)%6])
            if j%3==0:
                a=pt(z0,j,-1.4);e=pt(zend,j,-1.4)
                b.bar(a,e,.083,d['rolled steel'],8)
                b.bar(a,pt(zend,j,-.21),.061,d['mullion'],8)
        for h in [z0+.20,z0+.33]:
            for j in range(0,N,2):
                if cross_limit(h,tau*(j+1)/N):
                    b.bar(pt(h,j,-.45),pt(h,j+2,-.45),.066,d['fin'],7)
        b.object(c,'Lantern | ventilated silver fins %02d'%k,min(788,skin_time(z1)))
    for side in (-1,1):
        spine=Mesh()
        for end in (-1,1):
            for i in range(len(upper)-1):
                z0,z1=upper[i],upper[i+1]
                def sidepoint(z):
                    n=interp(z,[(514,0),(522,1.65),(537,2.5),(555,2.80)])
                    t=(pi/2 if side==1 else 3*pi/2)+end*n/max(radius(z),1)
                    return perimeter(z,t,-.10)
                a,b=sidepoint(z0),sidepoint(z1)
                spine.bar(a,b,.20,d['lanternlight'],9)
                spine.bar(plus(a,(-.17,-.14,0)),plus(b,(-.17,-.14,0)),.10,d['mullion'],8)
        spine.object(c,'Lantern | paired slot edge frames '+str(side),781)
    caution=Mesh()
    for i in (0,56):
        p=pt(554.65,i,-.62)
        caution.bar(p,plus(p,(0,0,.30)),.085,d['rolled steel'],8)
        caution.bar(plus(p,(0,0,.24)),plus(p,(0,0,.35)),.094,d['red beacon'],12)
    caution.object(c,'Crown | two aviation beacons',786)
    return tuple(A)

def cranes(c,d):
    for index,(dx,dy) in enumerate(((-8.8,-2.3),(7.7,5.4))):
        unit=Mesh()
        for a in (-.79,.79):
            for b in (-.79,.79):unit.bar((a,b,-22),(a,b,16),.093,d['safety yellow'],7)
        for y in range(-22,16,2):
            for a in (-.79,.79):
                unit.bar((a,-.79,y),(-a,-.79,y+2),.060,d['safety yellow'],6)
                unit.bar((-.79,a,y),(-.79,-a,y+2),.060,d['safety yellow'],6)
        yaw=.52 if not index else -1.75
        def crane(x,y,z):return (x*cos(yaw)-y*sin(yaw),x*sin(yaw)+y*cos(yaw),z)
        length=32 if not index else 24
        for side in (-.95,.95):
            unit.bar(crane(-8,side,14.7),crane(length,side,22.5),.078,d['safety yellow'],7)
            unit.bar(crane(-8,side,16.5),crane(length,side,22.8),.072,d['safety yellow'],7)
        for i in range(-7,length,2):
            z=14.8+(i+7)*.19
            unit.bar(crane(i,-.95,z),crane(i+1.8,.95,z+.36),.058,d['safety yellow'],6)
            unit.bar(crane(i,-.95,z+.24),crane(i+1.8,-.95,z+1.3),.058,d['safety yellow'],6)
        unit.box(crane(-7.2,0,15.7),(3.0,2.2,2.7),d['fresh concrete'])
        unit.box(crane(1.2,.8,15.6),(1.2,1.26,2.2),d['safety yellow'])
        unit.bar(crane(0,0,26.6),crane(length,0,22.5),.048,d['mud steel'],7)
        unit.bar(crane(0,0,26.6),crane(-7,0,15.4),.055,d['mud steel'],7)
        unit.bar(crane(0,0,15),crane(0,0,26.6),.11,d['safety yellow'],7)
        hook=crane(length*.71,0,14.8+(length*.71+7)*.19)
        unit.bar(hook,plus(hook,(0,0,-13.8)),.027,d['mud steel'],7)
        unit.box(plus(hook,(0,0,-14)),(.48,.47,.56),d['safety yellow'])
        ob=unit.object(c,'Climbing tower crane | %02d'%(index+1),205,757+index*7)
        for f,z in PROGRESS[1:]+[(752,555)]:
            # Above roof the equipment operated from inside the mechanical floors.
            ob.location=(dx*(.28 if z>=520 else 1.0),dy*(.34 if z>=520 else 1.0),min(z+6,531)-4*index);ob.keyframe_insert('location',frame=f)
        ob.location=(dx,dy,3.0);ob.keyframe_insert('location',frame=205)

def build_tower(scene):
    """Build a single chronological tower and return its collection and camera anchors."""
    root=subcoll(scene.collection,'Lotte World Tower | 2010–2017')
    matz=materials()
    foundation(subcoll(root,'01 | piles, mat, rebar and wet concrete'),matz)
    tower_structure(subcoll(root,'02 | superstructure and climbing formwork'),matz)
    facade(subcoll(root,'03 | unitised curtain wall and continuous reflective fins'),matz)
    anchor=crown(subcoll(root,'04 | diagrid, splice study and roof lantern'),matz)
    cranes(subcoll(root,'05 | temporary tower cranes'),matz)
    root['Reference']='KPF Lotte World Tower; LERA; Lee Byeong-gu and Kim Jong-ho, MIDAS SQUARE 24.'
    root['Height above datum, m']=555.0
    root['Close steel node position']=anchor
    root['Mat study position']=(-18.15,-20.05,-11.1)
    root['Period']='Before the visitor Sky Bridge installed in 2020.'
    scene.frame_set(1)
    return dict(collection=root,joint=anchor,foundation=(-18.15,-20.05,-11.1))
