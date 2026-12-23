"""Metre-scale street, housing and Magic Island set dressing on surveyed Jamsil footprints."""
import json
from math import atan2, ceil, cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

from jamsil import Batch, ccw, read_asset, shader, weather_mat
from photography import interpolate, socket_keys
from site_works import Parts, gate


ASSETS = Path(__file__).resolve().parents[1]/'assets'/'location_craft'
GROUP = 'On location | Songpa-daero and Seokchon shore'
UP = Vector((0,0,1))


def palette():
    result={}
    def tone(key, lo, hi=None, scale=.5, rough=.69, metal=.0, lum=0, emitter=None):
        name='Songpa | '+key
        material=weather_mat(name,lo,hi,scale,rough,metal) if hi else shader(name,lo,rough,metal)[0]
        bs=material.node_tree.nodes['Principled BSDF']
        if lum:
            bs.inputs['Emission Color'].default_value=(*(emitter or lo),1)
            socket_keys(bs.inputs['Emission Strength'],[(1,0),(791,0),(861,lum*.30),(901,lum),(1152,lum),
                                                         (1153,0),(1488,0),(1489,lum),(1584,lum)])
        result[key]=material
    tone('granite',(.23,.227,.212),(.40,.366,.30),40,.75)
    tone('stone',(.12,.125,.118),(.23,.224,.198),18,.85)
    tone('joint',(.044,.043,.042),(.082,.077,.070),7,.92)
    tone('dust',(.087,.06,.039),(.151,.121,.077),3,.93)
    tone('corten',(.07,.055,.039),(.144,.107,.066),4,.62,.26)
    tone('black',(.016,.018,.019),rough=.75)
    tone('rail',(.21,.219,.192),rough=.31,metal=.67)
    tone('warm',(.72,.65,.49),rough=.39,lum=2.1,emitter=(1,.61,.30))
    tone('opal',(.41,.47,.43),rough=.44,lum=.82,emitter=(.89,.75,.53))
    tone('amber',(.46,.20,.043),rough=.45,lum=1.05,emitter=(1,.44,.10))
    tone('glass',(.043,.084,.095),rough=.17,metal=.47)
    tone('sash',(.132,.154,.150),rough=.47,metal=.55)
    tone('stone sill',(.28,.282,.241),(.397,.385,.323),5,.70)
    tone('concrete',(.205,.211,.193),(.37,.369,.31),2,.75)
    tone('wood',(.10,.054,.028),(.22,.146,.077),2,.73)
    tone('roof',(.084,.080,.061),(.175,.147,.096),2,.71,.17)
    tone('slate',(.06,.121,.121),(.16,.225,.20),1.4,.55,.26)
    tone('plaster',(.30,.262,.189),(.55,.493,.352),1,.82)
    tone('rose',(.22,.162,.118),(.54,.363,.265),1,.80)
    tone('tin',(.32,.36,.35),(.58,.613,.573),1.7,.53,.40)
    tone('ride enamel',(.46,.47,.42),(.68,.66,.57),2.2,.50,.17,.05,(.64,.59,.46))
    tone('drill',(.039,.068,.074),rough=.83)
    tone('stripe',(.61,.58,.43),rough=.65)
    tone('blue',(.013,.063,.21),(.031,.174,.42),1.8,.34,.27)
    tone('seat',(.057,.091,.108),rough=.88)
    tone('lens',(.67,.72,.65),rough=.21,lum=.4,emitter=(.94,.91,.74))
    tone('red lens',(.27,.015,.009),rough=.25,lum=.7,emitter=(1,.012,.004))
    tone('ochre',(.29,.223,.044),(.46,.347,.072),7,.77)
    tone('traffic',(.052,.073,.069),rough=.47,metal=.28)
    tone('leaf',(.057,.070,.039),(.112,.128,.061),7,.79)
    tone('petal',(.27,.198,.177),(.51,.416,.371),8,.75)
    return result


class Lane:
    def __init__(self,a,b):
        self.o=Vector((*a,0));self.t=Vector((b[0]-a[0],b[1]-a[1],0)).normalized()
        self.n=Vector((-self.t.y,self.t.x,0));self.az=atan2(self.t.y,self.t.x)
    def p(self,u,v,z):
        pt=self.o+self.t*u+self.n*v;pt.z=z;return pt
    def cube(self,q,x,y,z,w,d,h,material):
        pt=self.p(x,y,z)
        q.box(pt.x,pt.y,z,w,d,h,material,self.az)
    def face(self,q,u1,u2,offset,z1,z2,m):
        q.face([self.p(u1,offset,z1),self.p(u2,offset,z1),self.p(u2,offset,z2),self.p(u1,offset,z2)],m)


