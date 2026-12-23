"""Surveyed lakefront façades, lighted interiors and shore practicals for the night cameras."""
from math import floor, hypot
from random import Random

import bpy
from mathutils import Vector

from jamsil import Batch, ccw, in_ring, read_asset, shader

def _night(owner, path, off, on):
    for frame,value in ((1,off),(900,off),(901,on),(1152,on),(1153,off),(1488,off),(1489,on),(1584,on),(1585,off)):
        setattr(owner,path,value)
        owner.keyframe_insert(path,frame=frame)
    act=owner.animation_data.action if getattr(owner,'animation_data',None) else None
    if act:
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        if curve.data_path==path:
                            for key in curve.keyframe_points:key.interpolation='CONSTANT'


def _gated(obj):
    if obj:
        _night(obj,'hide_render',True,False);_night(obj,'hide_viewport',True,False)
    return obj


class Nodes:
    def __init__(self,tree):
        self.t=tree

    def n(self,typ,**values):
        n=self.t.nodes.new(typ)
        for key,value in values.items():setattr(n,key,value)
        return n

    def set(self,target,arg):
        if isinstance(arg,bpy.types.NodeSocket):self.t.links.new(arg,target)
        else:target.default_value=arg

    def calc(self,op,a,b=0):
        n=self.n('ShaderNodeMath',operation=op)
        self.set(n.inputs[0],a);self.set(n.inputs[1],b)
        return n.outputs[0]

    def combine(self,x,y,z):
        n=self.n('ShaderNodeCombineXYZ')
        for i,arg in enumerate((x,y,z)):self.set(n.inputs[i],arg)
        return n.outputs[0]

    def noise(self,x,y,z):
        n=self.n('ShaderNodeTexWhiteNoise')
        self.set(n.inputs['Vector'],self.combine(x,y,z))
        return n

    def ramp(self,value,items,name):
        n=self.n('ShaderNodeValToRGB',label=name)
        n.color_ramp.interpolation='EASE'
        for i,(pos,rgb) in enumerate(items):
            el=n.color_ramp.elements[i] if i<2 else n.color_ramp.elements.new(pos)
            el.position=pos;el.color=(*rgb,1)
        self.set(n.inputs[0],value)
        return n.outputs[0]

    def rgb(self,mode,a,b,fac=1.):
        n=self.n('ShaderNodeMixRGB',blend_type=mode)
        for socket,arg in zip(n.inputs,(fac,a,b)):self.set(socket,arg)
        return n.outputs[0]


