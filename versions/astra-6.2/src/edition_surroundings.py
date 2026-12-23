"""Small-scale city detail resolved in views from the lower site and from the lake."""
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector

from cinematic_night_city import Nodes
from edition_crown import visibility
from jamsil import read_asset, Batch, cap, ccw
from photography import interpolate
from site_works import Parts
from tower import Mesh, hlevel, pt

GROUP='On location | roof light wells and moving streets'
ACTIVE=((481,1152),(1321,2784))
DAY_ROAD=((1585,1668),(2197,2352))
GROUND=Path(__file__).resolve().parents[1]/'assets/edition_surroundings'


def finish(name,rgb,rough,metal=0):
    mat=bpy.data.materials.new('Seoul roof | '+name);mat.diffuse_color=(*rgb,1);mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return mat


def within(p,polygon):
    x,y=p;inside=False
    for (a,b),(c,d) in zip(polygon,polygon[1:]+polygon[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:inside=not inside
    return inside


def street_surfaces():
    for material in bpy.data.materials:
        grass=material.name.startswith('Seokchon | grass ')
        if not grass and material.name!='Jamsil | asphalt aggregate with broad reflections':
            continue
        asset,size=('aerial_grass_rock',15.) if grass else ('asphalt_02',3.)
        g=Nodes(material.node_tree)
        bs=g.t.nodes['Principled BSDF'];base=bs.inputs['Base Color']
        former=base.links[0].from_socket if base.is_linked else tuple(base.default_value)
        pos=g.n('ShaderNodeNewGeometry').outputs['Position']
        scale=g.n('ShaderNodeVectorMath',operation='SCALE')
        g.set(scale.inputs[0],pos);scale.inputs['Scale'].default_value=1/size
        # Meter-space photography sits under a slower variation in dry turf
        # and road wear. Keep the surveyed colour visible in the distance.
        macro=g.n('ShaderNodeTexNoise');g.set(macro.inputs[0],pos)
        macro.inputs['Scale'].default_value=.063 if grass else .13
        variation=g.ramp(macro.outputs['Fac'],[(.23,(.50,.47,.39)),(.79,(1.,.99,.91))],'Sun-exposed patches')
        images={}
        for field in ('diff','disp' if grass else 'rough'):
            file=GROUND/f'{asset}_{field}_2k.jpg'
            img=bpy.data.images.get(file.name) or bpy.data.images.load(str(file))
            img.colorspace_settings.name='sRGB' if field=='diff' else 'Non-Color'
            if not img.packed_file:img.pack()
            img.filepath='//assets/edition_surroundings/'+file.name
            img['Photo credit']='Rob Tuytel / Poly Haven / CC0 1.0'
            node=g.n('ShaderNodeTexImage');node.image=img
            g.set(node.inputs[0],scale.outputs[0]);images[field]=node.outputs[0]
        scan=g.rgb('MULTIPLY',images['diff'],variation)
        factor=g.n('ShaderNodeValue',label='Surface visible in the two construction wides').outputs[0]
        for frame,value in ((1,0),(1584,0),(1585,.74),(1668,.74),(1669,0),(2196,0),(2197,.74),(2352,.74),(2353,0)):
            factor.default_value=value;factor.keyframe_insert('default_value',frame=frame)
        g.set(base,g.rgb('MIX',former,scan,factor))
        if grass:
            bump=g.n('ShaderNodeBump');bump.inputs['Distance'].default_value=.095
            g.set(bump.inputs['Strength'],factor);g.set(bump.inputs['Height'],images['disp'])
            g.set(bs.inputs['Normal'],bump.outputs[0])
        else:
            rough=bs.inputs['Roughness']
            orig=rough.links[0].from_socket if rough.is_linked else rough.default_value
            g.set(rough,g.rgb('MIX',orig if not isinstance(orig,float) else (orig,)*3+(1,),images['rough'],factor))


def podium_works(col,data,palette):
    intervals=((1585,2196),(2353,2496))
    deck=Parts();apron=Batch()
    concrete=bpy.data.materials['Tower | fresh concrete']
    faces=bpy.data.materials['Tower | exposed slab edge']
    iron=palette['slate'];board=palette['concrete']
    for oid,kind,height,stage,poly in data['buildings']:
        if not stage:continue
        cap(apron,ccw(poly),.12,board)
        xs,ys=zip(*poly);step=8
        bays={}
        for x in range(round(min(xs)),round(max(xs)),step):
            for y in range(round(min(ys)),round(max(ys)),step):
                if all(within((x+dx,y+dy),poly) for dx in (0,step) for dy in (0,step)):
                    bays[x,y]=1+(x+.45*y>(max(xs)+min(xs))*.5+max(ys)*.28)
        nodes={}
        for (x,y),levels in bays.items():
            for z in range(1,levels+1):
                top=z*4.25
                deck.box((x+4,y+4,top-.13),(8,8,.26),faces)
                for dx,dy in ((0,0),(step,0),(0,step),(step,step)):
                    xy=(x+dx,y+dy);nodes[xy]=max(top,nodes.get(xy,0))
                deck.box((x+4,y+.12,top-.42),(8,.44,.49),concrete)
                deck.box((x+.12,y+4,top-.42),(.44,8,.49),concrete)
            if (x+step,y) not in bays or (x,y+step) not in bays:
                # Temporary shores support incomplete perimeter bays. Two rails
                # follow actual exposed boundaries across completed sections.
                for dx in (1.2,4.,6.8):
                    deck.box((x+dx,y+4,2.02),(.10,.10,3.80),iron)
                for dx,dy,along_x in ((step,0,False),(0,step,True)):
                    if (x+dx,y+dy) in bays:continue
                    start=Vector((x+dx,y+dy,levels*4.25))
                    direction=Vector((1,0,0) if along_x else (0,1,0))
                    for t in (0.,2.66,5.33,7.99):
                        loc=start+direction*t
                        deck.rod(loc,loc+Vector((0,0,1.10)),.034,palette['galvanized'],6)
                    for h in (.53,1.05):
                        loc=start+Vector((0,0,h));deck.rod(loc,loc+direction*step,.036,palette['taxi'],6)
        for (x,y),h in nodes.items():
            deck.box((x,y,h*.5),(.68,.68,h),concrete)
            for dx in (-.21,.21):
                for dy in (-.21,.21):
                    deck.rod((x+dx,y+dy,h),(x+dx,y+dy,h+1.63),.019,iron,6)
    visibility(apron.finish(col,'Podium works | casting aprons inside the surveyed wings'),intervals)
    visibility(deck.obj('Podium works | open concrete bays, edge shores and starter bars',col),intervals)


def upper_skyline(scene,col):
    # At 414 m the lens sees past the near OSM geometry to the river basin.
    # The separate copy preserves the projection keys of all earlier cameras.
    orig=scene.objects['Observatory | Han River basin and mountain skyline']
    background=orig.copy();background.animation_data_clear();col.objects.link(background)
    background.name='Growth | Han River skyline from the hundredth floor'
    for f in (*range(2197,2257,6),2256):
        scene.frame_set(f)
        background.location=scene.camera.matrix_world.translation
        background.keyframe_insert('location',frame=f)
    interpolate(background)
    visibility(background,((2197,2256),))


def catch_platforms(col,palette):
    """Outboard mesh with a catenary between the side ropes of each panel."""
    mat=finish('woven safety mesh',(.030,.155,.122),.78)
    g=Nodes(mat.node_tree);shader=g.t.nodes['Principled BSDF']
    uv=g.n('ShaderNodeSeparateXYZ')
    g.set(uv.inputs[0],g.n('ShaderNodeUVMap',uv_map='Net metres').outputs[0])
    strands=[]
    for axis in ('X','Y'):
        cycles=g.calc('MULTIPLY',uv.outputs[axis],52.)
        strands.append(g.calc('LESS_THAN',g.calc('PINGPONG',cycles,1.),.16))
    holes=g.n('ShaderNodeMixShader')
    g.set(holes.inputs[0],g.calc('MAXIMUM',*strands))
    g.set(holes.inputs[1],g.n('ShaderNodeBsdfTransparent').outputs[0])
    g.set(holes.inputs[2],shader.outputs[0])
    g.set(next(n for n in g.t.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'],holes.outputs[0])
    for level,span,ranges in ((13,(45,75),((1585,1668),)),(10,(54,68),((1585,1668),)),
                             (94,(43,75),((2197,2352),)),(90,(58,77),((2197,2352),))):
        z=hlevel(level)-.36
        braces=Parts();fabric=Mesh();tex=[]
        for j in range(*span,2):
            left,right=(Vector(pt(z,i,-.77)) for i in (j,j+2))
            side=(right-left).normalized();out=Vector((side.y,-side.x,0))
            a=left+out*2.28+Vector((0,0,.76));b=right+out*2.28+Vector((0,0,.76))
            braces.rod(left-Vector((0,0,.44)),a,.042,palette['galvanized'],8)
            braces.rod(left+Vector((0,0,1.07)),a,.011,palette['void'],5)
            braces.rod(a,b,.022,palette['taxi'],7)
            width=(right-left).length
            def at(u,v):
                p=left.lerp(right,u).lerp(a.lerp(b,u),v)
                p.z-=.38*sin(pi*u)*(.22+.78*v)+.17*sin(pi*v)
                return p
            for ix in range(8):
                for iy in range(3):
                    corners=((ix/8,iy/3),((ix+1)/8,iy/3),((ix+1)/8,(iy+1)/3),(ix/8,(iy+1)/3))
                    fabric.face([at(u,v) for u,v in corners],mat,True)
                    tex.extend((u*width,v*2.4) for u,v in corners)
            for ix in range(8):
                braces.rod(at(ix/8,1),at((ix+1)/8,1),.020,palette['taxi'],6)
        # The last panel closes on its own final outrigger.
        braces.rod(right-Vector((0,0,.44)),b,.042,palette['galvanized'],8)
        net=fabric.object(col,f'Work protection | suspended catch net L{level:03}')
        mapping=net.data.uv_layers.new(name='Net metres')
        mapping.data.foreach_set('uv',[v for corner in tex for v in corner])
        visibility(net,ranges)
        visibility(braces.obj(f'Work protection | outrigger tubes and edge ropes L{level:03}',col),ranges)


def building_equipment(col,data,palette):
    boxes=Parts();loops=Mesh();count=0
    for oid,kind,h,stage,poly in data['buildings']:
        if stage or not 9<h<115 or len(poly)<3:continue
        xs=[x for x,y in poly];ys=[y for x,y in poly]
        if max(xs)<-550 or min(xs)>880 or max(ys)<-400 or min(ys)>1050:continue
        cx=(max(xs)+min(xs))*.5;cy=(max(ys)+min(ys))*.5
        if (cx*cx+cy*cy)**.5<99:continue
        rng=Random(oid+11411)
        for i in range(1+(h>25)+(h>62)):
            x=rng.uniform(min(xs)+1,max(xs)-1);y=rng.uniform(min(ys)+1,max(ys)-1)
            if not all(within((x+ox,y+oy),poly) for ox in (-1.4,1.4) for oy in (-.92,.92)):continue
            # Roof-mounted packaged air handling: two concrete sleepers, blade
            # louvres, a raised plenum and a fan shroud with visible dark core.
            base=h+.035
            metal=palette['enamel'] if rng.random()<.64 else palette['galvanized']
            for s in (-.80,.80):boxes.box((x+s,y,base+.115),(.18,1.48,.23),palette['concrete'])
            boxes.box((x,y,base+.59),(2.25,1.37,.72),metal)
            for side in (-1,1):
                boxes.box((x+side*1.127,y,base+.6),(.019,1.16,.51),palette['void'])
                for j in range(4):
                    boxes.box((x+side*1.145,y,base+.42+j*.105),(.047,1.13,.028),metal)
            if i==0 and h>22:
                for sx in (-.54,.54):
                    c=Vector((x+sx,y,base+.977))
                    boxes.rod(c-Vector((0,0,.026)),c+Vector((0,0,.039)),.463,palette['galvanized'],20)
                    boxes.rod(c+Vector((0,0,.039)),c+Vector((0,0,.042)),.385,palette['void'],24)
                    for angle in (0,pi/3,2*pi/3):
                        v=Vector((cos(angle),sin(angle),0))*.35;n=Vector((-sin(angle),cos(angle),0))*.039
                        loops.face([c-v-n+Vector((0,0,.046)),c+v-n+Vector((0,0,.046)),c+v+n+Vector((0,0,.046)),c-v+n+Vector((0,0,.046))],metal)
            count+=1
    obj=boxes.obj('Jamsil | air handling plants and louvres on the surveyed roofs',col)
    visibility(obj,ACTIVE)
    grilles=loops.object(col,'Jamsil | fan guard spokes and visible motor beds')
    visibility(grilles,ACTIVE)
    return count


def vehicle_mesh(col,palette,name,paint):
    parts=Parts();body=Mesh()
    # A crowned roof, sloped windshields and inset rocker line remain legible
    # against the asphalt even when a saloon is only a few UHD pixels wide.
    row=[(-2.10,.69,.47,.75),(-1.70,.83,.36,.86),(-1.08,.87,.34,.91),
         (-.66,.70,.83,1.39),(.58,.69,.83,1.40),(1.07,.84,.35,.92),(1.76,.82,.38,.83),(2.05,.69,.47,.71)]
    for i,(a,b) in enumerate(zip(row,row[1:])):
        va=[]
        for x,w,z,top in (a,b):
            va.extend(((x,-w,z),(x,-w,top-.07),(x,-w*.81,top),(x,w*.81,top),(x,w,top-.07),(x,w,z)))
        for j in range(5):
            surface=palette['glass'] if i in (2,4) and j in (1,2,3) else paint
            body.face([va[j],va[6+j],va[7+j],va[1+j]],surface)
    parts.box((0,0,.55),(3.7,1.61,.32),paint)
    for axle in (-1.25,1.27):
        for sign in (-1,1):
            parts.rod((axle,sign*.69,.32),(axle,sign*.86,.32),.31,palette['void'],12)
            parts.rod((axle,sign*.86,.32),(axle,sign*.88,.32),.15,palette['galvanized'],12)
    for sign in (-1,1):
        parts.box((2.023,sign*.55,.654),(.047,.25,.095),palette['lamp'])
        parts.box((-2.06,sign*.56,.697),(.049,.23,.11),palette['stop'])
    for face,mi,soft in zip(parts.f,parts.ix,parts.s):
        body.face([parts.v[n] for n in face],parts.ms[mi],soft)
    return body.object(col,name)


def traffic(col,data,palette):
    roads=[]
    for oid,kind,n,bridge,poly in data['roads']:
        if bridge or kind not in ('primary','secondary','trunk') or len(poly)<2:continue
        for a,b in zip(poly,poly[1:]):
            a=Vector((*a,.047));b=Vector((*b,.047));length=(b-a).length
            mid=(a+b)*.5
            if 165<length<670 and -490<mid.x<570 and -460<mid.y<620 and mid.xy.length>105:
                roads.append((oid,a,b))
    roads.sort(key=lambda r:(r[1].xy.length,r[0]))
    prototypes=[vehicle_mesh(col,palette,'Jamsil fleet | '+label,palette[label]) for label in ('taxi','pearl','slate','pearl blue')]
    count=0
    for idx,(oid,a,b) in enumerate(roads[:22]):
        d=(b-a).normalized();n=Vector((-d.y,d.x,0))
        for side in (-1,1):
            rng=Random(oid*33+idx*16+side);dr=d*side;start=a if side>0 else b
            for k in range(2):
                source=prototypes[(idx+side+2+k)%len(prototypes)]
                ob=source.copy();ob.data=source.data;ob.name='Songpa | traffic on the surveyed carriageway';col.objects.link(ob)
                ob.rotation_euler.z=atan2(dr.y,dr.x)
                x0=(b-a).length*(.11+.27*k+.079*rng.random());speed=4.5+1.7*rng.random()
                for f0,f1 in DAY_ROAD:
                    for f in (f0,f1):
                        dist=x0+(f-f0)*speed/24
                        ob.location=start+dr*dist-n*(side*(2.05+(.12*rng.random())))
                        ob.keyframe_insert('location',frame=f)
                interpolate(ob);visibility(ob,DAY_ROAD);count+=1
    for prot in prototypes:bpy.data.objects.remove(prot,do_unlink=True)
    return count


def apply(scene):
    if bpy.data.collections.get(GROUP):raise ValueError('On-location detail already present')
    c=bpy.data.collections.new(GROUP);scene.collection.children.link(c)
    m={n:finish(n,r,g,h) for n,r,g,h in (
        ('enamel',(.32,.345,.33),.62,.33),('galvanized',(.242,.254,.258),.38,.70),
        ('void',(.016,.020,.021),.70,.11),('concrete',(.232,.227,.207),.82,.02),
        ('taxi',(.44,.134,.040),.28,.32),('pearl',(.63,.64,.59),.23,.40),
        ('slate',(.035,.043,.055),.25,.51),('pearl blue',(.097,.158,.19),.25,.51),
        ('glass',(.061,.081,.093),.12,.65),('lamp',(.67,.71,.68),.22,.22),('stop',(.25,.028,.023),.23,.29))}
    data=read_asset('jamsil-osm.json.gz')
    street_surfaces()
    podium_works(c,data,m)
    upper_skyline(scene,c)
    catch_platforms(c,m)
    c['Roof plant model count']=building_equipment(c,data,m)
    c['Road vehicle count']=traffic(c,data,m)
    c['Scene scope']='Interpreted roof equipment and road traffic on surveyed footprints and roads, not historical individual assets.'
    return c
