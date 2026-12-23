"""Period-interpreted worksite and lake promenade for the excavation and completion shots."""
import math
import random

import bpy
from mathutils import Vector

from jamsil import Batch, flat_line, weather_mat
from site_works import Parts, gate, mat as site_material


def pinned_object(parts, name, collection, frames, parent=None):
    obj = parts.obj(name, collection, parent)
    gate(obj, *frames)
    return obj


def earthworks(collection, materials):
    """A working apron and broken ground around the original 87-metre open cut."""
    inner = [(-43.51, -43.51), (43.51, -43.51), (43.51, 43.51), (-43.51, 43.51)]
    outer = [(-72, -66), (68, -69), (68, 61), (-69, 66)]
    apron = Batch()
    # The aggregate feathers into the undisturbed lot outside the vehicle route.
    slab = Parts()
    rings = []
    weights = []
    for t, opacity in [(0.,1.),(.60,1.),(.79,.93),(.94,.47),(1.,0.)]:
        points = []
        for i in range(4):
            j=(i+1)%4
            for k in range(12):
                f=k/12
                a=Vector(inner[i]).lerp(Vector(inner[j]),f)
                b=Vector(outer[i]).lerp(Vector(outer[j]),f)
                smear=t + .029*t*math.sin(3.1*k+i*2.2)
                c=a.lerp(b,smear)
                points.append((c.x,c.y,.055))
        rings.append(points)
        weights.extend([opacity]*len(points))
    verts=[p for ring in rings for p in ring]
    count=len(rings[0])
    faces=[(k*count+i,(k+1)*count+i,(k+1)*count+(i+1)%count,k*count+(i+1)%count) for k in range(len(rings)-1) for i in range(count)]
    slab.add(verts,faces,materials['aggregate'])
    working=pinned_object(slab,'Working apron | compacted aggregate fading into the site',collection,(1,102))
    opacity=working.data.attributes.new('apron_mix','FLOAT','POINT');opacity.data.foreach_set('value',weights)
    tree=materials['aggregate'].node_tree
    attr=tree.nodes.new('ShaderNodeAttribute');attr.attribute_name='apron_mix'
    sand=tree.nodes.get('Principled BSDF')
    tree.links.new(attr.outputs['Fac'],sand.inputs['Alpha'])
    roads = [
        [(-71,-58),(-59,-57),(-44,-55),(-23,-54),(-7,-55),(12,-53),(24,-50),(33,-49)],
        [(-64,-45),(-59,-36),(-58,-21),(-58,-7),(-57,5),(-54,14)],
        [(55,-63),(54,-48),(55,-35),(57,-17),(55,-3),(53,9)],
    ]
    for route in roads:
        flat_line(apron, route, .06, 4.1, materials['compacted'])
        for gap in (-1.08, 1.08):
            track = []
            for i, (x, y) in enumerate(route):
                before, after = route[max(0, i-1)], route[min(i+1,len(route)-1)]
                direction = Vector((after[0]-before[0],after[1]-before[1])).normalized()
                track.append((x-direction.y*gap, y+direction.x*gap))
            flat_line(apron, track, .067, .37, materials['rut'])
    gate(apron.finish(collection, 'Compacted working apron | traffic lanes around the cut'), 1, 102)
    fill = Parts()
    rng = random.Random(555)
    for x,y,radx,rady,h in [(23,-53,8,3.1,2.6),(31,-52.3,6,3.8,2.1),(-53,29,5.3,5,3.35),(49,30,3.6,6,2.2)]:
        rings = []
        count = 19
        for ring, (radius, high) in enumerate([(1,.03),(.77,.29),(.48,.69),(.18,.93)]):
            loop = []
            for i in range(count):
                angle = math.tau*i/count
                uneven = radius*rng.uniform(.89,1.09)
                loop.append((x+radx*uneven*math.cos(angle)+.29*ring,y+rady*uneven*math.sin(angle),.072+h*high*rng.uniform(.84,1.14)))
            rings.append(loop)
        for a,b in zip(rings,rings[1:]):
            for i in range(count):
                j=(i+1)%count
                fill.add([a[i],a[j],b[j],b[i]],[(0,1,2),(0,2,3)],materials['spoil'])
        fill.add(rings[-1],[tuple(range(count))],materials['spoil'])
    pinned_object(fill,'Spoil windrows | excavated soil and aggregate',collection,(1,102))


