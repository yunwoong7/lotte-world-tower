"""Temporary architectural set dressing for the foundations: machines, trailers and working lights.
Positions and vehicle actions are staged. Equipment is built in metre-scale local coordinates.
"""
from math import sin,cos,pi,tau
from random import Random
import bpy
from mathutils import Vector

class Parts:
    def __init__(self):
        self.v=[];self.f=[];self.ms=[];self.ix=[];self.s=[]
    def add(self,v,f,mat,smooth=False):
        if mat not in self.ms:self.ms.append(mat)
        offset=len(self.v);mi=self.ms.index(mat);self.v.extend(tuple(q) for q in v)
        for face in f:self.f.append(tuple(offset+i for i in face));self.ix.append(mi);self.s.append(smooth)
    def box(self,c,dim,m):
        x,y,z=c;a,b,h=[q/2 for q in dim]
        vs=[(x+i*a,y+j*b,z+k*h) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        self.add(vs,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],m)
    def rod(self,a,b,r,m,n=12,r2=None):
        a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.orthogonal().normalized();v=axis.cross(u).normalized()
        vs=[c+rad*(cos(i*tau/n)*u+sin(i*tau/n)*v) for c,rad in [(a,r),(b,r if r2 is None else r2)] for i in range(n)]
        self.add(vs,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,True)
        self.add(vs,[tuple(reversed(range(n))),tuple(range(n,2*n))],m)
    def prism(self,poly,y0,y1,m):
        n=len(poly);vs=[(x,y,z) for y in (y0,y1) for x,z in poly]
        self.add(vs,[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m)
    def obj(self,name,col,parent=None):
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f)
        for m in self.ms:me.materials.append(m)
        me.polygons.foreach_set('material_index',self.ix);me.polygons.foreach_set('use_smooth',self.s);me.update()
        ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.parent=parent;return ob