def _extend_windows(material,office):
    tree=material.node_tree;g=Nodes(tree)
    old=tree.nodes.get('Principled BSDF')
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL')
    uv=g.n('ShaderNodeUVMap',uv_map='Facade metres')
    xy=g.n('ShaderNodeSeparateXYZ');g.set(xy.inputs[0],uv.outputs[0])
    op=g.calc
    u=op('MULTIPLY',xy.outputs['X'],1/(2.44 if office else 3.28))
    v=op('MULTIPLY',xy.outputs['Y'],1/(3.74 if office else 3.05))
    ub=op('FLOOR',u);vb=op('FLOOR',v)
    uf=op('FRACT',u);vf=op('FRACT',v)
    block=tree.nodes.get('Vertex Color') or next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    tint=block.outputs['Color']
    group=g.noise(op('FLOOR',op('MULTIPLY',ub,.23 if office else .49)),vb,tint)
    bay=g.noise(ub,vb,tint)
    def product(*args):
        a=args[0]
        for b in args[1:]:a=op('MULTIPLY',a,b)
        return a
    def mask(x,a,b):return product(op('GREATER_THAN',x,a),op('LESS_THAN',x,b))
    aperture=product(mask(uf,.048 if office else .12,.959 if office else .89),
                     mask(vf,.15 if office else .22,.875 if office else .82))
    # Contrast belongs primarily to adjacent suites, then to individual panes.
    # The remaining windows still return a blue-green reflected city image.
    occupancy=op('ADD',product(group.outputs['Value'],.80),product(bay.outputs['Value'],.20))
    intensity=g.ramp(occupancy,[(.12,(.019,)*3),(.36,(.042,)*3),(.47,(.13,)*3),(.56,(.42,)*3),
                               (.68,(.78,)*3),(.86,(1.15,)*3)],'Grouped suites and local occupancy')
    warmth=g.ramp(group.outputs['Color'],[(.09,(1.,.45,.20)),(.29,(1.,.65,.38)),
                         (.49,(.87,.78,.62)),(.66,(.58,.72,.78)),(.83,(.82,.71,.50))],'Interior lamps by suite')
    shade=op('ADD',.48,product(vf,.52))
    transom=op('ADD',.75,product(mask(vf,.71,.84),.52))
    mullion=op('ADD',.31,product(op('GREATER_THAN',op('ABSOLUTE',op('SUBTRACT',uf,.54)),.022),.69))
    imp=product(intensity,shade,transom,mullion,aperture,.49 if office else .34)
    window=g.rgb('MULTIPLY',warmth,imp)
    # Reflected sky separates the dark face from the neighbouring face; it is
    # subtle on opaque concrete, stronger on the unoccupied pane divisions.
    geo=g.n('ShaderNodeNewGeometry')
    norm=g.n('ShaderNodeVectorMath',operation='DOT_PRODUCT')
    g.set(norm.inputs[0],geo.outputs['Normal']);norm.inputs[1].default_value=(-.77,-.47,.30)
    sky=op('ADD',.71,product(norm.outputs['Value'],.30))
    darkwall=g.rgb('MULTIPLY',(.014,.020,.024,1),sky)
    glass=g.rgb('MULTIPLY',(.020,.031,.037,1),sky)
    base=g.rgb('MIX',darkwall,glass,aperture)
    light=g.rgb('ADD',base,window)
    bs=g.n('ShaderNodeBsdfPrincipled',label='Night street elevation')
    if old.inputs['Base Color'].links:g.set(bs.inputs['Base Color'],old.inputs['Base Color'].links[0].from_socket)
    bs.inputs['Roughness'].default_value=.47;bs.inputs['Metallic'].default_value=.19
    g.set(bs.inputs['Emission Color'],light);bs.inputs['Emission Strength'].default_value=1.
    select=g.n('ShaderNodeMixShader',label='Opening night, construction preserved')
    g.set(select.inputs[1],old.outputs[0]);g.set(select.inputs[2],bs.outputs[0])
    night=g.n('ShaderNodeValue',label='Lit window edition')
    for f,vv in ((1,0),(900,0),(901,1),(1152,1),(1153,0),(1488,0),(1489,1),(1584,1),(1585,0)):
        night.outputs[0].default_value=vv;night.outputs[0].keyframe_insert('default_value',frame=f)
    # The new node shares the old window tree's action. Explicitly return
    # its original occupancy input to daytime in the appended macro cameras.
    source=next(n for n in tree.nodes if n.label=='Occupied windows after dusk').outputs[0]
    bright=.33 if office else .40
    for f,value in ((1152,bright),(1153,0.),(1488,0.),(1489,bright)):
        source.default_value=value;source.keyframe_insert('default_value',frame=f)
    g.set(select.inputs[0],night.outputs[0]);g.set(out.inputs['Surface'],select.outputs[0])


def _material(name,base,colour,power,rough=.55,metal=.10):
    m,bs=shader('Seokchon evening | '+name,base,rough,metal)
    bs.inputs['Emission Color'].default_value=(*colour,1)
    bs.inputs['Emission Strength'].default_value=power
    return m