def lattice_crane(collection,m):
    """Tapered four-chord lattice boom, pendant reeving and a travelling reinforcement load."""
    crane = bpy.data.objects.new('Crawler crane | interpreted material lift',None)
    collection.objects.link(crane);crane.location=(-55.5,-1.5,.075);crane.rotation_euler.z=-.25
    chassis=Parts()
    for side in (-1,1):
        y=side*1.88
        chassis.box((-.36,y,.85),(6.8,.86,1.32),m['tracks'])
        for x in [-3.46,-2.34,-1.20,-.07,1.06,2.16,2.76]:
            chassis.rod((x,y-.46,.81),(x,y+.46,.81),.59,m['iron'],14)
        for i in range(37):
            x=-3.52+i*.183
            for z in [.16,1.49]:chassis.box((x,y,z),(.14,1.04,.13),m['tracks'])
    chassis.box((-.22,0,1.33),(5.6,3.8,.44),m['tracks'])
    chassis.rod((-.2,0,1.5),(-.2,0,1.95),1.74,m['iron'],30)
    chassis.box((-1.28,0,2.47),(7.15,3.52,1.1),m['mustard'])
    # Rear counterweights have individual lifting lugs and a dark horizontal break.
    for i in range(4):
        chassis.box((-3.80,0,3.09+i*.29),(1.90,3.65,.24),m['counter'])
    cab=[(-.80,2.95),(1.61,2.95),(1.66,4.35),(1.28,5.16),(-.59,5.16),(-.80,4.89)]
    window=[(-.61,3.78),(1.47,3.78),(1.49,4.28),(1.16,4.96),(-.53,4.96)]
    chassis.prism(cab,-1.72,-.17,m['mustard'])
    chassis.prism(window,-1.741,-1.722,m['cabglass'])
    chassis.box((.37,-1.758,4.37),(.082,.065,1.22),m['tracks'])
    chassis.box((-1.94,.43,3.34),(2.03,2.30,.83),m['mustard'])
    for j in range(10):
        chassis.box((-2.73+j*.16,.39,3.78),(.071,1.53,.07),m['iron'])
    for y in (-.90,.90):
        chassis.rod((.95,y,3.0),(-1.92,y,9.0),.13,m['mustard'])
        chassis.rod((-3.55,y,3.5),(-1.92,y,9.0),.078,m['tracks'])
    chassis.rod((-1.92,-1,9.0),(-1.92,1,9.0),.15,m['tracks'])
    foot = Vector((1.5,0,3.44));tip=Vector((23.7,0,26.2))
    axis=(tip-foot).normalized();vertical=Vector((-axis.z,0,axis.x));side_axis=Vector((0,1,0))
    loops=[]
    for bay in range(13):
        t=bay/12;w=.66+.29*math.sin(math.pi*t)-.40*t;d=.55+.31*math.sin(math.pi*t)-.35*t
        c=foot.lerp(tip,t)
        loops.append([c+side_axis*y*w+vertical*z*d for y,z in ((-1,-1),(1,-1),(1,1),(-1,1))])
    for i,loop in enumerate(loops):
        for j in range(4):
            k=(j+1)%4;chassis.rod(loop[j],loop[k],.047,m['mustard'],7)
            if i:
                prev=loops[i-1];chassis.rod(prev[j],loop[j],.089,m['mustard'],9)
                a,b=(prev[j],loop[k]) if i%2 else (prev[k],loop[j])
                chassis.rod(a,b,.046,m['mustard'],7)
    for y in (-.71,.71):
        chassis.rod((-1.92,y,8.99),tip+Vector((-.60,y*.52,.18)),.043,m['tracks'],7)
    chassis.rod(tip+Vector((0,-.40,0)),tip+Vector((0,.40,0)),.27,m['iron'],16)
    pinned_object(chassis,'Crawler | tracks, counterweights, lattice jib and pendant lines',collection,(1,102),crane)
    # Scale the full-length cable from its fixed sheave as the hook descends.
    cable=Parts()
    for y in (-.14,.14):cable.rod((0,y,0),(0,y,-1),.034,m['tracks'],7)
    rope=pinned_object(cable,'Live hoist wires | adjustable fall',collection,(1,102),crane)
    rope.location=tip
    cargo=Parts()
    cargo.box((0,0,-.14),(.54,.50,.48),m['counter'])
    for sign in (-1,1):
        cargo.rod((0,0,-.36),(0,sign*2.1,-1.75),.047,m['iron'],8)
    cargo.box((0,0,-1.73),(.30,4.50,.27),m['mustard'])
    for iy in [-2.1,2.1]:
        for ix in [-.48,.48]:
            cargo.rod((0,iy,-1.84),(ix,iy,-2.71),.038,m['tracks'],7)
    for row in range(4):
        for i in range(7-row):
            x=(i-(6-row)/2)*.135
            cargo.rod((x,-3.95,-2.84+row*.119),(x,4.08+(i%3)*.12,-2.84+row*.119),.069,m['rebar'],10)
    bundle=pinned_object(cargo,'Spreader and banded reinforcement | descending into excavation',collection,(1,102),crane)
    for frame,z in [(1,4.8),(37,2.96),(77,-1.82),(102,-3.1)]:
        bundle.location=(tip.x,tip.y,z);bundle.keyframe_insert('location',frame=frame)
        rope.scale.z=tip.z-z;rope.keyframe_insert('scale',frame=frame)