def stop_and_walk(col,m):
    # Tangent of the surveyed southbound six-lane carriageway. The hotel-side
    # pavement lies west of this line. The bus stop is visible from the core shot.
    lane=Lane((-178.5,-15.1),(-112.1,-119.4))
    pt=json.loads((ASSETS/'landmarks.json').read_text())['bus_stop']
    stop=(Vector((*pt,0))-lane.o).dot(lane.t)
    panel=Batch();metal=Parts()
    rand=Random(890)
    paving=[m['stone'],m['granite']]
    for i in range(-9,70):
        u=i*2.08
        lane.cube(panel,u,-15.27,-.143,2.076,10.5,.218,m['joint'])
        lane.cube(panel,u,-10.17,.058,2.048,.38,.147,m['granite'])
        # Sawn slabs have individual joints and a gentle pavement crossfall.
        for row in range(9):
            v=-10.61-row*.903
            for j in (-.514,.514):
                x=u+j+(.511 if row%2 else 0)
                lane.cube(panel,x,v,.074+row*.0021,1.019,.892,.052,
                          paving[1] if rand.random()<.24 else paving[0])
        if i%7==2:
            lane.cube(panel,u,-10.71,.129,.64,.33,.021,m['black'])
            for k in range(11):lane.cube(panel,u-.282+.056*k,-10.71,.149,.016,.299,.009,m['rail'])
    # Cast iron surrounds are seated in the kerb-side paving. Adjacent street
    # trees share the scene's early-season crown meshes.
    trunks=[]
    for idx,u in enumerate(range(-7,134,12)):
        if abs(u-stop)<7 or 79<u<91:continue
        v=-12.04
        if idx==7:continue
        lane.cube(panel,u,v,.135,1.74,1.69,.031,m['corten'])
        lane.cube(panel,u,v,.158,1.47,1.42,.014,m['dust'])
        for g in range(6):
            for s in (-1,1):
                lane.cube(panel,u-.63+g*.25,v+s*.50,.168,.048,.39,.016,m['black'])
        trunks.append((lane.p(u,v,.167),idx))
    # Glazed, open shelter. The glass and its narrow metal frame sit on the
    # same three datum pads; from across the aisle one can see through it.
    u=stop
    for d in (-2.8,0,2.8):
        lane.cube(panel,u+d,-13.72,.149,.25,.25,.105,m['stone'])
        lane.cube(panel,u+d,-13.72,.249,.075,.11,2.47,m['sash'])
    glaze=shader('Songpa | clear shelter safety glass',(.69,.74,.70),.095,.00)[0]
    bs=glaze.node_tree.nodes['Principled BSDF'];bs.inputs['Transmission Weight'].default_value=.98
    bs.inputs['IOR'].default_value=1.46
    for d in (-1.40,1.40):
        lane.cube(panel,u+d,-13.70,.55,2.62,.018,1.96,glaze)
        for z in (.98,1.026):lane.face(panel,u+d-1.20,u+d+1.20,-13.665,z,z+.021,m['stripe'])
    lane.cube(panel,u,-12.91,2.713,6.28,2.01,.12,m['sash'])
    lane.cube(panel,u,-12.94,2.817,6.32,2.07,.044,m['stone sill'])
    lane.cube(panel,u,-13.07,2.694,5.85,.073,.018,m['opal'])
    for v in (-13.43,-13.32,-13.21):lane.cube(panel,u,v,.54,4.71,.090,.075,m['wood'])
    for x in (-1.83,1.83):lane.cube(panel,u+x,-13.31,.15,.09,.26,.42,m['sash'])
    lane.cube(panel,u+3.94,-11.33,.14,.078,.085,2.63,m['sash'])
    lane.cube(panel,u+3.94,-11.32,1.56,.58,.12,.91,m['traffic'])
    lane.cube(panel,u+3.94,-11.24,1.70,.49,.013,.61,m['opal'])
    for n in range(5):lane.cube(panel,u+3.94,-11.222,1.79+n*.073,.29+.056*(n%2),.015,.019,m['glass'])
    for i in range(7):
        x=u-1.78+i*.59
        lane.cube(panel,x,-10.72,.143,.58,.39,.019,m['ochre'])
        for a in range(4):
            for b in range(3):
                c=lane.p(x-.205+a*.139,-10.83+.113*b,.164)
                metal.rod(c,c+UP*.017,.026,m['ochre'],8,.022)
    panel.finish(col,'Songpa-daero | granite footway, gully gratings and Jamsil Hotel stop')
    metal.obj('Jamsil bus stop | tactile warning studs',col)
    variants=sorted([me for me in bpy.data.meshes if me.name.startswith('Spring tree survey variant')],key=lambda me:me.name)
    for pos,idx in trunks:
        if not variants:break
        ob=bpy.data.objects.new('Songpa-daero | plane in an iron grate',variants[idx%min(4,len(variants))])
        col.objects.link(ob);ob.location=pos
        h=1.07+(idx%3)*.071;ob.scale=(h*.91,h,h);ob.rotation_euler.z=idx*2.39996
    return lane,stop