def _palette():
    p={}
    for name,base,c,power,r,metal in (
        ('plaster',(.40,.31,.22),(.105,.070,.042),.67,.83,.03),
        ('shadow plaster',(.20,.23,.22),(.030,.040,.039),.62,.79,.04),
        ('stone',(.31,.287,.234),(.081,.071,.054),.81,.72,.06),
        ('bronze',(.23,.173,.107),(.082,.059,.040),.53,.48,.52),
        ('blue zinc',(.124,.16,.176),(.047,.069,.085),.68,.48,.42),
        ('slate',(.101,.133,.130),(.030,.043,.041),.78,.78,.14),
        ('warm fascia',(.47,.33,.19),(.79,.414,.178),.42,.48,.29),
        ('cool fascia',(.23,.31,.31),(.32,.52,.58),.32,.42,.38),
        ('ivory fascia',(.47,.425,.32),(.80,.67,.44),.42,.45,.24),
        ('wood',(.176,.092,.054),(.075,.048,.032),.79,.73,.08),
        ('dark glass',(.07,.127,.14),(.026,.052,.064),.85,.24,.35),
        ('gold inside',(.36,.25,.17),(1,.54,.25),.42,.35,.1),
        ('linen inside',(.47,.42,.34),(.89,.79,.62),.39,.36,.10),
        ('cool inside',(.20,.28,.32),(.51,.71,.81),.32,.31,.15),
        ('baffled light',(.63,.47,.27),(.97,.61,.31),1.8,.32,.17),
        ('shop ceiling',(.60,.50,.36),(1.,.76,.47),1.05,.36,.08),
        ('steel',(.14,.16,.16),(.045,.059,.062),.66,.48,.52),
        ('wet granite',(.191,.202,.198),(.044,.052,.050),.55,.38,.08),
        ('smoky granite',(.26,.229,.188),(.057,.049,.036),.48,.61,.06),
        ('grey granite',(.262,.259,.241),(.064,.065,.060),.49,.55,.05),
        ('lake timber',(.105,.091,.072),(.043,.037,.026),.46,.64,.08),
        ('fairground eave',(.68,.39,.16),(1.,.41,.105),2.65,.46,.18),
        ('roof lens',(.15,.31,.37),(.12,.45,.68),1.12,.39,.28),
    ):p[name]=_material(name,base,c,power,r,metal)
    return p


class Edge:
    def __init__(self,batch,a,b):
        self.batch=batch;self.x,self.y=a
        dx,dy=b[0]-a[0],b[1]-a[1];self.len=hypot(dx,dy)
        self.ux,self.uy=dx/self.len,dy/self.len
    def pos(self,x,z,d=0):return (self.x+x*self.ux+d*self.uy,self.y+x*self.uy-d*self.ux,z)
    def face(self,x1,x2,z1,z2,d,mat):
        if x2<=x1 or z2<=z1:return
        self.batch.face([self.pos(x1,z1,d),self.pos(x2,z1,d),self.pos(x2,z2,d),self.pos(x1,z2,d)],mat)
    def shelf(self,x1,x2,z,d1,d2,mat):
        self.batch.face([self.pos(x1,z,d1),self.pos(x2,z,d1),self.pos(x2,z,d2),self.pos(x1,z,d2)],mat)
    def side(self,x,z1,z2,d1,d2,mat):
        self.batch.face([self.pos(x,z1,d1),self.pos(x,z1,d2),self.pos(x,z2,d2),self.pos(x,z2,d1)],mat)