def retaining_hardware(collection,m):
    """Corner struts sit on the wales and leave the access and lifting paths open."""
    steel=Parts()
    def brace(a,b,depth):
        a,b=Vector(a),Vector(b);axis=(b-a).normalized()
        side=Vector((-axis.y,axis.x,0));up=Vector((0,0,1))
        def bar(width,height,offset):
            verts=[p+y*side*width/2+up*(offset+z*height/2) for p in (a,b) for y,z in ((-1,-1),(1,-1),(1,1),(-1,1))]
            steel.add(verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m['shoring'])
        bar(.055,depth,0);bar(.43,.054,depth*.5);bar(.43,.054,-depth*.5)
        for t in (.05,.50,.95):
            center=a.lerp(b,t)
            for offset in (-.13,.13):
                x=center.x+side.x*offset;y=center.y+side.y*offset
                steel.rod((x,y,center.z+depth*.5+.028),(x,y,center.z+depth*.5+.056),.045,m['iron'],6)
    for sx,sy in ((-1,-1),(-1,1),(1,1),(1,-1)):
        for z,reach in ((-3.34,8.9),(-8.42,8.3)):
            brace((sx*42.4,sy*(42.4-reach),z),(sx*(42.4-reach),sy*42.4,z),.50)
    for coord in range(-38,40,9):
        for z in (-3.31,-8.38,-13.35):
            for direction in (-1,1):
                steel.box((coord,direction*42.68,z),(.78,.20,.68),m['shoring'])
                steel.box((direction*42.68,coord,z),(.20,.78,.68),m['shoring'])
    # Flexible dewatering pipe descends the north return, clear of the stair bay.
    for a,b in zip([(12,44.5,.38),(12,42.05,.34),(12,40.85,-.45),(12,40.78,-8.3),(12,40.78,-16.4)],
                   [(12,42.05,.34),(12,40.85,-.45),(12,40.78,-8.3),(12,40.78,-16.4),(10.7,40.3,-17.02)]):
        steel.rod(a,b,.154,m['tracks'],12)
    for z in range(-16,0,2):
        steel.rod((12,40.78,z-.07),(12,40.78,z+.07),.178,m['landing'],12)
        steel.box((12,41.67,z),(.10,1.66,.12),m['iron'])
    for y in (-53.0,-51.2):
        steel.box((7,y,.15),(1.8,.23,.16),m['wood'])
    # Nested sheet steel for the temporary works. Alternating ribs catch side light.
    for layer in range(5):
        z0=.27+layer*.095
        for i in range(7):
            x=6.14+i*.243
            steel.add([(x,-55.40,z0),(x+.10,-55.4,z0+.102),(x+.10,-49.1,z0+.102),(x,-49.1,z0)],[(0,1,2,3)],m['shoring'])
            steel.add([(x+.10,-55.4,z0+.102),(x+.243,-55.4,z0),(x+.243,-49.1,z0),(x+.10,-49.1,z0+.102)],[(0,1,2,3)],m['shoring'])
    pinned_object(steel,'Excavation hardware | corner I-struts, waler plates, drainage and sheet stock',collection,(1,102))