def bus(col,lane,stop,m):
    q=Parts()
    # The body loft has rounded corners, a swept windscreen, body-colour pillars
    # and real wheel arches, open below the sill on both faces.
    side=1.238
    for sign in (-1,1):
        y=side*sign
        contour=[(-5.38,.57),(-4.18,.57)]
        for cx in (-3.05,3.34):
            if cx>0:contour.append((cx-.72,.56))
            for j in range(13):
                a=pi-j*pi/12;contour.append((cx+.70*cos(a),.56+.70*sin(a)))
        contour.extend(((5.25,.54),(5.39,.85),(5.39,1.41),(-5.37,1.41)))
        q.prism(contour,y-.040,y+.040,m['blue'])
        q.box((-.08,y,1.405),(10.88,.06,.103),m['stripe'])
        q.prism([(-5.38,1.48),(5.40,1.48),(5.19,2.82),(4.84,2.99),(-5.27,2.98),(-5.39,2.78)],y-.025,y+.025,m['glass'])
        for x in (-5.25,-4.03,-2.90,-1.86,-.80,.27,1.34,2.51,3.65,4.58):
            q.box((x,y+sign*.046,2.205),(.042,.038,1.47),m['sash'])
        q.box((-.15,y+sign*.047,2.514),(10.32,.026,.032),m['sash'])
        q.box((-.10,y+sign*.019,2.965),(10.53,.094,.124),m['blue'])
        for k,x in enumerate((-4.66,-3.53,-2.33,-1.22,-.26,.78,1.85,3.07,4.08)):
            # Recessed ventilation/transom panes turn towards the bright sky;
            # each component retains a small gap and a rubber gasket.
            z=.028*(k%3);bright=m['glass'] if k%3 else m['sash']
            q.add([(x-.388,y+sign*.052,2.56+z),(x+.389,y+sign*.052,2.56+z),
                   (x+.389,y-sign*.054,2.862),(x-.388,y-sign*.054,2.862)],[(0,1,2,3)],bright)
        # Wheel and hub assembly. Doors face the outer curb.
        for x in (-3.05,3.34):
            q.rod((x,y-sign*.22,.564),(x,y+sign*.065,.564),.533,m['black'],32)
            q.rod((x,y+sign*.068,.564),(x,y+sign*.087,.564),.34,m['sash'],26)
            q.rod((x,y+sign*.090,.564),(x,y+sign*.120,.564),.126,m['rail'],20)
            for i in range(8):
                a=tau*i/8
                b=Vector((x+.205*cos(a),y+sign*.09,.564+.205*sin(a)))
                q.rod(b,b+Vector((0,sign*.016,0)),.027,m['black'],7)
    q.box((-.05,0,1.35),(10.68,2.38,.235),m['blue'])
    q.box((0,0,.55),(8.72,1.84,.30),m['black'])
    q.box((-.12,0,2.94),(10.46,2.45,.125),m['tin'])
    for x,w in ((-2.2,2.60),(1.05,1.30)):
        q.box((x,0,3.056),(w,1.61,.136),m['tin'])
        for j in range(8):q.box((x-w*.40+j*(w*.11),0,3.127),(.033,1.28,.012),m['sash'])
    q.box((5.365,0,1.07),(.125,2.37,.70),m['blue'])
    front=[(5.413,-1.16,1.48),(5.413,1.16,1.48),(5.170,1.13,2.78),(5.170,-1.13,2.78)]
    q.add(front,[(0,1,2,3)],m['glass']);q.rod((5.409,0,1.49),(5.172,0,2.784),.023,m['sash'])
    q.box((5.171,0,2.828),(.042,2.06,.15),m['black'])
    for i in range(31):
        if (i*13)%9<4:continue
        q.box((5.196,-.62+i*.041,2.829),(.013,.022,.044),m['amber'])
    for sign in (-1,1):
        y=sign*.84
        q.box((5.438,y,1.056),(.022,.42,.101),m['lens'])
        q.box((-5.39,y,1.02),(.033,.30,.173),m['red lens'])
        q.rod((4.92,sign*1.22,2.60),(5.02,sign*1.48,2.47),.023,m['black'])
        q.box((5.03,sign*1.50,2.35),(.074,.10,.235),m['black'])
        q.rod((5.421,sign*.19,1.52),(5.322,sign*.84,1.90),.014,m['black'],7)
    q.add([(-5.40,-1.19,.58),(-5.40,1.19,.58),(-5.38,1.18,2.8),(-5.38,-1.18,2.8)],[(0,1,2,3)],m['blue'])
    q.box((-5.421,0,2.13),(.036,2.14,.92),m['glass'])
    for x in (-1.18,4.45):
        for ofs in (-.29,.29):
            q.box((x+ofs,-1.299,1.63),(.54,.033,1.78),m['sash'])
            q.box((x+ofs,-1.323,1.83),(.45,.017,1.30),m['glass'])
    ob=q.obj('Songpa-daero | low-floor blue trunk bus',col)
    ob.rotation_euler.z=lane.az
    for frame,u in ((201,stop+10.5),(235,stop+12),(267,stop+18.4),(305,stop+30)):
        ob.location=lane.p(u,-8.31,.018);ob.keyframe_insert('location',frame=frame)
    interpolate(ob);gate(ob,201,305)
    return ob