def _shopfront(e,m,r,h,roof,retail):
    L=e.len; bays=max(1,round(L/(5.3 if retail else 4.4)))
    depth=.19;bw=L/bays
    e.face(0,L,.12,h,depth,m['plaster'] if retail and r.random()>.27 else m['shadow plaster'])
    e.face(0,L,.22,.72,depth+.1,m['stone'])
    canopy=min(4.12,h*.48)
    e.shelf(0,L,canopy+.28,depth,depth+.74,m['ivory fascia'])
    e.face(0,L,canopy,canopy+.27,depth+.74,m['bronze'])
    e.face(0,L,canopy+.13,canopy+.245,depth+.76,m['baffled light'] if retail else m['warm fascia'])
    levels=max(0,floor((h-canopy-1.0)/3.15))
    for i in range(bays):
        j,k=i*bw+.22,(i+1)*bw-.22
        if k-j<.65:continue
        mat=r.choice([m['gold inside'],m['linen inside'],m['gold inside'],m['cool inside'],m['dark glass'],m['dark glass']])
        e.face(j,k,.83,canopy-.16,depth+.04,mat)
        if mat!=m['dark glass']:
            e.face(j+.18,k-.18,canopy-.56,canopy-.36,depth+.06,m['shop ceiling'])
        mid=(j+k)*.5
        # Back walls at .23 m, with interior furniture and frames at three
        # distinct depths. From an oblique bank camera the parallax is real.
        e.face(mid-.056,mid+.056,.80,canopy-.14,depth+.78,m['bronze'])
        e.face(j,k,2.86,2.94,depth+.78,m['bronze'])
        e.face(max(0,j-.23),j+.02,.33,canopy,depth+.81,m['stone'])
        e.side(j+.02,.40,canopy,depth+.05,depth+.81,m['wood'])
        e.shelf(j,k,.81,depth+.09,depth+.81,m['bronze'])
        if i%3==0:
            e.face(mid-.55,mid-.43,1.44,2.1,depth+.81,m['bronze'])
            e.face(j+.15,j+.31,.85,2.94,depth+.46,m['wood'])
            e.face(k-.41,k-.16,.84,canopy-.40,depth+.37,m['wood'])
        elif i%3==1:
            for y in (1.04,1.43,1.84):
                e.face(j+.31,k-.43,y,y+.065,depth+.38,m['wood'])
                for kk in range(max(1,int((k-j)/.56))):
                    x=j+.40+.51*kk
                    if x+.29<k-.42:e.face(x,x+r.uniform(.14,.28),y+.07,y+r.uniform(.20,.41),depth+.31,r.choice([m['stone'],m['bronze'],m['dark glass']]))
        else:
            e.face(j+.35,k-.51,1.27,1.40,depth+.37,m['wood'])
            for xx in (.38,.70):
                pos=j+(k-j)*xx;e.face(pos-.085,pos+.085,.84,1.29,depth+.45,m['bronze'])
                e.face(pos-.29,pos+.29,1.02,1.11,depth+.52,m['wood'])
                e.face(pos-.27,pos-.20,1.10,1.50,depth+.54,m['wood'])
        for f in range(levels):
            bottom=canopy+.67+3.15*f;top=min(h-.70,bottom+1.86)
            if top<bottom+.6:continue
            pad=min(.49,.12*(k-j))
            fm=r.choice([m['linen inside'],m['gold inside'],m['dark glass'],m['dark glass'],m['cool inside']])
            e.face(j+pad,k-pad,bottom,top,depth+.09,fm)
            e.face(mid-.085,mid+.085,bottom,top,depth+.18,m['wood'])
            e.face(j+pad-.12,k-pad+.12,bottom-.18,bottom+.01,depth+.24,m['stone'])
        if i%2==0:
            e.face(k-.25,k+.02,2.29,2.84,depth+.36,m['baffled light'])
    e.shelf(0,L,h-.16,.12,roof,m['bronze'])
    e.face(0,L,h-.16,h+.20,roof,m['blue zinc'])
    e.face(0,L,h+.21,h+.33,roof,m['ivory fascia'])


def _roof(batch,poly,h,m,height):
    # A separate sloped metal apron catches the lamps and breaks the simple
    # rectangular profile of the low entertainment buildings at the water.
    cx=sum(p[0] for p in poly)/len(poly);cy=sum(p[1] for p in poly)/len(poly)
    if not in_ring(cx,cy,poly):return
    roof=[(cx+(x-cx)*f,cy+(y-cy)*f,h+z) for f,z in ((1.025,.19),(.67,height)) for x,y in poly]
    n=len(poly)
    for i in range(n):
        j=(i+1)%n;batch.face([roof[i],roof[j],roof[n+j],roof[n+i]],m['blue zinc'] if i%3 else m['slate'])
        L=hypot(roof[i][0]-roof[j][0],roof[i][1]-roof[j][1])
        sections=max(1,int(L/2.4))
        for k in range(1,sections):
            u=k/sections
            p=Vector(roof[i]).lerp(Vector(roof[j]),u)
            q=Vector(roof[n+i]).lerp(Vector(roof[n+j]),u)
            side=(Vector(roof[j])-Vector(roof[i])).normalized()*.058
            batch.face([p+Vector((0,0,.027))-side,p+Vector((0,0,.027))+side,q+Vector((0,0,.027))+side,q+Vector((0,0,.027))-side],m['bronze'])
    if n>2:batch.face(roof[n:],m['slate'])
    # A hood and slatted clerestory break the outline; all elements sit on the
    # recessed flat top. Their dimensions are kept below the eaves' offset.
    xmin,xmax=min(x for x,y in poly),max(x for x,y in poly)
    ymin,ymax=min(y for x,y in poly),max(y for x,y in poly)
    w=min(4.7,(xmax-xmin)*.20);d=min(3.8,(ymax-ymin)*.21)
    z=h+height
    if min(w,d)>1.6:
        batch.box(cx,cy,z,w,d,.95,m['blue zinc'])
        batch.box(cx,cy,z+.95,w+.23,d+.22,.12,m['bronze'])
        for k in range(4):
            batch.box(cx,cy-d*.5-.03,z+.19+.15*k,w*.73,.07,.046,m['bronze'])


