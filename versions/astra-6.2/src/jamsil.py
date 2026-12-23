"""Seokchon Lake and Jamsil, in metres east/north of Lotte World Tower.

Water, urban blocks and roads use OSM survey polygons. See research/jamsil.md
for acquisition dates and the distinction between the survey and 2017 staging.
"""
import bpy
import gzip
import json
import math
import random
from pathlib import Path
from mathutils import Vector, geometry

ASSETS=Path(__file__).resolve().parents[1]/'assets'/'cartography'
LAKE_Z=-2.40
PIT=43.51

def read_asset(file):
    return json.loads(gzip.decompress((ASSETS/file).read_bytes()))

def shader(name,col,rough=.65,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*col,1);n.inputs['Roughness'].default_value=rough;n.inputs['Metallic'].default_value=metal
    return m,n

def ramp(t,inp,stops,label):
    n=t.nodes.new('ShaderNodeValToRGB');n.label=label;r=n.color_ramp
    for a,(v,c) in enumerate(stops):
        e=r.elements[a] if a<2 else r.elements.new(v)
        e.position=v;e.color=(*c,1)
    t.links.new(inp,n.inputs['Fac']);return n.outputs['Color']

def texnoise(t,inp,scale,detail,label):
    n=t.nodes.new('ShaderNodeTexNoise');n.label=label;n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
    t.links.new(inp,n.inputs['Vector']);return n.outputs['Fac']

def weather_mat(name,lo,hi,scale=1,rough=.7,metal=0):
    m,p=shader(name,lo,rough,metal);t=m.node_tree
    coord=t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    ns=texnoise(t,coord,scale,3,'Non-uniform staining, in world metres')
    colors=ramp(t,ns,[(.13,lo),(.86,hi)],'Surface colour')
    t.links.new(colors,p.inputs['Base Color']);return m

def night_key(socket,bright):
    for f,v in ((1,0.),(774,0.),(822,bright*.16),(864,bright*.86),(895,bright),(1152,bright)):
        socket.default_value=v;socket.keyframe_insert(data_path='default_value',frame=f)

def light_mat(name,col,power,body=None,rough=.42,metal=.12):
    m,p=shader(name,body or tuple(c*.20 for c in col),rough,metal)
    p.inputs['Emission Color'].default_value=(*col,1);night_key(p.inputs['Emission Strength'],power);return m

class Batch:
    def __init__(self):
        self.v=[];self.faces=[];self.ids=[];self.materials=[];self._map={}
    def face(self,points,mat,rev=False):
        if mat not in self._map:self._map[mat]=len(self.materials);self.materials.append(mat)
        off=len(self.v);self.v.extend(points)
        inds=list(range(off,off+len(points)))
        self.faces.append(inds[::-1] if rev else inds);self.ids.append(self._map[mat])
    def box(self,x,y,z,w,d,h,mat,ang=0):
        co=math.cos(ang);si=math.sin(ang)
        def pos(a,b,c):return x+a*co-b*si,y+a*si+b*co,z+c
        poly=[pos(u*w/2,v*d/2,zv) for zv in (0,h) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.face([poly[n] for n in face],mat)
    def finish(self,col,name,stage=None):
        if not self.faces:return None
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.faces)
        for m in self.materials:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.ids);mesh.update()
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob)
        if stage:
            (start,end)=stage;ob.scale.z=.004;ob.keyframe_insert('scale',frame=start);ob.scale.z=1;ob.keyframe_insert('scale',frame=end)
            for f,v in ((1,True),(start-1,True),(start,False)):
                ob.hide_render=v;ob.keyframe_insert('hide_render',frame=f);ob.hide_viewport=v;ob.keyframe_insert('hide_viewport',frame=f)
        return ob