def edge_box(batch, edge, along, off, base, w, d, h, mat):
    pos=edge.p(along,-off,base)
    batch.box(pos.x,pos.y,base,w,d,h,mat,edge.az)


def island(col,data,land,m):
    # The default block-wide residential window plates on the island imply
    # apartments. Replace their material on the actual survey faces before
    # fitting park masonry and a habitable series of doors, bays and eaves.
    mesh=bpy.data.objects['Jamsil | surveyed footprints, apartment slabs and commercial blocks'].data
    local={i:(kind,h,ccw(poly)) for i,kind,h,stage,poly in data['buildings']
           if -333<sum(p[0] for p in poly)/len(poly)<-141 and -488<sum(p[1] for p in poly)/len(poly)<-310}
    from jamsil import in_ring
    blocks={oid:(kind,h,poly) for oid,(kind,h,poly) in local.items()
            if oid==1216011528 or in_ring(sum(x for x,y in poly)/len(poly),sum(y for x,y in poly)/len(poly),land['outline'])}
    # Map the face by its exact endpoints, avoiding the aggregate object's
    # overlapping bounds with the opposite-shore Lotte Department Store.
    def edgekey(a,b):return tuple(sorted(((round(a[0],1),round(a[1],1)),(round(b[0],1),round(b[1],1)))))
    edges={edgekey(a,b):oid for oid,(_,h,poly) in blocks.items() for a,b in zip(poly,poly[1:]+poly[:1])}
    slots={}
    for n in ('plaster','rose','wood','stone'):
        slots[n]=len(mesh.materials);mesh.materials.append(m[n])
    for f in mesh.polygons:
        if abs(f.normal.z)>.1 or len(f.vertices)!=4:continue
        a,b=(mesh.vertices[i].co for i in f.vertices[:2]);id=edges.get(edgekey(a,b))
        if id is not None:f.material_index=slots[('plaster','rose','plaster','stone')[id%4]]
    roofs=Batch();fac=Batch();tim=Parts()
    for oid,(kind,h,poly) in blocks.items():
        rnd=Random(oid);key=('plaster','rose','plaster','stone')[oid%4]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            e=Lane(a,b);L=hypot(b[0]-a[0],b[1]-a[1])
            if L<1.5:continue
            for z,dh,depth,mat in ((.04,.6,.19,'stone'),(.60,.17,.29,'granite'),(h-.59,.34,.27,'wood'),(h-.20,.24,.49,'roof')):
                edge_box(fac,e,L*.5,depth*.5,z,L+.08,depth,dh,m[mat])
            count=floor(L/3.9)
            if not count:continue
            for bidx in range(count):
                x=L*(bidx+.5)/count;wid=min(2.32,L/count*.70)
                edge_box(fac,e,x,.11,.8,wid+.28,.19,2.79,m['wood'])
                edge_box(fac,e,x,.22,.92,wid,.04,2.49,m['glass'])
                edge_box(fac,e,x,.28,1.08,.057,.06,2.36,m['sash'])
                edge_box(fac,e,x,.28,2.76,wid,.06,.08,m['wood'])
                edge_box(fac,e,x,.30,.82,wid+.24,.48,.12,m['stone sill'])
                if h>11 and L>5:
                    for k in range(max(1,round((h-5)/4))):
                        z=4.86+k*3.45
                        if z>h-2.5:continue
                        edge_box(fac,e,x,.12,z,wid*.75,.21,1.81,m['wood'])
                        edge_box(fac,e,x,.251,z+.09,wid*.64,.04,1.59,m['glass'])
                        edge_box(fac,e,x,.26,z-.075,wid*.84,.49,.19,m['granite'])
                if L>10:
                    edge_box(fac,e,L*bidx/count+.16,.22,.71,.19,.34,max(2.,h-1.3),m['wood'])
            if L<7:continue
            # Pitched slate or folded bronze overhang, clipped independently
            # to each historic footprint; the dark underside faces the lake.
            en=m['slate'] if oid%4 else m['roof'];w=min(3.2,L*.14)
            roof=[e.p(0,-.66,h+.025),e.p(L,-.66,h+.025),e.p(L,w,h+w*.68),e.p(0,w,h+w*.68)]
            roofs.face(roof,en)
            roof2=[e.p(0,-.64,h-.14),e.p(L,-.64,h-.14),e.p(L,-.66,h+.025),e.p(0,-.66,h+.025)]
            roofs.face(roof2,m['wood'])
            for j in range(1,ceil(L/1.45)):
                xx=j*1.45
                if xx>L:continue
                tim.rod(e.p(xx,-.67,h+.075),e.p(xx,w,h+w*.68+.07),.033,m['sash'],5)
    fac.finish(col,'Magic Island | ground-floor arcades, rubbed plaster and deep window sills')
    roofs.finish(col,'Magic Island | pitched roof skirts and weathered valleys')
    tim.obj('Magic Island | standing seams on stepped park roofs',col)
    return len(blocks)