def _front_gables(e,m,h):
    # The west lake appearance in the contemporary 19 April 2017 photograph
    # includes scalloped, amber-traced eaves in front of cooler high-rise crowns.
    L=e.len
    count=2 if L>26 else 1
    for i in range(count):
        centre=L*(i+.5)/count
        half=min(4.2,L/(count*2.85))
        ridge=h+.42+half*.92;base=h+.13
        a=e.pos(centre-half,base,.54);b=e.pos(centre,ridge,.54);c=e.pos(centre+half,base,.54)
        back=e.pos(centre,ridge,-2.18)
        e.batch.face([a,b,c],m['shadow plaster'])
        e.batch.face([a,b,back,e.pos(centre-half,base,-2.18)],m['blue zinc'])
        e.batch.face([b,c,e.pos(centre+half,base,-2.18),back],m['slate'])
        e.batch.face([e.pos(centre-half,base,.59),e.pos(centre,ridge,.59),e.pos(centre,ridge-.13,.59),e.pos(centre-half,base-.13,.59)],m['fairground eave'])
        e.batch.face([e.pos(centre,ridge,.59),e.pos(centre+half,base,.59),e.pos(centre+half,base-.13,.59),e.pos(centre,ridge-.13,.59)],m['fairground eave'])
        e.face(centre-.21,centre+.21,base+.05,ridge-.5,.58,m['wood'])
        for j in (-1,1):
            mid=centre+j*half*.32
            e.face(mid-.22,mid+.22,base+.14,base+.82,.58,m['gold inside'])


def _hotel(e,m,r,h):
    L=e.len
    # Slender stone piers and two continuous sills gather the roughly 30
    # storeys of the mapped hotel into broad double-storey bays.
    for z in (h-10.6,h-6.7,h-.78):
        e.face(0,L,z,z+.31,.31,m['warm fascia'])
    e.face(0,L,h-.23,h+.59,.42,m['stone'])
    e.shelf(0,L,h+.58,.12,.45,m['bronze'])
    for k in range(max(1,round(L/8.8))):
        u=(k+.16)*L/max(1,round(L/8.8))
        e.face(max(0,u-.15),min(L,u+.16),5.,h-.5,.26,m['stone'])
    for z in range(8,int(h)-6,8):
        e.face(0,L,z,z+.23,.22,m['stone'])


def _apartments(e,m,h):
    L=e.len
    if L<5:return
    # Paired balcony bands and end piers give the relatively nearby apartment
    # slabs their depth without relighting every balcony or every cornice.
    e.face(.10,.40,2.,h+.42,.29,m['stone'])
    e.face(L-.40,L-.10,2.,h+.42,.29,m['stone'])
    if L>16:
        for k in range(3,int(h)-3,6):
            e.shelf(.38,L-.38,k,.15,.87,m['shadow plaster'])
            e.face(.38,L-.38,k-.155,k+.11,.87,m['blue zinc'])
        e.face(L*.50-.16,L*.50+.16,3.0,h-1.2,.33,m['stone'])
    e.face(0,L,h-.42,h+.31,.35,m['blue zinc'])
    if h>69 and L>8:
        for side in (0,1):
            u=1. if not side else L-3.4
            e.face(u,u+2.4,h-1.12,h-.80,.42,m['roof lens'])
            for n in (1,2):
                e.face(u+.36,u+.81,h-1.35-n*1.15,h-.99-n*1.15,.42,m['roof lens'])