def dotpoly(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
def ccw(poly):return poly if dotpoly(poly)>0 else list(reversed(poly))
def cap(batch,poly,z,mat):
    if len(poly)<3:return
    p=ccw(poly);pts=[Vector((x,y,z)) for x,y in p]
    for ids in geometry.tessellate_polygon([pts]):
        batch.face([pts[i] for i in ids],mat)
def extrude(b,poly,base,height,wall,roof):
    p=ccw(poly);cap(b,p,height,roof)
    for (x,y),(u,v) in zip(p,p[1:]+p[:1]):
        b.face([(x,y,base),(u,v,base),(u,v,height),(x,y,height)],wall)

def flat_line(b,points,z,width,mat):
    if len(points)<2:return
    pts=[]
    for pt in points:
        if not pts or math.dist(pts[-1],pt)>.001:pts.append(pt)
    if len(pts)<2:return
    normals=[]
    for a,c in zip(pts,pts[1:]):
        dx,dy=c[0]-a[0],c[1]-a[1];L=math.hypot(dx,dy);normals.append((-dy/L,dx/L))
    edges=[]
    for i,(x,y) in enumerate(pts):
        a=normals[max(i-1,0)];c=normals[min(i,len(normals)-1)]
        nx,ny=a[0]+c[0],a[1]+c[1];length=math.hypot(nx,ny)
        if length<.1:nx,ny=c;length=1.
        nx/=length;ny/=length;weight=.5*width/max(.52,nx*c[0]+ny*c[1])
        edges.append(((x+nx*weight,y+ny*weight,z),(x-nx*weight,y-ny*weight,z)))
    for a,c in zip(edges,edges[1:]):b.face([a[0],a[1],c[1],c[0]],mat)

def var_palette(prefix,colors,rough,met=0):return [shader(prefix+' '+str(i+1),c,rough,met)[0] for i,c in enumerate(colors)]
def in_ring(x,y,pol):
    inside=False;j=len(pol)-1
    for i,(p,q) in enumerate(pol):
        u,v=pol[j]
        if ((q>y)!=(v>y)) and x<(u-p)*(y-q)/(v-q)+p:inside=not inside
        j=i
    return inside

def water_material():
    mat,bs=shader('Seokchon | wind ripples, reflected skyline and light trails',(.012,.038,.046),.095,.21)
    bs.inputs['IOR'].default_value=1.333;bs.inputs['Coat Weight'].default_value=.42;bs.inputs['Coat Roughness'].default_value=.072
    t=mat.node_tree;coord=t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    scale=t.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(.27,1.55,.7);t.links.new(coord,scale.inputs[0])
    drift=t.nodes.new('ShaderNodeVectorMath');drift.operation='ADD';t.links.new(scale.outputs[0],drift.inputs[0])
    for f,v in ((1,(0,0,0)),(1152,(.54,3.20,0))):
        drift.inputs[1].default_value=v;drift.inputs[1].keyframe_insert(data_path='default_value',frame=f)
    swell=texnoise(t,drift.outputs[0],.47,2.4,'Long oblique ripples')
    fcoord=t.nodes.new('ShaderNodeVectorMath');fcoord.operation='MULTIPLY';fcoord.inputs[1].default_value=(1.75,.62,1);t.links.new(drift.outputs[0],fcoord.inputs[0])
    fine=texnoise(t,fcoord.outputs[0],1.62,2.0,'Short capillary waves')
    first=t.nodes.new('ShaderNodeBump');first.inputs['Strength'].default_value=.44;first.inputs['Distance'].default_value=.085;t.links.new(swell,first.inputs['Height'])
    second=t.nodes.new('ShaderNodeBump');second.inputs['Strength'].default_value=.33;second.inputs['Distance'].default_value=.035
    t.links.new(first.outputs[0],second.inputs['Normal']);t.links.new(fine,second.inputs['Height']);t.links.new(second.outputs[0],bs.inputs['Normal'])
    tint=texnoise(t,coord,.022,2,'Lake sediment in shallow water')
    t.links.new(ramp(t,tint,[(.18,(.007,.022,.026)),(.8,(.022,.058,.064))],'Water body'),bs.inputs['Base Color']);return mat

def terrain(col,data):
    surf=Batch()
    ground=weather_mat('Jamsil | shaded urban ground and verge',(.061,.072,.057),(.13,.133,.105),.024,.94)
    for tri in data['ground_tri']:surf.face([(x,y,-.14) for x,y in ccw(tri)],ground)
    soil=weather_mat('Seokchon | wet retaining masonry',(.057,.067,.059),(.18,.176,.145),.9,.75)
    walk=weather_mat('Seokchon | aggregate waterfront paving',(.14,.15,.126),(.28,.27,.216),.63,.85)
    lip=shader('Seokchon | granite park edge',(.265,.263,.23),.76)[0]
    greens=var_palette('Seokchon | grass',[(.097,.124,.067),(.118,.137,.076),(.091,.118,.075),(.122,.157,.084)],.92)
    for oid,tri in data['park_tri']:
        surf.face([(x,y,-.096) for x,y in ccw(tri)],greens[oid%4])
    for outline in (data['lake'],data['island']):
        p=outline+[outline[0]]
        for (x,y),(u,v) in zip(p,p[1:]):
            surf.face([(x,y,-2.47),(u,v,-2.47),(u,v,-.11),(x,y,-.11)],soil)
        flat_line(surf,p,-.05,1.05,lip)
    surf.finish(col,'Jamsil | perforated land, parks and lake retaining shore')
    wb=Batch();lake=water_material()
    for tri in data['lake_tri']:wb.face([(x,y,LAKE_Z) for x,y in ccw(tri)],lake)
    for tri in data.get('han_tri',[]):wb.face([(x,y,-4.2) for x,y in ccw(tri)],lake)
    water=wb.finish(col,'Seokchon Lake and Han | OSM surveyed water')
    dem=read_asset('seoul-relief.json.gz');axis=dem['axis'];n=len(axis);z=dem['z'];verts=[];fac=[]
    for j,y in enumerate(axis):
        for i,x in enumerate(axis):
            blend=max(0,min(1,(math.hypot(x,y)-2200)/1800))
            alt=max(float(z[j][i]),-18)
            under=0 if not (-3950<x<3950 and -2760<y<3460) else -21.
            verts.append((x,y,min(-.21,under)*(1-blend)+(alt-7.)*blend))
            if i and j:fac.append((j*n+i-n-1,j*n+i-n,j*n+i,j*n+i-1))
    mesh=bpy.data.meshes.new('Metre-space Mapzen far relief');mesh.from_pydata(verts,[],fac);mesh.update()
    mm,nod=shader('Seoul | hazed remote hills',(.13,.155,.146),.95);t=mm.node_tree
    geo=t.nodes.new('ShaderNodeNewGeometry').outputs['Position'];nz=texnoise(t,geo,.013,3,'Broken hills')
    t.links.new(ramp(t,nz,[(.1,(.102,.113,.101)),(.85,(.167,.182,.151))],'Wooded high country'),nod.inputs['Base Color'])
    mesh.materials.append(mm);mesh.polygons.foreach_set('use_smooth',[True]*len(fac))
    ob=bpy.data.objects.new('Seoul basin | 42.7 km surveyed backdrop',mesh);col.objects.link(ob)
    return water

def roads(col,data):
    rb=Batch();lanes_b=Batch();by_type={}
    road=weather_mat('Jamsil | asphalt aggregate with broad reflections',(.025,.027,.028),(.07,.071,.065),.32,.53,.07)
    foot=weather_mat('Seokchon | park paths and bike lanes',(.16,.157,.127),(.25,.224,.175),.28,.84)
    curb=shader('Jamsil | storm-washed kerb',(.22,.21,.174),.81)[0]
    white=shader('Jamsil | worn lane markings',(.46,.455,.365),.69)[0];yellow=shader('Jamsil | yellow traffic separator',(.49,.33,.085),.68)[0]
    broad={'motorway':11.0,'trunk':11.,'primary':9.7,'secondary':8.4,'tertiary':6.1,'residential':5.1,'service':3.2,'living_street':4.1,'unclassified':4.1,'footway':2.2,'path':1.8,'pedestrian':3.1,'cycleway':2.3}
    for oid,typ,n,bridge,p in data['roads']:
        path=typ in ('path','footway','cycleway','pedestrian')
        k=typ.removesuffix('_link');width=max(broad.get(k,4),n*3.05+.8)
        if k!=typ:width=min(width,6.2)
        # Temporary roads on the active mat do not cross the camera's excavation.
        if any(abs(x)<48 and abs(y)<49 for x,y in p):continue
        z=.26 if bridge else (.008 if path else .014)
        if bridge or (not path and width>7): flat_line(rb,p,z-.028,width+1.1,curb)
        flat_line(rb,p,z,width,foot if path else road)
        if not path and k in ('primary','secondary','trunk','motorway') and k==typ:
            for a,b in zip(p,p[1:]):
                dx=b[0]-a[0];dy=b[1]-a[1];le=math.hypot(dx,dy)
                if le<4:continue
                ux,uy=dx/le,dy/le
                if width>=11:
                    for side in (-1,1):
                        off=side*width*.26;xx=a[0]-uy*off;yy=a[1]+ux*off
                        for h in range(2,int(le-1),10):
                            step=min(4.,le-h)
                            flat_line(lanes_b,[(xx+h*ux,yy+h*uy),(xx+(h+step)*ux,yy+(h+step)*uy)],z+.012,.105,white)
                flat_line(lanes_b,[a,b],z+.014,.13,yellow)
    for x,y,az in data.get('crossings',[]):
        ux,uy=math.cos(az),math.sin(az);nx,ny=-uy,ux
        if max(abs(x),abs(y))<61:continue
        for j in range(-6,7):
            dist=j*.88
            xa=x+nx*dist;ya=y+ny*dist
            lanes_b.face([(xa+ux*u+nx*v,ya+uy*u+ny*v,.057) for u,v in [(-1.8,-.205),(1.8,-.205),(1.8,.205),(-1.8,.205)]],white)
    rb.finish(col,'Mapped roadbeds, lake crossings and park promenades');lanes_b.finish(col,'Road paint | divided carriageways and broken lane lines')

def window_wall(name,palette,office):
    mat,bs=shader(name,palette[0],.48,.13);t=mat.node_tree
    pos=t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    col=t.nodes.new('ShaderNodeVertexColor');col.layer_name='Block tint'
    uv=t.nodes.new('ShaderNodeUVMap');uv.uv_map='Facade metres'
    xy=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(uv.outputs[0],xy.inputs[0])
    def op(name,a,b=None):
        n=t.nodes.new('ShaderNodeMath');n.operation=name
        for target,arg in zip(n.inputs,(a,b)):
            if arg is None:continue
            if isinstance(arg,(float,int)):target.default_value=arg
            else:t.links.new(arg,target)
        return n.outputs[0]
    def sc(a,b):return op('MULTIPLY',a,b)
    u=sc(xy.outputs['X'],1/(2.1 if office else 2.90));v=sc(xy.outputs['Y'],1/(3.55 if office else 3.06))
    uf=op('FRACT',u);vf=op('FRACT',v)
    pm=sc(sc(op('GREATER_THAN',uf,.045 if office else .13),op('LESS_THAN',uf,.955 if office else .86)),
          sc(op('GREATER_THAN',vf,.135 if office else .26),op('LESS_THAN',vf,.84 if office else .78)))
    # One random value per bay. The walls stay materially present during the day.
    cell=t.nodes.new('ShaderNodeCombineXYZ')
    t.links.new(op('FLOOR',u),cell.inputs['X']);t.links.new(op('FLOOR',v),cell.inputs['Y']);t.links.new(col.outputs['Color'],cell.inputs['Z'])
    wn=t.nodes.new('ShaderNodeTexWhiteNoise');t.links.new(cell.outputs[0],wn.inputs['Vector'])
    room=ramp(t,wn.outputs['Color'],[(.14,(.90,.45,.17)),(.34,(.78,.59,.34)),(.60,(.47,.49,.47)),(.84,(.53,.62,.70))],'Interior colour varies by room')
    glass=ramp(t,wn.outputs['Value'],[(.03,(.025,.039,.05)),(.94,(.119,.167,.182))],'Reflected tint')
    blend=t.nodes.new('ShaderNodeMixRGB');t.links.new(pm,blend.inputs[0]);t.links.new(col.outputs['Color'],blend.inputs[1]);t.links.new(glass,blend.inputs[2]);t.links.new(blend.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Coat Weight'].default_value=.21 if office else .07
    t.links.new(room,bs.inputs['Emission Color'])
    density=op('GREATER_THAN',wn.outputs['Value'],.795 if office else .835)
    # Alternate residential floors, mechanical roof rooms and empty offices remain unlit.
    gated=sc(pm,density)
    level=op('POWER',wn.outputs['Color'],3.0)
    irregular=op('MULTIPLY_ADD',level,.78);irregular.node.inputs[2].default_value=.22
    gated=sc(gated,irregular)
    power=t.nodes.new('ShaderNodeValue');power.label='Occupied windows after dusk';night_key(power.outputs[0],.33 if office else .40)
    t.links.new(sc(gated,power.outputs[0]),bs.inputs['Emission Strength'])
    rough=t.nodes.new('ShaderNodeMath');rough.operation='MULTIPLY_ADD';t.links.new(pm,rough.inputs[0]);rough.inputs[1].default_value=-.36;rough.inputs[2].default_value=.70;t.links.new(rough.outputs[0],bs.inputs['Roughness'])
    return mat

def building_envelopes(col,data):
    wallcolors=[(.263,.242,.194),(.218,.230,.216),(.222,.212,.207),(.143,.148,.153),(.193,.179,.146),(.274,.262,.234),(.17,.193,.192),(.335,.31,.257)]
    glazed=window_wall('Jamsil | subdivided office glazing and occupied rooms',wallcolors,True)
    solid=window_wall('Jamsil | punched apartment windows and recessed rooms',wallcolors,False)
    roof=var_palette('Jamsil | roofs',[(.136,.137,.125),(.149,.161,.143),(.075,.103,.103),(.115,.098,.083),(.09,.095,.095),(.16,.14,.123)],.84,.04)
    metal=shader('Podium | brushed champagne alloy',(.28,.255,.19),.35,.70)[0]
    glass=shader('Podium | continuous blue-grey showroom glazing',(.065,.124,.148),.18,.56)[0]
    panel=shader('Podium | pale honed limestone',(.349,.318,.257),.67,.06)[0]
    top=shader('Podium | zinc coping and pale roof paving',(.213,.22,.211),.56,.28)[0]
    gold=light_mat('Podium | warm perimeter wash',(.97,.60,.28),1.65,(.48,.43,.30),.31,.3)
    cream=light_mat('Podium | retail lobby light',(.92,.761,.50),.78,(.243,.24,.191),.28,.3)
    b=Batch();add=Batch();special=Batch();mall=Batch();trim=Batch()
    uv=[];tints=[]
    instance_count=0
    for oid,kind,h,stage,p in data['buildings']:
        p=ccw(p);R=random.Random(oid)
        cx=sum(x for x,y in p)/len(p);cy=sum(y for x,y in p)/len(p)
        cx=(max(x for x,y in p)+min(x for x,y in p))*.5;cy=(max(y for x,y in p)+min(y for x,y in p))*.5
        if stage:
            which=mall
            extrude(which,p,.04,h,glass,top)
            for a,c in zip(p,p[1:]+p[:1]):
                dx,dy=c[0]-a[0],c[1]-a[1];L=math.hypot(dx,dy)
                if L<.7:continue
                nx,ny=dy/L,-dx/L
                aa=(a[0]+nx*.15,a[1]+ny*.15);cc=(c[0]+nx*.15,c[1]+ny*.15)
                def strip(z,hh,m):
                    trim.face([(aa[0],aa[1],z),(cc[0],cc[1],z),(cc[0],cc[1],z+hh),(aa[0],aa[1],z+hh)],m)
                strip(0,1.18,panel)
                strip(5.9,1.5,panel)
                for zz in range(10,int(h-2),5):
                    strip(zz,.39,metal)
                strip(h-3.,2.85,panel);strip(h-.18,.20,gold)
                for i in range(int(L/4.)):
                    f=(i+.5)/max(1,int(L/4))
                    x=aa[0]+dx*f;y=aa[1]+dy*f
                    trim.box(x,y,.2,.16,.12,h-3.5,metal,math.atan2(dy,dx))
                if L>18:
                    for j in range(int(L/10)):
                        f=(j+.5)/max(1,int(L/10));x=aa[0]+dx*f;y=aa[1]+dy*f
                        w=min(6.4,L*.22)
                        trim.face([(x-dx/L*w*.5,y-dy/L*w*.5,1.25),(x+dx/L*w*.5,y+dy/L*w*.5,1.25),(x+dx/L*w*.5,y+dy/L*w*.5,5.43),(x-dx/L*w*.5,y-dy/L*w*.5,5.43)],cream)
            continue
        tall=kind in ('office','hotel') and h>18
        rm=roof[(oid>>2)%len(roof)]
        color=wallcolors[(oid if not tall else oid//9)%len(wallcolors)]
        if tall:color=tuple(v*.72 for v in color)
        floorfac=3.55 if tall else 3.06
        for j,((x,y),(u,v)) in enumerate(zip(p,p[1:]+p[:1])):
            length=math.hypot(u-x,v-y)
            if length<.04:continue
            b.face([(x,y,-.16),(u,v,-.16),(u,v,h),(x,y,h)],glazed if tall else solid)
            base=(oid%2191)*3.25+j*17.25
            uv.extend([(base,0),(base+length,0),(base+length,h+.16),(base,h+.16)])
            tints.extend([(*color,1)]*4)
        old=len(b.v);cap(b,p,h,rm)
        uv.extend([(0.,0.)]*(len(b.v)-old));tints.extend([(*color,1)]*(len(b.v)-old))
        # Parapets and plant on the closer blocks prevent a skyline of flat colour swatches.
        if h>9 and abs(cx)<1200 and abs(cy)<1150 and (oid%3 or h>46):
            w=max(x for x,y in p)-min(x for x,y in p);d=max(y for x,y in p)-min(y for x,y in p)
            if w>5 and d>5 and in_ring(cx,cy,p):
                add.box(cx,cy,h+.02,min(w*.38,13),min(d*.32,9),2.3 if h>40 else 1.2,rm)
                if h>42 and R.random()<.32:add.box(cx+1.1,cy+.4,h+2.32,.18,.18,R.uniform(3.2,8.9),metal)
        if kind in ('apartments','hotel') and h>28 and abs(cx)<620 and abs(cy)<740:
            for a,c in zip(p,p[1:]+p[:1]):
                L=math.dist(a,c)
                if L<10:continue
                for zz in range(8,int(h-3),7):
                    dx,dy=(c[0]-a[0])/L,(c[1]-a[1])/L; nx,ny=dy,-dx
                    special.face([(a[0]+nx*.14,a[1]+ny*.14,zz),(c[0]+nx*.14,c[1]+ny*.14,zz),(c[0]+nx*.14,c[1]+ny*.14,zz+.24),(a[0]+nx*.14,a[1]+ny*.14,zz+.24)],rm)
        instance_count+=1
    ob=b.finish(col,'Jamsil | surveyed footprints, apartment slabs and commercial blocks')
    mesh=ob.data
    layer=mesh.uv_layers.new(name='Facade metres');layer.data.foreach_set('uv',[a for xy in uv for a in xy])
    attrs=mesh.color_attributes.new(name='Block tint',type='FLOAT_COLOR',domain='CORNER');attrs.data.foreach_set('color',[v for c in tints for v in c])
    mesh.update();ob['Surveyed footprints']=instance_count
    add.finish(col,'Seoul | penthouses, rooftop services and antennae')
    special.finish(col,'Jamsil | apartment reveals and horizontal floor bands')
    mall.finish(col,'Lotte World Mall | two surveyed retail wings, 2014 massing',(300,465))
    trim.finish(col,'Lotte World Mall | stone bands, glazing mullions and lobby light',(300,465))

def park_and_lights(col,data):
    rng=random.Random(504719); foliage=Batch();fixtures=Batch();traffic=Batch();foot=Batch()
    greens=var_palette('Seokchon | spring crowns',[(.104,.158,.083),(.172,.227,.105),(.210,.242,.121),(.101,.144,.086),(.198,.200,.112),(.237,.215,.166),(.335,.259,.223),(.296,.213,.196)],.86)
    bark=shader('Seokchon | trunk bark',(.078,.065,.048),.91)[0]
    pole=shader('Seokchon | darkened bronze stanchion',(.067,.075,.066),.48,.56)[0]
    amber=light_mat('Seokchon | lakeside bollard lantern',(.97,.66,.32),11.)
    hot=light_mat('Jamsil | warm municipal road lamps',(.98,.69,.37),12.0)
    cool=light_mat('Jamsil | neutral road lamps',(.80,.89,1.0),10.)
    headlights=light_mat('Jamsil | vehicle lamps',(.89,.92,1.0),8.)
    taillights=light_mat('Jamsil | vehicle rear lamps',(.98,.035,.006),5.)
    carm=var_palette('Jamsil | traffic finish',[(.28,.29,.27),(.08,.087,.084),(.295,.208,.145),(.052,.077,.103),(.332,.332,.29)],.39,.46)
    lake=data['lake'];island=data['island']
    polygons=[]
    for oid,cls,h,stage,poly in data['buildings']:
        xs=[x for x,y in poly];ys=[y for x,y in poly];polygons.append((min(xs),max(xs),min(ys),max(ys),poly))
    cells={}
    for x0,x1,y0,y1,poly in polygons:
        for i in range(math.floor(x0/60),math.floor(x1/60)+1):
            for j in range(math.floor(y0/60),math.floor(y1/60)+1):cells.setdefault((i,j),[]).append((x0,x1,y0,y1,poly))
    def land(x,y):
        if max(abs(x),abs(y))<61:return False
        if in_ring(x,y,lake) and not in_ring(x,y,island):return False
        return not any(xmin-1<x<xmax+1 and ymin-1<y<ymax+1 and in_ring(x,y,p) for xmin,xmax,ymin,ymax,p in cells.get((math.floor(x/60),math.floor(y/60)),[]))
    def tree(x,y,h,rr,material):
        foliage.box(x,y,-.08,.21,.23,h*.66,bark)
        for k in range(3):
            f=(1,.78,.57)[k];r=rr*f;ang=rng.uniform(0,6.28)
            cx=x+(k>0)*r*.52*math.cos(ang);cy=y+(k>0)*r*.52*math.sin(ang)
            n=7;levels=[];zh=h*(.78-k*.085)
            for row,(rad,dz) in enumerate(((.32,-.62),(.87,-.30),(1.,.02),(.80,.32),(.30,.55))):
                line=[]
                for j in range(n):
                    a=j*math.tau/n+ang+row*.18;radj=rad*r*rng.uniform(.86,1.10)
                    line.append((cx+math.cos(a)*radj,cy+math.sin(a)*radj,zh+r*(dz+rng.uniform(-.065,.065))))
                levels.append(line)
            for j in range(n):
                for k2 in range(4):
                    foliage.face([levels[k2][j],levels[k2][(j+1)%n],levels[k2+1][(j+1)%n],levels[k2+1][j]],material)
                foliage.face([levels[4][j],levels[4][(j+1)%n],(cx,cy,zh+r*.69)],material)
    def tree_at(x,y):
        if land(x,y):
            cherry=rng.random()<.39
            tree(x,y,rng.uniform(3.7,7.4) if cherry else rng.uniform(5.,9.8),rng.uniform(1.8,3.5),greens[rng.choice((4,5,6,7)) if cherry else rng.randrange(5)])
    outline=ccw(lake);landmarks=[]
    for a,b in zip(outline,outline[1:]+outline[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
        if not l:continue
        ux,uy=dx/l,dy/l;nx,ny=uy,-ux
        for t in range(2,max(3,int(l)),8):
            x=a[0]+ux*t;y=a[1]+uy*t
            for extra in (5.5,14.2):
                off=extra+rng.uniform(-2.8,3.2);tree_at(x+nx*off,y+ny*off)
        for t in range(4,int(l),27):
            x=a[0]+ux*t+nx*2.1;y=a[1]+uy*t+ny*2.1
            fixtures.box(x,y,-.09,.17,.17,2.8,pole);fixtures.box(x,y,2.67,.40,.40,.51,amber)
            landmarks.append((x,y,2.87))
    for oid,p in data['park']:
        if len(p)<3:continue
        xs=[x for x,y in p];ys=[y for x,y in p];x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
        count=min(170,max(1,int(abs(dotpoly(p))*.5/170)))
        for _ in range(count):
            x=rng.uniform(x0,x1);y=rng.uniform(y0,y1)
            if in_ring(x,y,p):tree_at(x,y)
    roadcount=0
    for oid,t,lanes,bridge,p in data['roads']:
        if t not in ('primary','secondary','tertiary','motorway','trunk'):continue
        for a,b in zip(p,p[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy)
            if l<12:continue
            ux,uy=dx/l,dy/l;nx,ny=uy,-ux
            for h in range(7,int(l),42):
                x=a[0]+ux*h;y=a[1]+uy*h
                if max(abs(x),abs(y))<66:continue
                side=1 if (h+oid)%2 else -1;off=side*max(4,lanes*1.60+1.2)
                lx,ly=x+nx*off,y+ny*off
                if abs(x)<900 and abs(y)<900:
                    fixtures.box(lx,ly,.12,.17,.17,6.7,pole)
                    fixtures.box(lx-nx*side*.43,ly-ny*side*.43,6.78,.23,1.18,.12,pole,math.atan2(uy,ux))
                lm=hot if (oid+h)%5 else cool
                fixtures.box(lx-nx*side*.81,ly-ny*side*.81,6.69,.39,.61,.13,lm,math.atan2(uy,ux))
                if rng.random()<.42 and land(lx+nx*side*3.7,ly+ny*side*3.7):tree_at(lx+nx*side*3.7,ly+ny*side*3.7)
                if rng.random()<.34 and abs(x)<1200 and abs(y)<1100:
                    side2=rng.choice((-1,1));xx=x+ux*6+nx*side2*1.95;yy=y+uy*6+ny*side2*1.95;an=math.atan2(uy,ux)
                    traffic.box(xx,yy,.20,4.,1.63,.61,rng.choice(carm),an)
                    traffic.box(xx-ux*.06,yy-uy*.06,.78,2.31,1.48,.53,rng.choice(carm),an)
                    for sg in (-1,1):
                        traffic.box(xx+ux*1.98+nx*sg*.60,yy+uy*1.98+ny*sg*.60,.55,.075,.28,.13,headlights,an)
                        traffic.box(xx-ux*1.98+nx*sg*.59,yy-uy*1.98+ny*sg*.59,.57,.075,.25,.12,taillights,an)
                roadcount+=1
    foliage.finish(col,'Seokchon Park | cherry and deciduous spring canopy');fixtures.finish(col,'Jamsil at dusk | mapped-road lamps and park lanterns');traffic.finish(col,'Jamsil | traffic silhouettes and headlamps')
    # Selected near-shore pools create actual illumination in the night shot. Not one point per city light.
    for i,(x,y,z) in enumerate(landmarks[::8]):
        ld=bpy.data.lights.new('Lake path | practical light %02d'%i,'POINT');ld.color=(1.,.68,.39);ld.shadow_soft_size=.58
        ld.energy=0;ld.keyframe_insert('energy',frame=774);ld.energy=74.;ld.keyframe_insert('energy',frame=879)
        ob=bpy.data.objects.new(ld.name,ld);col.objects.link(ob);ob.location=(x,y,z)

def far_districts(col,data):
    """Mid-distance skyline as clustered Seoul apartment and low-rise districts.

    The silhouettes occupy the regional valley floor, remain outside the mapped
    neighbourhood, and stop on the surveyed riverbanks. Individual remote lots
    are an illustrative backdrop rather than a dated building inventory.
    """
    rng=random.Random(20170402)
    survey=read_asset('seoul-relief.json.gz');axis=survey['axis'];grid=survey['z'];step=survey['step']
    def elevation(x,y):
        u=max(0,min(len(axis)-1.001,(x-axis[0])/step));v=max(0,min(len(axis)-1.001,(y-axis[0])/step))
        i=int(u);j=int(v);a=u-i;b=v-j
        return max(-10.,min(200.,(1-b)*((1-a)*grid[j][i]+a*grid[j][i+1])+b*((1-a)*grid[j+1][i]+a*grid[j+1][i+1])))
    blockers=[(min(x for x,y in p),max(x for x,y in p),min(y for x,y in p),max(y for x,y in p),p) for p in data.get('han',[])]
    def on_river(x,y):
        return any(a-30<x<b+30 and c-30<y<d+30 and in_ring(x,y,poly) for a,b,c,d,poly in blockers)
    walls=[]
    shades=[(.135,.156,.156),(.196,.200,.184),(.153,.160,.164),(.188,.170,.148),(.106,.136,.146),(.232,.231,.202),(.154,.157,.14)]
    for i,c in enumerate(shades):
        m,pr=shader('Seoul | receding city '+str(i+1),c,.78,.06)
        tr=m.node_tree;geo=tr.nodes.new('ShaderNodeNewGeometry');noise=texnoise(tr,geo.outputs['Position'],.136,2,'Weather marks between units')
        tr.links.new(ramp(tr,noise,[(.17,tuple(j*.83 for j in c)),(.77,tuple(j*1.1 for j in c))],'Long distance facing'),pr.inputs['Base Color'])
        pr.inputs['Emission Color'].default_value=(.47,.44,.34,1)
        wn=tr.nodes.new('ShaderNodeTexWhiteNoise')
        xyz=tr.nodes.new('ShaderNodeVectorMath');xyz.operation='MULTIPLY';xyz.inputs[1].default_value=(.30,.30,.27);tr.links.new(geo.outputs['Position'],xyz.inputs[0])
        floor=tr.nodes.new('ShaderNodeVectorMath');floor.operation='FLOOR';tr.links.new(xyz.outputs[0],floor.inputs[0]);tr.links.new(floor.outputs[0],wn.inputs['Vector'])
        gt=tr.nodes.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=.91;tr.links.new(wn.outputs['Value'],gt.inputs[0])
        night=tr.nodes.new('ShaderNodeValue');night_key(night.outputs[0],.35)
        mult=tr.nodes.new('ShaderNodeMath');mult.operation='MULTIPLY';tr.links.new(night.outputs[0],mult.inputs[0]);tr.links.new(gt.outputs[0],mult.inputs[1]);tr.links.new(mult.outputs[0],pr.inputs['Emission Strength'])
        walls.append(m)
    city=Batch();substrate=Batch()
    grass=weather_mat('Seoul | distant built and wooded floodplain',(.078,.102,.086),(.17,.168,.134),.022,.87)
    for tri in data['hinterland_tri']:
        substrate.face([(x,y,-.33) for x,y in ccw(tri)],grass)
    substrate.finish(col,'Seoul basin | continuous far bank')
    # Block orientation, height and spacing vary per neighbourhood; the open ground
    # of a hilltop and the river surface do not get filled with generic towers.
    for bx in range(-9600,9600,250):
        for by in range(-8200,8800,250):
            if bx> -1900 and bx<1620 and by>-1730 and by<1510:continue
            if rng.random()<.095:continue
            elev=elevation(bx,by)
            if elev>85 and rng.random()<min(.96,(elev-65)/105):continue
            angle=(math.radians(14.2) if bx<800 else math.radians(-18.5))+rng.uniform(-.14,.14)
            ex,ey=math.cos(angle),math.sin(angle);nx,ny=-ey,ex
            high=rng.random()<(.29 if elev<38 else .11)
            h0=rng.uniform(36,91) if high else rng.uniform(7,23)
            if high and rng.random()<.08:h0=rng.uniform(100,158)
            mat=walls[rng.randrange(len(walls))]
            for ii in range(3 if high else 4):
                for jj in range(2 if high else 4):
                    if rng.random()<.08:continue
                    da=(ii-1.35)*(rng.uniform(54,70) if high else 43.5);db=(jj-.88)*(rng.uniform(75,92) if high else 45.2)
                    x=bx+ex*da+nx*db;y=by+ey*da+ny*db
                    if -1887<x<1588 and -1796<y<1526:continue
                    if on_river(x,y):continue
                    dz=max(-.16,elevation(x,y)-15.) if math.hypot(x,y)>3450 else -.15
                    width=rng.uniform(35,57) if high else rng.uniform(12,30);deep=rng.uniform(11,20) if high else rng.uniform(12,28)
                    h=h0*(rng.uniform(.82,1.10) if high else rng.uniform(.60,1.5))
                    city.box(x,y,dz,width,deep,h,mat,angle)
    city.finish(col,'Seoul | mixed-density streets beyond the detailed survey')



def build_city(scene):
    """Build surveyed water and blocks with an 87m opening for the tower pit."""
    data=read_asset('jamsil-osm.json.gz')
    col=bpy.data.collections.new('Jamsil | Seokchon Lake, streets and the Seoul basin')
    scene.collection.children.link(col)
    water=terrain(col,data)
    roads(col,data)
    building_envelopes(col,data)
    park_and_lights(col,data)
    far_districts(col,data)
    col['Source and extent']='© OpenStreetMap contributors, ODbL. Survey geometry modern, selected 2017 context and changes interpreted. Local extents in research/jamsil.md.'
    col['Tower origin']='127.10266 E, 37.51254 N. East X; north Y. Park water z=-2.40m is a scene datum.'
    return {'collection':col,'water':water,'water_z':LAKE_Z,'lake_camera':(276.,-216.,5.)}