def rail_and_gyro(col,loc,m):
    q=Parts();path=[Vector((*v,0)) for v in loc['monorail']]
    cum=0.
    def z(i):return 7.7+1.05*sin(i*.85*tau)
    for a,b in zip(path,path[1:]):
        length=(b-a).length;ray=(b-a).normalized();n=Vector((-ray.y,ray.x,0))
        nextpos=cum+length
        za=z(cum/550);zb=z(nextpos/550)
        qa=a+UP*za;qb=b+UP*zb
        for off,w,dep,mat in ((0,1.16,.71,'concrete'),(0,.71,.18,'rail')):
            down=(-dep if mat=='concrete' else .023)
            pts=[p+n*k*w*.5+UP*(down+up*dep) for up in (0,1) for p in (qa,qb) for k in (-1,1)]
            q.add(pts,[(0,1,3,2),(4,6,7,5),(0,2,6,4),(1,5,7,3)],m[mat])
        for side in (-1,1):
            q.rod(qa+n*(side*.74)+UP*.57,qb+n*(side*.74)+UP*.57,.044,m['rail'],7)
        for d in range(ceil(cum/5)*5,ceil(nextpos/5)*5,5):
            t=(d-cum)/length;pos=a.lerp(b,t);height=za+(zb-za)*t
            for side in (-1,1):
                v=pos+n*side*.74;q.rod(v+UP*(height-.05),v+UP*(height+.58),.028,m['sash'],6)
            if d%15==0:
                q.rod(pos+UP*.03,pos+UP*(height-.88),.46,m['concrete'],10,.37)
                q.box(pos+UP*(height-.84),(1.70,1.60,.45),m['stone'])
            if d%5==0:
                q.rod(pos-n*.76+UP*(height-.02),pos+n*.76+UP*(height-.02),.096,m['sash'],6)
        cum=nextpos
    q.obj('Magic Island | surveyed elevated World Monorail, columns and edge walkways',col)
    x,y=loc['gyro'];o=Vector((x,y,.10));mast=Parts();r=1.79
    mast.rod(o+UP*.25,o+UP*64.1,r,m['ride enamel'],28,r*.82)
    for s in range(4):
        az=s*pi/2+.22;v=Vector((cos(az),sin(az),0));j=Vector((-sin(az),cos(az),0))
        mast.rod(o+v*(r+.02)+UP*.70,o+v*(r*.82+.02)+UP*63.9,.117,m['sash'],9)
        for h in (3.2,10.2,17.2,24.2,31.2,38.2,45.2,52.2,59.2):
            mast.rod(o+v*(r*(1-h*.0028))+j*.35+UP*h,o+v*(r*(1-h*.0028))-j*.35+UP*h,.055,m['rail'],7)
    for z0,z1,r1,r2,mat in ((62.8,63.4,3.12,3.64,'sash'),(63.4,66.7,3.64,3.64,'tin'),(66.7,67.15,3.72,3.23,'stone sill'),(67.15,67.8,3.23,1.56,'slate'),(67.8,69.6,.065,.045,'rail')):
        mast.rod(o+UP*z0,o+UP*z1,r1,m[mat],8,r2)
    for a in range(8):
        an=tau*a/8
        p=o+Vector((3.63*cos(an),3.63*sin(an),0))
        mast.rod(p+UP*63.5,p+UP*66.6,.043,m['sash'],6)
    # The open passenger ring catches the skyline around the pale shaft.
    ring=Parts()
    for i in range(40):
        a=tau*i/40;b=tau*(i+1)/40;head=Vector((cos(a),sin(a),0));tail=Vector((cos(b),sin(b),0))
        for r0,dz,th,mat in ((3.66,-.22,.13,'black'),(3.83,1.63,.115,'rail'),(4.43,.18,.093,'ochre')):
            ring.rod(head*r0+UP*dz,tail*r0+UP*dz,th,m[mat],7)
        v=head*4.04
        ring.rod(v-UP*.40,v+UP*.67,.18,m['seat'],7)
        ring.rod(v+UP*.69,(head*3.44)+UP*1.43,.081,m['ochre'],7)
        ring.rod(v+UP*.1,head*3.32+UP*.11,.102,m['black'],7)
    mast.obj('Magic Island | pale octagonal-capped Gyro Drop shaft',col)
    ob=ring.obj('Magic Island | open gondola ring with 40 separate seat profiles',col)
    for f,h in ((1,31),(378,31),(379,26.5),(480,30.),(791,36.),(1489,22.),(1584,22.)):
        ob.location=o+UP*h;ob.keyframe_insert('location',frame=f)
    interpolate(ob)