def _podium(e,m,r,h):
    L=e.len;bays=max(1,round(L/6.1));bw=L/bays
    for j in range(bays):
        a,b=j*bw+.37,(j+1)*bw-.37
        if b<=a:continue
        for f in range(1,int((h-4)/5)):
            z=3.7+f*5
            col=r.choice([m['linen inside'],m['cool inside'],m['gold inside'],m['dark glass'],m['dark glass']])
            if (f+j//4)%5==0:col=m['dark glass']
            e.face(a,b,z+.40,z+3.25,.27,col)
            e.face(a+.18,b-.18,z+2.99,z+3.17,.31,m['shop ceiling'] if (j//4+f)%4<2 else m['cool fascia'])
            mid=(a+b)*.5;e.face(mid-.07,mid+.07,z+.40,z+3.25,.38,m['bronze'])
            if j%4!=1:
                e.face(a+.27,b-.33,z+1.33,z+1.49,.33,m['bronze'])
                e.face(a+.63,a+.76,z+.43,z+1.34,.34,m['wood'])
        e.face(a,b,.92,5.46,.34,m['gold inside'] if j%5!=1 else m['linen inside'])
        e.face(a,b,3.98,4.31,.40,m['shop ceiling']);e.face(a+.24,a+.41,.91,5.5,.50,m['bronze'])
    for z in (6.04,h-3.1):
        e.shelf(0,L,z,.22,.86,m['warm fascia'])
        e.face(0,L,z-.24,z+.24,.86,m['ivory fascia'])


def _practical(collection,name,position,target,power,tint,size):
    d=bpy.data.lights.new(name,'AREA');d.shape='DISK';d.size=size;d.energy=power;d.color=tint
    obj=bpy.data.objects.new(name,d);collection.objects.link(obj);obj.location=position
    obj.rotation_euler=(Vector(target)-Vector(position)).to_track_quat('-Z','Y').to_euler()
    _gated(obj)


def _shore(data,collection,m):
    batch=Batch()
    # Cut the outline by distance along its surveyed shoreline. A run of
    # short hooded rail lights can reflect in the lake without an offshore plane.
    for island,poly in ((False,data['lake']),(True,data['island'])):
        p=ccw(poly);travel=0.;spacing=13. if island else 21.
        index=0;rnd=Random(2248 if island else 5584)
        for a,b in zip(p,p[1:]+p[:1]):
            length=hypot(b[0]-a[0],b[1]-a[1])
            if length<.3:continue
            ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            side=1 if island else -1
            nx,ny=side*-uy,side*ux
            e=Edge(batch,a,b)
            # Three stepped courses follow the actual bank. The dark lower row
            # meets the water; the coping overhangs it and reflects a soft edge.
            outward=1 if island else -1
            for row,(z,zhi) in enumerate(((-2.40,-1.72),(-1.68,-.92),(-.87,-.10))):
                x=-1.7 if row%2 else 0.
                while x<length:
                    nxt=x+rnd.uniform(1.7,3.9)
                    block=m['wet granite'] if row==0 else rnd.choice([m['grey granite'],m['smoky granite'],m['wet granite']])
                    e.face(max(.01,x+.04),min(length-.01,nxt-.04),z,zhi,outward*(.08+.024*row),block)
                    x=nxt
            e.shelf(0,length,-.058,outward*.12,outward*.47,m['grey granite'])
            # For the island a positive inward normal is inland. The lake
            # exterior's inland side points out of its positive winding.
            t=(-travel)%spacing
            while t<length:
                x=a[0]+ux*t+nx*1.10;y=a[1]+uy*t+ny*1.10
                # Keep the hero camera's nearby south shore dark, while lights
                # trace the far banks in both the west and east lake shots.
                if hypot(x+410,y+542)>130 and hypot(x-251,y+202)>48:
                    batch.box(x,y,.05,.20,.22,.95,m['bronze'])
                    batch.box(x,y,.98,.32,.30,.19,m['baffled light'])
                    batch.box(x,y,1.17,.45,.43,.064,m['bronze'])
                    if index%3==0:
                        _practical(collection,'Bank | pool under a hooded light',(x,y,1.15),
                                   (x+.3*nx,y+.3*ny,-.18),135.,(1.,.65,.38),.43)
                    if not island and index%8==2:
                        lx=x+nx*2.8;ly=y+ny*2.8
                        _practical(collection,'Lake path | warm return through spring canopy',
                                   (lx,ly,.46),(lx+nx*3.8,ly+ny*3.8,3.9),360.,(1.,.72,.47),.75)
                    if island and index%3!=0:
                        e=Edge(batch,(x-2.05*ux,y-2.05*uy),(x+2.05*ux,y+2.05*uy))
                        e.face(0,4.1,.12,.32,.10,m['warm fascia'])
                t+=spacing;index+=1
            travel+=length
    _gated(batch.finish(collection,'Seokchon | individual hooded shore lamps and shielded rail returns'))


def build_night_city(scene):
    name='Seokchon Lake | occupied waterfront on opening eve'
    if bpy.data.collections.get(name):return
    data=read_asset('jamsil-osm.json.gz')
    coll=bpy.data.collections.new(name);scene.collection.children.link(coll)
    m=_palette();island=Batch();hotel=Batch();retail=Batch();apart=Batch()
    _extend_windows(bpy.data.materials['Jamsil | subdivided office glazing and occupied rooms'],True)
    _extend_windows(bpy.data.materials['Jamsil | punched apartment windows and recessed rooms'],False)
    for oid,kind,h,stage,polygon in data['buildings']:
        p=ccw(polygon);cx=(min(x for x,y in p)+max(x for x,y in p))*.5;cy=(min(y for x,y in p)+max(y for x,y in p))*.5
        inside=in_ring(cx,cy,data['island']) or (oid in (73533847,714737985,714737986,714737953,1216011532))
        nearby_apartment=kind=='apartments' and h>27 and abs(cx)<810 and -850<cy<550
        if not (inside or stage or nearby_apartment or kind in ('hotel','adventure')):continue
        rnd=Random(oid)
        for j,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
            L=hypot(b[0]-a[0],b[1]-a[1])
            if L<1.0:continue
            if inside:
                e=Edge(island,a,b);_shopfront(e,m,rnd,h,.64,L>4.5)
                if L>9 and (e.uy<.43 and e.ux>.04) and j%3!=1:
                    _front_gables(e,m,h)
                if L>8 and j%3==0:
                    fx,fy,fz=e.pos(L*.42,.32,1.30);target=e.pos(L*.42,min(h-.5,9.),.28)
                    _practical(coll,'Island arcade | grazing concealed lamp',(fx,fy,fz),target,
                               240. if h<11 else 430.,(1.,.61,.33),.58)
            elif kind=='hotel':_hotel(Edge(hotel,a,b),m,rnd,h)
            elif nearby_apartment:_apartments(Edge(apart,a,b),m,h)
            else:_podium(Edge(retail,a,b),m,rnd,h)
        if inside and len(p)<24:_roof(island,p,h,m,min(3.9,max(1.6,.17*h)))
    for batch,title in ((island,'West lake | recessed shop windows, projecting cornices and sloping zinc roofs'),
                        (retail,'Jamsil podium | glass lobby, interior mullions and floor-by-floor ceiling light'),
                        (hotel,'Lotte Hotel World | stone room piers, top cornice and lit sills'),
                        (apart,'Jamsil apartments | projecting balcony courses and end piers')):
        _gated(batch.finish(coll,title))
    _shore(data,coll,m)
    coll['Appearance']='Room occupancy, façade lighting and visible interior fittings are interpreted for the opening-eve photography.'
    scene.frame_set(scene.frame_current)