def access_tower(collection,m):
    q=Parts()
    x,y=39.8,13.5
    # Six reversals put the stair on the pit wall while keeping the central mat clear.
    for sx in (-1,1):
        for sy in (-1,1):q.rod((x+sx*1.87,y+sy*3.7,-17.65),(x+sx*1.87,y+sy*3.7,1.04),.082,m['iron'])
    construction_floor=-17.65
    for i in range(6):
        rise=(.13-construction_floor)/6
        z=construction_floor+rise*i;side=1 if i%2 else -1
        lane=x+side*.83;yy=y+side*2.92;far=y-side*2.92
        for dx in (-.65,.65):
            q.rod((lane+dx,yy,z-.10),(lane+dx,far,z+rise-.10),.075,m['iron'])
            q.rod((lane+dx,yy,z+.99),(lane+dx,far,z+rise+.99),.041,m['rail'])
            for frac in (0,.5,1):
                a=yy+(far-yy)*frac;b=z+rise*frac
                q.rod((lane+dx,a,b),(lane+dx,a,b+1.0),.035,m['rail'])
        for j in range(17):
            frac=(j+.5)/17;q.box((lane,yy+(far-yy)*frac,z+rise*frac-.07),(1.32,.297,.096),m['landing'])
        q.box((x,far-side*.25,z+rise-.09),(3.72,1.33,.16),m['landing'])
        for front in (-1,1):
            q.rod((x+front*1.87,y-3.7,z),(x+front*1.87,y+3.7,z+rise),.042,m['iron'])
    q.box((42.13,y-3.18,.054),(3.18,1.4,.14),m['landing'])
    for dy in (-.62,.62):
        q.rod((40.54,y-3.18+dy,1.02),(43.72,y-3.18+dy,1.02),.045,m['rail'])
    pinned_object(q,'Excavation access | open switchback stairs, bracing, safety rails',collection,(1,102))


def silhouette(q, origin, yaw, height, coat, m, action='stand', worker=False, gait=1.):
    """A small posed figure with articulated legs, shoes, hands and a shaped jacket."""
    x,y,z=origin;c,s=math.cos(yaw),math.sin(yaw);scale=height/1.73
    def pt(p):
        u,v,h=p
        return (x+scale*(u*c-v*s),y+scale*(u*s+v*c),z+h*scale)
    def rod(a,b,r,material,r2=None,n=8):
        q.rod(pt(a),pt(b),r*scale,material,n,None if r2 is None else r2*scale)
    for side in (-1,1):
        step=(.23*gait if action=='walk' else .055)*side
        hip=(0,side*.105,.86);knee=(step*.58+.037,side*.12,.50);ankle=(step,side*.115,.14)
        rod(hip,knee,.101,m['cloth'],.080);rod(knee,ankle,.075,m['cloth'],.058)
        rod((step-.07,side*.115,.075),(step+.13,side*.115,.064),.069,m['tracks'],.066)
    # Flatten the body's front-to-back section and broaden the shoulder line.
    rings=[]
    for h,rx,ry in [(.80,.145,.181),(.92,.145,.183),(1.22,.147,.210),(1.37,.122,.230),(1.44,.094,.126)]:
        ring=[pt((rx*math.cos(math.tau*i/10),ry*math.sin(math.tau*i/10),h)) for i in range(10)]
        rings.append(ring)
    for a,b in zip(rings,rings[1:]):
        q.add(a+b,[(i,(i+1)%10,(i+1)%10+10,i+10) for i in range(10)],coat,True)
    skin=m['skin'];rod((.006,0,1.43),(.02,0,1.52),.078,skin)
    rod((.028,0,1.49),(.025,0,1.63),.093,skin,.110,12)
    rod((.025,0,1.63),(.005,0,1.69),.11,m['hair'],.066,12)
    if worker:
        rod((.023,0,1.636),(.018,0,1.67),.141,m['helmet'],.134,14)
        rod((.018,0,1.67),(.016,0,1.737),.124,m['helmet'],.072,14)
        for sg in (-1,1):rod((.125,sg*.103,1.32),(.14,sg*.075,.95),.018,m['reflector'])
    for side in (-1,1):
        shoulder=(0,side*.219,1.34)
        if action=='survey' or (action=='point' and side<0):
            elbow=(.14,side*.23,1.13);hand=(.32,side*.145,1.36 if action=='survey' else 1.30)
        else:
            swing=-.13*gait*side if action=='walk' else .014
            elbow=(swing+.055,side*.247,1.11);hand=(swing*.8+.081,side*.239,.90)
        rod(shoulder,elbow,.085,coat,.071);rod(elbow,hand,.067,coat,.049)
        rod(hand,(hand[0]+.02,hand[1],hand[2]-.065),.051,skin,.043)