def occupied_blocks(col,data,m):
    slabs=Batch();cornices=Batch();stores=Batch();nblocks=0
    for oid,kind,h,stage,p in data['buildings']:
        if stage:continue
        cx=sum(x for x,y in p)/len(p);cy=sum(y for x,y in p)/len(p)
        near=(-705<cx<595 and -575<cy<480)
        apartment=(kind=='apartments' and h>31 and ((near and oid%4==0) or oid in (730009515,730009520,839947888)))
        selected=oid in (801844454,169795596,606461831,606461832,521481565)
        retail=(kind in ('office','masonry') and 7.4<h<25 and -560<cx<530 and -720<cy<450
                and oid%7==0 and (cy>30 or cx>355 or cy<-590))
        if not (selected or apartment or retail):continue
        poly=ccw(p);r=Random(oid);nblocks+=1
        for a,b in zip(poly,poly[1:]+poly[:1]):
            L=hypot(b[0]-a[0],b[1]-a[1]);edge=Lane(a,b)
            if L<6.2:continue
            if retail:
                count=max(1,round(L/5.85))
                for j in range(count):
                    u=(j+.5)*L/count;wi=min(8.1,L/count-.20)
                    fascia=r.choice(('wood','slate','rose','drill','stone sill'))
                    edge_box(stores,edge,u,.185,.25,wi,.29,2.85,m['black'])
                    edge_box(stores,edge,u,.35,.38,wi-.28,.055,2.60,m['glass'])
                    for frac in (-.31,-.05,.27):
                        edge_box(stores,edge,u+wi*frac,.41,.29,.070,.10,2.81,m['sash'])
                    edge_box(stores,edge,u,.42,2.77,wi-.16,.14,.14,m['sash'])
                    edge_box(stores,edge,u,.46,3.04,wi,.68,.66,m[fascia])
                    edge_box(stores,edge,u,.63,.07,wi,.88,.20,m['granite'])
                    if r.random()<.48:edge_box(stores,edge,u,.69,2.99,wi*.68,.061,.042,m['warm'])
                continue
            if selected and oid==801844454:
                # Sigma Tower, 1996. Large corner piers and narrow recessed
                # glazed ribbons break up the photographed flat default face.
                for u in (.37,L-.37):
                    edge_box(slabs,edge,u,.28,.22,.77,.63,h-.28,m['stone sill'])
                groups=max(1,round(L/6.7))
                for j in range(1,groups):
                    edge_box(slabs,edge,L*j/groups,.21,4.43,.42,.50,h-7.9,m['sash'])
                for n in range(3,30):
                    z=h*n/30
                    edge_box(slabs,edge,L*.50,.17,z,L-.9,.50,.23,m['stone'])
                edge_box(cornices,edge,L*.50,.32,h-1.9,L+.42,.82,.91,m['stone sill'])
                continue
            if selected:
                for z in (4.1,h*.52,h-4.1,h-.39):
                    edge_box(cornices,edge,L*.5,.17,z,L,.58,.29,m['sash'])
                continue
            if L<11:continue
            n=max(1,round(L/8.9));stories=max(2,round(h/3.13))
            front=edge.n.y>.24 or edge.n.x>.70
            for j in range(n):
                u=(j+.5)*L/n;w=min(6.84,L/n-1.10)
                if w<2.2:continue
                edge_box(slabs,edge,u-w*.5,.255,2.70,.25,.62,h-3.61,m['concrete'])
                edge_box(slabs,edge,u+w*.5,.255,2.70,.25,.62,h-3.61,m['concrete'])
                for level in range(1,stories):
                    z=h*level/stories
                    if front:
                        edge_box(slabs,edge,u,.39,z,w,.93,.161,m['stone sill'])
                    if level%4==3 and j%3==1:
                        edge_box(slabs,edge,u+w*.27,.37,z+.3,.72,.62,.49,m['stone'])
                edge_box(cornices,edge,u,.50,h-.08,w+.56,1.03,.30,m['concrete'])
    slabs.finish(col,'Jamsil housing | apartment balcony floors, end piers and service bays')
    cornices.finish(col,'Jamsil | deep parapet caps and recessed office ribbons')
    stores.finish(col,'Jamsil streets | inset shop windows, entrance steps and narrow awnings')
    return nblocks


def lowered_old_traffic(scene):
    # Retire only coarse automobiles in the filmed foreground. All existing
    # traffic elsewhere and its lights are retained, including the mixer.
    ob=bpy.data.objects.get('Jamsil | traffic silhouettes and headlamps')
    if not ob:return
    group=ob.vertex_groups.new(name='Old curbside vehicles at filmed stop')
    idx=[v.index for v in ob.data.vertices if -178<v.co.x<-83 and -145<v.co.y<-45]
    if idx:
        group.add(idx,1,'REPLACE');mask=ob.modifiers.new('Transport at the hotel curb','MASK')
        mask.vertex_group=group.name;mask.invert_vertex_group=True
        for f,on in ((1,False),(200,False),(201,True),(305,True),(306,False)):
            for k in ('show_render','show_viewport'):
                setattr(mask,k,on);mask.keyframe_insert(k,frame=f)