def mat(name,rgb,rough,metal=0,emission=0):
    m=bpy.data.materials.new('Site works | '+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    sh=m.node_tree.nodes.get('Principled BSDF');sh.inputs['Base Color'].default_value=(*rgb,1)
    sh.inputs['Roughness'].default_value=rough;sh.inputs['Metallic'].default_value=metal
    if emission:sh.inputs['Emission Color'].default_value=(*rgb,1);sh.inputs['Emission Strength'].default_value=emission
    return m

def gate(o,a,b):
    for f,v in ((1,True),(max(1,a-1),True),(a,False),(b,False),(b+1,True)):
        for k in ('hide_render','hide_viewport'):
            setattr(o,k,v);o.keyframe_insert(data_path=k,frame=f)

def excavator(col,m,loc,ang,first,last,phase):
    root=bpy.data.objects.new('Tracked excavator | slew pivot',None);col.objects.link(root);root.location=loc;root.rotation_euler.z=ang
    q=Parts()
    for sign in (-1,1):
        y=sign*1.35
        # Steel shoes follow a two-sprocket track, with separate guide rollers and cleats.
        q.box((-.22,y,.50),(3.6,.56,.51),m['rubber'])
        for x in (-1.75,-.95,-.17,.65,1.32):q.rod((x,y-.29,.53),(x,y+.29,.53),.42,m['oil'],14)
        for endpoint in (-1.75,1.35):
            for k in range(10):
                a=tau*k/10;q.box((endpoint+.48*cos(a),y,.55+.43*sin(a)),(.19,.63,.11),m['track'])
        for n in range(18):
            x=-1.72+n*.18
            for z in (.087,1.012):q.box((x,y,z),(.142,.64,.11),m['track'])
    q.box((-.22,0,1.0),(3.3,2.72,.32),m['oil'])
    q.obj('Drive sprockets and shoes',col,root)
    head=bpy.data.objects.new('Machine house',None);col.objects.link(head);head.parent=root
    for f,rz in [(first,phase-.21),(first+27,phase+.15),(first+63,phase-.10),(last,phase+.26)]:
        head.rotation_euler.z=rz;head.keyframe_insert('rotation_euler',frame=f)
    q=Parts();q.rod((0,0,1.06),(0,0,1.23),1.21,m['track'],24)
    q.box((-.55,0,1.68),(3.73,2.64,.90),m['ochre'])
    q.box((-1.53,0,2.07),(1.22,2.6,.69),m['ochre'])
    cab=[(-.78,2.05),(.69,2.05),(.67,3.40),(.34,3.83),(-.72,3.83)]
    q.prism(cab,-1.26,-.33,m['frame'])
    glass=[(-.66,2.48),(.52,2.48),(.52,3.35),(.27,3.69),(-.66,3.69)]
    q.prism(glass,-1.275,-1.266,m['glass'])
    q.rod((-.12,-1.285,2.48),(-.12,-1.285,3.71),.026,m['frame'],8)
    q.box((-1.64,.46,2.49),(.77,.88,.065),m['oil'])
    for j in range(9):q.rod((-2.00,.08+j*.092,2.534),(-1.32,.08+j*.092,2.534),.017,m['track'],6)
    q.rod((-1.73,.95,2.4),(-1.73,.95,3.14),.062,m['oil'])
    for sy in (-1.335,1.335):q.box((-.6,sy,1.67),(1.5,.012,.18),m['stripe'])
    q.obj('Diesel house and glazed cabin',col,head)
    boom=bpy.data.objects.new('Bucket boom pivot',None);col.objects.link(boom);boom.parent=head;boom.location=(.66,.28,1.91)
    q=Parts();q.prism([(0,-.22),(2.54,2.75),(4.21,2.92),(4.40,3.14),(2.61,3.39),(2.14,3.11),(-.11,.15)],-.29,.29,m['ochre'])
    for y in (-.33,.33):
        q.rod((.16,y,.28),(1.82,y,2.36),.125,m['ochre']);q.rod((1.82,y,2.36),(2.4,y,3.02),.067,m['chrome'])
        q.rod((3.4,y*.68,3.05),(4.30,y*.68,3.23),.056,m['oil'],8)
    q.obj('Articulated boom and cylinder barrels',col,boom)
    for f,a in [(first,.05),(first+25,-.06),(first+56,.16),(last,.07)]:
        boom.rotation_euler.y=a;boom.keyframe_insert('rotation_euler',frame=f)
    stick=bpy.data.objects.new('Dipper and bucket',None);col.objects.link(stick);stick.parent=boom;stick.location=(4.24,0,3.03)
    q=Parts();q.prism([(-.20,.15),(.21,.28),(.82,-2.52),(.51,-3.18),(.31,-3.15),(.42,-2.68)],-.21,.21,m['ochre'])
    q.rod((-.13,0,.16),(.55,0,-2.40),.092,m['ochre']);q.rod((.52,0,-2.20),(.43,0,-3.02),.055,m['chrome'])
    q.prism([(.40,-2.90),(.75,-3.02),(1.11,-3.35),(.92,-3.83),(.12,-4.0),(-.60,-3.74),(.02,-3.69),(.27,-3.48)],-.49,.49,m['mud'])
    for j in range(5):q.rod((-.39,-.45+j*.22,-3.77),(-.67,-.45+j*.22,-3.84),.06,m['track'],5,.025)
    q.obj('Shovel plates and teeth',col,stick)
    for f,a in [(first,-.17),(first+25,.09),(first+56,-.28),(last,-.14)]:
        stick.rotation_euler.y=a;stick.keyframe_insert('rotation_euler',frame=f)
    for ob in root.children_recursive:gate(ob,first,last)
    gate(root,first,last)

def mixer(col,m,loc,ang):
    q=Parts();q.box((-.10,0,.91),(7.90,1.72,.36),m['frame'])
    for x in (-2.58,-1.42,2.76):
        for side in (-1,1):
            p=side*1.0
            q.rod((x,p-.18,.58),(x,p+.18,.58),.545,m['rubber'],24)
            q.rod((x,p-.195,.58),(x,p+.195,.58),.286,m['chrome'],20)
    cab=[(1.72,1.01),(3.85,1.01),(3.86,2.44),(3.52,3.06),(1.78,3.06)]
    q.prism(cab,-1.16,1.16,m['cream'])
    for sy in (-1,1):
        q.prism([(1.88,1.94),(3.67,1.94),(3.59,2.45),(3.42,2.91),(1.88,2.91)],sy*1.163,sy*1.17,m['glass'])
        q.rod((2.75,sy*1.18,1.95),(2.75,sy*1.18,2.9),.035,m['frame'])
    for sy in (-1,1):q.box((3.865,sy*.82,1.42),(.04,.36,.19),m['bulb'])
    q.box((3.87,0,1.57),(.05,1.07,.42),m['oil'])
    for j in range(5):q.box((3.905,0,1.42+.07*j),(.015,1.02,.026),m['chrome'])
    axis=Vector((-1,0,.18)).normalized();o=Vector((1.60,0,2.17))
    for a,b,r,r2 in [(0,.41,.66,1.0),(.41,1.10,1.0,1.21),(1.1,3.38,1.21,1.12),(3.38,4.55,1.12,.46)]:
        q.rod(o+axis*a,o+axis*b,r,m['cream'],32,r2)
    for start in (1.04,1.52,2.0):q.rod(o+axis*start,o+axis*(start+.13),1.216-(start-1.1)*.038,m['mint'],32,1.212-(start-1.1)*.038)
    q.prism([(-2.65,2.8),(-3.41,2.62),(-3.38,2.08),(-3.02,2.12),(-2.77,2.64)],-.46,.46,m['mud'])
    q.rod((-3.12,.20,2.42),(-3.96,1.1,1.26),.19,m['mud'],10,.14)
    ob=q.obj('Concrete delivery | drum, chute, tandem rear bogie',col);ob.location=loc;ob.rotation_euler.z=ang;gate(ob,64,210)
    return ob

def build_site(scene):
    col=bpy.data.collections.new('Temporary construction yard | interpreted');scene.collection.children.link(col)
    m={k:mat(k,c,r,a) for k,c,r,a in [('ochre',(.68,.275,.041),.48,.19),('mud',(.115,.084,.056),.75,.28),
       ('track',(.105,.118,.117),.56,.61),('frame',(.021,.035,.040),.48,.40),('rubber',(.019,.022,.021),.85,.03),('glass',(.050,.115,.141),.13,.46),
       ('oil',(.033,.048,.048),.50,.41),('chrome',(.4,.43,.42),.21,.83),('stripe',(.051,.048,.035),.59,.28),
       ('cream',(.72,.68,.56),.55,.24),('mint',(.138,.28,.26),.51,.33),('gravel',(.127,.113,.087),.90,0),
       ('bulb',(.82,.78,.65),.29,.20),('red',(.42,.051,.032),.51,.21),('asphalt',(.059,.057,.049),.89,.08)]}
    # A closer machine on the edge also gives the foundations a human-scale cue.
    excavator(col,m,(-27.3,-49.1,.16),.71,1,164,.22)
    excavator(col,m,(13.2,-7.8,-17.68),-2.4,1,38,-.35)
    mixer(col,m,(-39.5,-50.4,.12),.24)
    mixer(col,m,(-48.2,-53.2,.12),.24)
    q=Parts();rng=Random(71)
    for y in (-49.3,-48.6,-47.8):
        for k in range(12):
            x=-6+(k%5)*.072
            q.rod((x,y+(k%3)*.095,.15+(k//3)*.074),(x+10.5+rng.uniform(-.4,.4),y+(k%3)*.095,.15+(k//3)*.074),.045,m['mud'],8)
    for cx,cy in [(-51,-34),(-51,-21),(48,21)]:
        q.box((cx,cy,1.53),(5.2,10.3,2.86),m['cream']);q.box((cx,cy,3.02),(5.35,10.55,.18),m['mint'])
        for sy in range(3):
            yy=cy-3+3*sy
            q.box((cx-2.615,yy,1.81),(.09,1.62,.92),m['glass'])
            q.box((cx-2.67,yy,1.82),(.05,.036,.94),m['cream'])
    # Low gabions and site hoarding sit outside the modelled site excavation.
    for edge in (-1,1):
        for i in range(26):
            v=i*3.65-46
            if edge<0 and -45<v<-28:continue
            q.box((v,edge*44.9,.98),(3.55,.17,1.88),m['mint'] if i%3 else m['cream'])
            q.box((edge*44.9,v,.98),(.17,3.55,1.88),m['cream'])
    for x,y in [(-46,-44),(27,-45),(44,12),(-45,30)]:
        q.rod((x,y,.1),(x,y,7.5),.071,m['track'])
        q.box((x,y,7.44),(1.06,.30,.32),m['frame']);q.box((x,y-.151,7.42),(.83,.043,.234),m['bulb'])
    h=q.obj('Site | temporary cabins, stacked steel, hoarding and floodlight supports',col);gate(h,1,494)
    return col