def site_crew(collection,m):
    q=Parts()
    # Survey party keeps to the unobstructed south apron, away from the lifted load.
    x,y=-14.4,-48.0
    for angle in (.14,2.23,4.31):
        q.rod((x,y,1.29),(x+.66*math.cos(angle),y+.66*math.sin(angle),.09),.049,m['mustard'],8)
    q.box((x,y,1.40),(.29,.26,.23),m['helmet'])
    q.rod((x-.20,y,1.53),(x+.20,y,1.53),.095,m['tracks'],10)
    for at,a,action,h in [
        ((x-.48,y,.075),.04,'survey',1.73),((-17,-48.6,.075),-.2,'point',1.68),
        ((29,-46.1,.09),.62,'walk',1.77),((-50.8,6.1,.075),1.21,'stand',1.73),
        ((14.2,36.2,-17.58),2.38,'point',1.68),((16.9,35.8,-17.58),2.79,'walk',1.77)]:
        silhouette(q,at,a,h,m['vest'],m,action,True)
    pinned_object(q,'Six workers | survey instrument, attendants and floor crew',collection,(1,102))


def materials():
    specs={
        'iron':((.115,.126,.128),.49,.63),'tracks':((.046,.051,.050),.64,.41),
        'mustard':((.65,.33,.054),.47,.29),'counter':((.159,.168,.151),.61,.44),
        'cabglass':((.035,.101,.121),.14,.57),'rail':((.77,.42,.062),.53,.25),
        'shoring':((.216,.165,.104),.54,.53),'landing':((.25,.27,.255),.64,.54),'rebar':((.245,.118,.068),.59,.60),
        'cloth':((.032,.048,.069),.90,0),'skin':((.46,.266,.165),.68,.0),
        'hair':((.035,.024,.020),.80,.0),'vest':((.86,.32,.027),.65,.05),
        'helmet':((.83,.80,.68),.42,.12),'reflector':((.86,.87,.73),.38,.34),
        'cast':((.057,.066,.069),.44,.64),'wood':((.20,.095,.048),.66,.05),
        'bark':((.105,.089,.068),.84,0),'cold_coat':((.14,.21,.28),.88,0),
        'warm_coat':((.31,.105,.055),.86,0),'tan_coat':((.36,.273,.159),.83,0),
        'diffuser':((.93,.69,.44),.32,0),
    }
    m={key:site_material('cinematic / '+key,*values) for key,values in specs.items()}
    for key,lo,hi,scale in [
        ('aggregate',(.075,.073,.061),(.185,.162,.117),.18),
        ('compacted',(.097,.084,.065),(.156,.136,.101),.25),
        ('rut',(.083,.071,.053),(.130,.114,.088),.52),
        ('spoil',(.111,.078,.047),(.269,.191,.112),.69)]:
        surface=weather_mat('Working ground | '+key,lo,hi,scale,.9)
        tree=surface.node_tree;bs=tree.nodes.get('Principled BSDF')
        pos=tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=4.2
        tree.links.new(pos,noise.inputs['Vector'])
        bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.033;bump.inputs['Strength'].default_value=.27
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);tree.links.new(bump.outputs[0],bs.inputs['Normal'])
        m[key]=surface
    diffuser=m['diffuser'].node_tree.nodes.get('Principled BSDF')
    diffuser.inputs['Emission Color'].default_value=(1.,.65,.34,1.)
    for f,power in [(791,0.),(824,.7),(854,3.6),(885,4.0)]:
        diffuser.inputs['Emission Strength'].default_value=power
        diffuser.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)
    return m