def civil_lights(col,data,m):
    q=Parts();poly=ccw(data['lake']);carry=0.
    for a,b in zip(poly,poly[1:]+poly[:1]):
        e=Lane(a,b);length=hypot(b[0]-a[0],b[1]-a[1])
        # Far north bank and east-bank curve face the south and west cameras.
        # Luminaries sit on the land side, and shade the lens from above.
        for d in range(ceil(carry/31)*31,ceil((carry+length)/31)*31,31):
            u=d-carry;foot=e.p(u,-2.76,-.07)
            if foot.y<-320 and foot.x<110:continue
            if 145<foot.x<238 and -330<foot.y<-242:continue
            pole=foot+UP*3.22
            q.rod(foot,foot+UP*.24,.17,m['stone'],12)
            q.rod(foot+UP*.11,pole,.061,m['traffic'],12,.041)
            q.rod(pole,e.p(u,-2.13,3.15),.04,m['sash'],8)
            top=e.p(u,-2.09,3.10);q.rod(top,top+UP*.09,.209,m['traffic'],12,.171)
            q.rod(top-UP*.048,top,.166,m['warm'],12,.201)
            if d%93==0:
                light=bpy.data.lights.new('Bank | warm park lantern',type='POINT');light.color=(1,.68,.41)
                light.shadow_soft_size=.23
                for f,en in ((1,0),(791,0),(880,11),(901,36),(1152,36),(1153,0),(1488,0),(1489,36),(1584,36)):
                    light.energy=en;light.keyframe_insert('energy',frame=f)
                ob=bpy.data.objects.new('Songpanaru Park | warm pool across the water',light);col.objects.link(ob)
                ob.location=top-UP*.28
        carry+=length
    q.obj('Songpanaru | low cut-off luminaires on the measured retaining bank',col)


def winter_prom_branch(mesh,ground,h,seed,bark,twig):
    rng=Random(seed)
    ox,oy=ground;o=Vector((ox,oy,.095))
    def run(p,head,length,radius,depth):
        direction=head.normalized()
        drift=Vector((rng.uniform(-.18,.18),rng.uniform(-.18,.18),rng.uniform(-.07,.09)))
        mid=p+(direction+drift*.46)*length*.42
        end=p+(direction+drift)*length
        axis=(end-p).normalized()
        u=axis.orthogonal().normalized();v=axis.cross(u)
        num=12 if radius>.06 else 7 if radius>.018 else 4
        rr=[(.87+.18*rng.random()) for _ in range(num)]
        points=[]
        for center,ratio,roll in ((p,1.,0),(mid,.81,.03),(end,.57,.067)):
            for j,k in enumerate(rr):
                a=tau*j/num+roll
                points.append(center+radius*ratio*k*(u*cos(a)+v*sin(a)))
        faces=[(j,(j+1)%num,(j+1)%num+num,j+num) for j in range(num)]
        faces += [tuple(i+num for i in f) for f in faces]
        mesh.add(points,faces,bark if depth>=2 else twig,True)
        if depth:
            # Trained, spreading limbs diverge at brown knots. Lateral shoots
            # extend from both the tip and a point behind the fork.
            yaw=atan2(direction.y,direction.x)
            for j in range(3 if depth>=3 else 2):
                az=yaw+(-1 if j%2 else 1)*rng.uniform(.27,1.13)+(pi*.87 if j==2 else 0)
                vert=max(.11,min(1.,direction.z+rng.uniform(-.43,.25)))
                heading=Vector((cos(az),sin(az),vert))
                spot=end if j==0 else mid.lerp(end,rng.uniform(.40,.95))
                run(spot,heading,length*rng.uniform(.54,.75),radius*(.48 if j==0 else .40),depth-1)
    lean=Vector((rng.uniform(-.34,.34),rng.uniform(-.25,.25),0))
    p=[o+UP*(h*z)+lean*k for z,k in ((0,0),(.135,.2),(.28,.9),(.40,1.55),(.53,1.90))]
    rr=[.19,.148,.116,.086,.052]
    for i in range(4):mesh.rod(p[i],p[i+1],rr[i],bark,14,rr[i+1]+.002)
    for n in range(7):
        idx=1 if n<2 else 2 if n<4 else 3
        start=p[idx].lerp(p[idx+1],rng.random())
        a=tau*n/7+.42+rng.uniform(-.39,.34)
        run(start,Vector((cos(a),sin(a),rng.uniform(.41,1.21))),h*rng.uniform(.27,.38),
            (.076 if n<4 else .056)*rng.uniform(.92,1.07),4)
    # Rounded root flares emerge through the jointed paving to ground the trunk.
    for j in range(7):
        a=tau*j/7+.21
        bottom=o+Vector((.49*cos(a),.49*sin(a),.015))
        mesh.rod(bottom,o+UP*.25,.037,bark,9,.11)


def winter_promenade(scene,col,m):
    # Slim-trunk winter crowns for the December-completion cut. Original
    # street tree instances return automatically for both spring night shots.
    old=bpy.data.objects['Winter waterfront | jointed granite, timber seats, lamps, bicycles and bare elms']
    roots=bpy.data.objects['Seokchon | winter promenade foreground']
    barkslot=next(i for i,mat in enumerate(old.data.materials) if mat.name.endswith('/ bark'))
    indices={idx for face in old.data.polygons if face.material_index==barkslot for idx in face.vertices}
    vg=old.vertex_groups.new(name='Original near winter trees')
    vg.add(list(indices),1.,'REPLACE')
    mask=old.modifiers.new('Replace nearest winter tree profiles','MASK');mask.vertex_group=vg.name;mask.invert_vertex_group=True
    center=roots.matrix_world.translation
    count=0
    for ob in scene.objects:
        if not ob.name.startswith('Park and street |'):continue
        if (ob.location-center).xy.length<38:
            for attr in ('hide_render','hide_viewport'):
                for fr,show in ((1,False),(790,False),(791,True),(900,True),(901,False)):
                    setattr(ob,attr,show);ob.keyframe_insert(attr,frame=fr)
            count+=1
    bark=weather_mat('Songpa | fissured winter bark',(.039,.028,.021),(.161,.118,.085),9.4,.90)
    t=bark.node_tree;sh=t.nodes['Principled BSDF']
    uv=t.nodes.new('ShaderNodeTexCoord');sv=t.nodes.new('ShaderNodeVectorMath');sv.operation='MULTIPLY'
    t.links.new(uv.outputs['Object'],sv.inputs[0]);sv.inputs[1].default_value=(4.4,4.4,.37)
    no=t.nodes.new('ShaderNodeTexNoise');t.links.new(sv.outputs[0],no.inputs[0]);no.inputs['Scale'].default_value=12.;no.inputs['Detail'].default_value=3.6
    bump=t.nodes.new('ShaderNodeBump');t.links.new(no.outputs[0],bump.inputs['Height']);bump.inputs['Distance'].default_value=.017
    bump.inputs['Strength'].default_value=.50;t.links.new(bump.outputs[0],sh.inputs['Normal'])
    twig=m['wood'];q=Parts();hard=Batch()
    for u,v,h,seed in ((-26.2,-2.9,5.9,105),(-11.8,-3.35,6.7,38),(12.2,-3.7,6.5,212),(29.3,-3.7,6.8,189)):
        winter_prom_branch(q,(u,v),h,seed+2016,bark,twig)
        hard.box(u,v,.091,1.69,1.53,.014,m['dust'])
        for j in (-1,1):
            hard.box(u+j*.873,v,.089,.095,1.78,.092,m['stone'])
            hard.box(u,v+j*.824,.089,1.80,.079,.092,m['stone'])
    # The promenade has radial jointed stone rather than a featureless plinth.
    for pick,(a,b) in enumerate(((-33.8,-13.5),(-10.5,10.7),(13.7,27.0))):
        for i in range(ceil(a/1.18),ceil(b/1.18)):
            x=i*1.18
            for j in range(8):
                y=-.70-.68*j
                hard.box(x+(j%2)*.54,y,.091,1.166,.668,.008,m['stone'] if (i*3+j)%13==2 else m['granite'])
    w=q.obj('Seokchon east lake | bifurcating winter boughs, bark and root flares',col,roots);gate(w,791,900)
    closest=min((ob for ob in scene.objects if ob.name.startswith('Park and street |')),
                key=lambda o:(o.location-Vector((199.0,-293.0,0))).length)
    hero=Parts()
    winter_prom_branch(hero,(0,0),6.05,2424,bark,twig)
    hero_obj=hero.obj('Seokchon east lake | near winter trunk and high lateral spray',col)
    hero_obj.location=(closest.location.x-3.78,closest.location.y-2.18,0)
    hero_obj.rotation_euler.z=1.91;gate(hero_obj,791,900)
    surf=hard.finish(col,'Seokchon east lake | granite running bond and inset root beds')
    surf.parent=roots;gate(surf,791,900)
    return count


def apply(scene):
    if bpy.data.collections.get(GROUP):raise RuntimeError('Songpa location detail is already installed')
    keep=scene.frame_current
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    data=read_asset('jamsil-osm.json.gz')
    loc=json.loads((ASSETS/'landmarks.json').read_text())
    m=palette()
    lane,stop=stop_and_walk(col,m);bus(col,lane,stop,m);lowered_old_traffic(scene)
    forms=island(col,data,{'outline':data['island']},m)
    rail_and_gyro(col,loc,m)
    blocks=occupied_blocks(col,data,m);civil_lights(col,data,m)
    col['Seasonal foreground trees']=winter_promenade(scene,col,m)
    col['Place']='Projected survey of Songpa-daero, Jamsil and Seokchon Lake. Transit movement, materials and occupancy are reconstructions.'
    col['Surveyed island footprints']=forms;col['Detailed residential, retail and office footprints']=blocks
    col['World Monorail alignment']='OSM way 351408690';col['Gyro Drop']='OSM node 2676374361; open since 1998.'
    scene.frame_set(keep)
    return col