def trim_old_fixtures(name, center, radius):
    """Replace only the near cartographic tree canopies and cubes during this shot."""
    obj=bpy.data.objects.get(name)
    if not obj:return
    group=bpy.data.node_groups.new('Lake promenade | clear close cartographic stand-in','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nodes=group.nodes;links=group.links
    inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
    position=nodes.new('GeometryNodeInputPosition')
    distance=nodes.new('ShaderNodeVectorMath');distance.operation='DISTANCE'
    distance.inputs[1].default_value=(*center,2.8);links.new(position.outputs['Position'],distance.inputs[0])
    compare=nodes.new('ShaderNodeMath');compare.operation='LESS_THAN';compare.inputs[1].default_value=radius
    links.new(distance.outputs['Value'],compare.inputs[0])
    delete=nodes.new('GeometryNodeDeleteGeometry');delete.domain='FACE'
    links.new(compare.outputs[0],delete.inputs['Selection']);links.new(inp.outputs[0],delete.inputs['Geometry'])
    links.new(delete.outputs['Geometry'],out.inputs[0])
    mod=obj.modifiers.new('Detailed winter waterfront | frames 791–900','NODES');mod.node_group=group
    for f,en in [(1,False),(790,False),(791,True),(900,True),(901,False)]:
        mod.show_render=en;mod.keyframe_insert('show_render',frame=f)
        mod.show_viewport=en;mod.keyframe_insert('show_viewport',frame=f)


def winter_tree(parts, u,v,h, seed, material):
    """Bare upward-sweeping scaffold, laterals and fine twigs of a winter park tree."""
    rng=random.Random(seed);base=Vector((u,v,.12))
    elbow=base+Vector((.11,-.04,h*.28))
    crown=elbow+Vector((.11,.16,h*.17))
    parts.rod(base,elbow,h*.029,material,14,h*.024)
    parts.rod(elbow,crown,h*.024,material,12,h*.018)
    def branch(p, direction, length, radius, depth):
        middle=p+direction*length*.43
        bend=Vector((direction.x*.83+rng.uniform(-.16,.16),direction.y*.83+rng.uniform(-.16,.16),direction.z+.13)).normalized()
        end=middle+bend*length*.62
        parts.rod(p,middle,radius,material,7 if depth>1 else 5,radius*.84)
        parts.rod(middle,end,radius*.84,material,7 if depth>1 else 5,max(.009,radius*.59))
        if depth==0:return
        angle=math.atan2(bend.y,bend.x)
        for turn in (-1,1):
            a=angle+rng.uniform(.34,1.14)*turn
            spread=rng.uniform(.45,.95)
            heading=Vector((math.cos(a)*spread,math.sin(a)*spread,rng.uniform(.43,1.08))).normalized()
            branch(end,heading,length*rng.uniform(.59,.78),radius*rng.uniform(.48,.68),depth-1)
        if depth>1:
            a=angle+rng.uniform(-2.7,2.7)
            shoot=Vector((math.cos(a)*.77,math.sin(a)*.77,.75)).normalized()
            branch(middle,shoot,length*.49,radius*.43,depth-2)
    for i in range(6):
        a=math.tau*i/6+rng.uniform(-.31,.31)
        d=Vector((math.cos(a)*.65,math.sin(a)*.65,rng.uniform(.83,1.37))).normalized()
        start=elbow.lerp(crown,rng.uniform(.10,1.0))
        branch(start,d,h*rng.uniform(.25,.34),h*rng.uniform(.010,.016),5)


def park_bench(q,u,v,m):
    for side in (-1,1):
        dx=u+side*.80
        q.box((dx,v,.205),(.13,.53,.38),m['cast'])
        q.rod((dx,v-.19,.31),(dx,v-.34,.83),.044,m['cast'],10)
        q.rod((dx,v+.21,.48),(dx,v+.21,.64),.032,m['cast'],10)
        q.rod((dx,v+.21,.64),(dx,v-.17,.64),.034,m['cast'],10)
    for i in range(5):q.box((u,v-.192+i*.099,.433),(2.12,.081,.075),m['wood'])
    for z in (.60,.71,.82):q.box((u,v-.29-(z-.60)*.20,z),(2.12,.078,.077),m['wood'])


def city_bicycle(q,u,v,m):
    """A parked step-through bike, with rims, spokes, mudguards and a rear rack."""
    h=.42;wheel_r=.337;axles=[Vector((u-.53,v,h)),Vector((u+.53,v,h))]
    for c in axles:
        last=None
        for j in range(33):
            a=math.tau*j/32
            p=c+Vector((wheel_r*math.cos(a),0,wheel_r*math.sin(a)))
            rim=c+(p-c)*.915
            if last is not None:
                q.rod(last,p,.023,m['tracks'],7);q.rod(c+(last-c)*.915,rim,.012,m['landing'],6)
            if j<32 and j%2==0:q.rod(c+Vector((0,.032*(-1 if j%4 else 1),0)),rim,.005,m['landing'],4)
            last=p
    crank=Vector((u-.045,v,.40));seat=Vector((u-.17,v,.98));stem=Vector((u+.40,v,.99))
    for a,b in [(axles[0],crank),(axles[0],seat),(crank,seat),(crank,stem),(seat+Vector((0,0,-.32)),stem),(stem,axles[1])]:
        q.rod(a,b,.027,m['warm_coat'],9)
    q.rod(seat,seat+Vector((0,0,.096)),.024,m['landing'],9)
    q.box((seat.x-.024,v,1.092),(.25,.16,.05),m['tracks'])
    q.rod(stem,stem+Vector((.07,0,.16)),.021,m['landing'],8)
    q.rod((stem.x+.07,v-.23,1.15),(stem.x+.07,v+.23,1.15),.019,m['tracks'],8)
    q.box((u-.54,v,.82),(.58,.16,.033),m['cast'])
    for o in (-.062,.062):q.rod(axles[0]+Vector((0,o,0)),(u-.64,v+o,.82),.012,m['cast'],7)


def promenade(collection,m):
    # This surveyed segment of the east lake runs from (160,-311.2) to (219.2,-268.2).
    center=(193.,-287.23)
    path_angle=math.atan2(43.0,59.2)
    root=bpy.data.objects.new('Seokchon | winter promenade foreground',None)
    collection.objects.link(root);root.location=(*center,0);root.rotation_euler.z=path_angle
    for obj_name in ['Seokchon Park | cherry and deciduous spring canopy','Jamsil at dusk | mapped-road lamps and park lanterns']:
        trim_old_fixtures(obj_name,center,48.)
    m['stone']=weather_mat('Seokchon | flamed granite paving',(.126,.128,.128),(.194,.193,.182),2.2,.81)
    q=Parts()
    q.box((0,-3.22,.027),(71.5,5.95,.12),m['stone'])
    for i in range(-14,15):
        u=i*2.46
        q.box((u,-.13,-.27),(2.448,.58,.73),m['landing'])
        q.box((u,-3.27,.088),(.017,5.82,.005),m['iron'])
    # Continuous low park guard with a timber handrail and three thin steel-cable infills.
    for u in [-34.5+i*2.30 for i in range(31)]:
        q.box((u,-.36,.143),(.17,.16,.105),m['cast'])
        q.box((u,-.36,.62),(.074,.094,.93),m['cast'])
    q.box((0,-.36,1.103),(69.5,.111,.085),m['wood'])
    for z in (.36,.58,.81):q.rod((-34.7,-.36,z),(34.7,-.36,z),.014,m['iron'],8)
    for u in (-13.7,-3.3,12.3,27.):park_bench(q,u,-4.87,m)
    city_bicycle(q,-8.6,-1.5,m)
    for u in (-27.,-10.8,8.4,31.):
        q.rod((u,-1.85,.09),(u,-1.85,3.57),.072,m['cast'],12,.049)
        q.rod((u,-1.85,3.52),(u,-1.35,3.66),.053,m['cast'],10)
        q.box((u,-1.29,3.64),(.37,.56,.075),m['cast'])
        q.box((u,-1.29,3.585),(.31,.45,.042),m['diffuser'])
    for u,v,h,seed in [(-11.8,-3.35,6.9,38),(12.2,-3.7,6.4,212),(-26.2,-2.9,5.6,105),(29.3,-3.7,7.2,189)]:
        winter_tree(q,u,v,h,seed,m['bark'])
    for at,angle,coat,action,h in [
       ((-8.9,-1.12,.093),1.15,'tan_coat','stand',1.74),
       ((5.20,-1.38,.093),1.94,'cold_coat','point',1.78),
       ((6.05,-1.53,.093),1.79,'warm_coat','stand',1.66),
       ((22.8,-.9,.093),1.52,'cold_coat','stand',1.68)]:
        silhouette(q,at,angle,h,m[coat],m,action)
    pinned_object(q,'Winter waterfront | jointed granite, timber seats, lamps, bicycles and bare elms',collection,(791,900),root)
    walker=Parts();other=Parts()
    for mesh,phase in [(walker,1.),(other,-1.)]:silhouette(mesh,(0,0,.093),0,1.72,m['tan_coat'],m,'walk',False,phase)
    ob=pinned_object(walker,'East lake | pedestrian passing the seats',collection,(791,900),root)
    ob.shape_key_add(name='Neutral stride');stride=ob.shape_key_add(name='Opposite step')
    for point,co in zip(stride.data,other.v):point.co=co
    for idx,frame in enumerate(range(788,914,13)):
        stride.value=float(idx%2);stride.keyframe_insert('value',frame=frame)
    for frame,u in [(791,-13.4),(900,-8.0)]:
        ob.location=(u,-3.21,0);ob.keyframe_insert('location',frame=frame)
    # Local bark and dark coats catch the warm path lights at blue hour.
    for u in (-10.8,8.4):
        light=bpy.data.lights.new('Promenade | shielded path pool','POINT')
        light.color=(1.,.70,.46);light.shadow_soft_size=.34
        for frame,energy in [(791,0),(824,8),(853,77),(890,115)]:
            light.energy=energy;light.keyframe_insert('energy',frame=frame)
        ob=bpy.data.objects.new(light.name,light);collection.objects.link(ob);ob.parent=root;ob.location=(u,-1.29,3.47)
        gate(ob,791,900)
    return root


def completion_camera(scene,collection):
    marker=next(marker for marker in scene.timeline_markers if marker.frame==791)
    original=marker.camera;camera=original.copy();camera.data=original.data.copy()
    camera.name='10 · Blue hour | pedestrian level at Seokchon Lake'
    camera.animation_data_clear();camera.data.animation_data_clear();collection.objects.link(camera)
    for frame,eye,aim,mm in [
        (791,(201.2,-293.8,1.74),(20,14,164),14.0),
        (900,(198.1,-297.0,1.88),(21,14,166),14.15)]:
        camera.location=eye;camera.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        camera.data.lens=mm;camera.data.dof.use_dof=True;camera.data.dof.aperture_fstop=12
        camera.data.dof.focus_distance=(Vector(aim)-Vector(eye)).length
        for key in ('location','rotation_euler'):camera.keyframe_insert(key,frame=frame)
        camera.data.keyframe_insert('lens',frame=frame);camera.data.dof.keyframe_insert('focus_distance',frame=frame)
    marker.camera=camera


def excavation_sun(scene):
    """A warm, low key across the work face with cooler open-sky fill."""
    current=scene.frame_current
    scene.frame_set(103)
    sun=bpy.data.objects.get('West light over the lake')
    day=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND' and n.inputs['Color'].is_linked and n.inputs['Color'].links[0].from_node.type=='TEX_ENVIRONMENT')
    strength=day.inputs['Strength'];fill=strength.default_value
    previous_rotation=sun.rotation_euler.copy()
    power=sun.data.energy;tint=tuple(sun.data.color);angle=sun.data.angle
    for frame in (1,102,103):
        local=frame<=102
        sun.rotation_euler=Vector((.56,-.82,.54)).to_track_quat('Z','Y').to_euler() if local else previous_rotation
        sun.data.energy=4.6 if local else power
        sun.data.color=(1.,.813,.633) if local else tint
        sun.data.angle=math.radians(.85) if local else angle
        strength.default_value=.36 if local else fill
        sun.keyframe_insert('rotation_euler',frame=frame)
        for k in ('energy','color','angle'):sun.data.keyframe_insert(k,frame=frame)
        strength.keyframe_insert('default_value',frame=frame)
    scene.frame_set(current)


def build_cinematic_city(scene):
    """Add the new excavation wide (1–102) and winter completion wide (791–900)."""
    name='Cinematic city | excavation and completion'
    if bpy.data.collections.get(name):
        raise ValueError('The cinematic city additions already exist in this scene')
    collection=bpy.data.collections.new(name);scene.collection.children.link(collection)
    m=materials()
    earthworks(collection,m);lattice_crane(collection,m);retaining_hardware(collection,m)
    access_tower(collection,m);site_crew(collection,m)
    promenade(collection,m);completion_camera(scene,collection)
    excavation_sun(scene)
    scene.frame_set(scene.frame_current)
    return collection
