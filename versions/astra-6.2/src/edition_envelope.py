"""A unitised wall from the occupied side, and the optical surface of the finished tower.

The support, replaceable fastener, monolithic backpan and interior finishes are
original reconstructions. Image-based city radiance comes from the credited,
packed Seoul observatory plates already used by the film.
"""
from math import cos, pi, radians, sin, tau
from random import Random

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

from panel import Bay, HEAD, SILL, LEVEL, LEFT, RIGHT
from photography import interpolate, socket_keys
from realism_evening import Graph
from site_works import Parts
from tower import Mesh, N, perimeter, hlevel
from jamsil import Batch, ccw, read_asset


FIRST,LAST=2641,2784
GROUP='Envelope edition | inside the silver wall'
TITLE='Glass 02 · 유리 안쪽에서 잠실로'
UP=Vector((0,0,1))


def shown(ob,ranges):
    values={1:True}
    for a,b in ranges:
        values.update({a-1:True,a:False,b:False,b+1:True})
    for f,hidden in sorted(values.items()):
        for prop in ('hide_render','hide_viewport'):
            setattr(ob,prop,hidden);ob.keyframe_insert(prop,frame=f)
    return ob


def enable(socket,ranges,amount=1):
    entries={1:0.}
    for a,b in ranges:
        entries.update({a-1:0.,a:amount,b:amount,b+1:0.})
    socket_keys(socket,sorted(entries.items()))


class BaySpace:
    def __init__(self):
        self.bay=Bay()
    def point(self,u,d,z):
        return self.bay.p(u,d,z+SILL)+self.bay.pivot
    def local(self,u,d,z):return self.bay.p(u,d,z+SILL)


def surface(name,base,rough,metal=0,coating=0):
    m=bpy.data.materials.new('Envelope edition | '+name);m.diffuse_color=(*base,1);m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*base,1)
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Coat Weight'].default_value=coating;p.inputs['Coat Roughness'].default_value=.18
    return m


def grained(name,lo,hi,size,rough,metal=0,coords=(1,1,1),distance=.00023):
    m=surface(name,hi,rough,metal);g=Graph(m.node_tree);p=g.tree.nodes['Principled BSDF']
    uv=g.node('ShaderNodeTexCoord').outputs['Object']
    sc=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(sc.inputs[0],uv)
    sc.inputs[1].default_value=coords
    noise=g.noise(sc.outputs[0],size,3.2)
    tone=g.ramp(noise,[(.16,lo),(.83,hi)])
    g.put(p.inputs['Base Color'],tone)
    g.put(p.inputs['Roughness'],g.math('ADD',rough-.09,g.math('MULTIPLY',.18,noise)))
    bu=g.node('ShaderNodeBump');g.put(bu.inputs['Height'],g.noise(sc.outputs[0],size*8,2))
    bu.inputs['Strength'].default_value=.27;bu.inputs['Distance'].default_value=distance
    g.put(p.inputs['Normal'],bu.outputs[0])
    return m


def palette():
    m={
        'galv':grained('zinc-flake anchor shoe',(.259,.284,.289),(.420,.438,.424),42,.42,.72),
        'sheet':grained('rolled folded lining',(.211,.231,.235),(.365,.381,.371),33,.48,.58,(.28,2.7,.52)),
        'stainless':grained('brushed exposed alloy',(.344,.364,.371),(.477,.489,.478),155,.34,.77,(.34,2.3,.71),.00008),
        'jaw':grained('tool steel micrograin',(.16,.177,.185),(.42,.436,.416),83,.28,.81,(.5,1,.28)),
        'rubber':grained('EPDM hose on the nutrunner',(.014,.022,.023),(.048,.054,.051),116,.71,.04),
        'primer':grained('mineral-coated bracket',(.204,.194,.148),(.375,.371,.305),34,.64,.42),
        'cut':surface('shadow in a line-bored hole',(.020,.028,.03),.67,.27),
        'stone':grained('sandblasted service curb',(.128,.127,.117),(.27,.260,.232),23,.87,.02,distance=.0016),
        'witness':surface('applied torque witness paint',(.49,.197,.05),.67),
        'brass':surface('lock coupling',(.383,.255,.088),.38,.63),
        'amber':surface('old amber catalyst lens',(.379,.190,.069),.35,.10),
        'wall':grained('interior champagne and graphite trim',(.087,.104,.107),(.194,.199,.179),47,.55,.38),
        'gravel':grained('light sanded masonry',(.283,.276,.239),(.411,.394,.327),69,.82),
        'case':grained('worn petrol enamel on the runner',(.020,.064,.060),(.058,.141,.124),54,.47,.31,distance=.00013),
    }
    # Zinc crystallites catch light independently of the abrasive marks on
    # the cut edges. Their pattern holds still on the panel as it settles.
    zinc=m['galv'];g=Graph(zinc.node_tree);p=g.tree.nodes['Principled BSDF']
    cell=g.node('ShaderNodeTexVoronoi');cell.inputs['Scale'].default_value=172
    g.put(cell.inputs['Vector'],g.node('ShaderNodeTexCoord').outputs['Object'])
    flakes=g.ramp(cell.outputs['Color'],[(0.,(.229,.255,.259)),(1.,(.497,.506,.488))])
    g.put(p.inputs['Base Color'],g.color('MIX',p.inputs['Base Color'].links[0].from_socket,flakes,.38))
    g.put(p.inputs['Roughness'],g.math('ADD',.365,g.math('MULTIPLY',.115,cell.outputs['Color'])))
    return m


def receiver_surfaces(scene,m):
    for name,slots in (
        ('Open bay | recessed jambs, paired sill receivers and head rail',('sheet','stainless','galv','jaw')),
        ('Unit | back-mounted anchor shoes and bolted lifting plates',('sheet','galv')),
        ('Glazing craft | fixed receptor shoes with threaded levellers',('galv','stainless','jaw')),
    ):
        obj=scene.objects[name]
        for slot,key in zip(obj.material_slots,slots,strict=True):
            slot.material=m[key]


def part(p,col,name,space,ranges=((FIRST,LAST),),bevel=0):
    ob=p.obj('Window return | '+name,col);ob.location=space.bay.pivot
    shown(ob,ranges)
    if bevel:
        mod=ob.modifiers.new('Deburred edge','BEVEL');mod.width=bevel;mod.segments=2;mod.harden_normals=True
    return ob


def tube(q,path,rad,m,sides=8,section=None):
    pts=[Vector(a) for a in path];vs=[];faces=[];prev=None
    for i,p in enumerate(pts):
        axis=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        a=axis.orthogonal() if prev is None else prev-axis*prev.dot(axis)
        a.normalize();b=axis.cross(a);prev=a
        for k in range(sides):
            ang=k*tau/sides;r=rad if not section else rad*section(i,k)
            vs.append(p+r*(a*cos(ang)+b*sin(ang)))
        if i:
            base=(i-1)*sides;faces.extend((base+k,base+(k+1)%sides,base+(k+1)%sides+sides,base+k+sides) for k in range(sides))
    q.add(vs,faces,m,True)


def fold(q,local,u1,u2,profile,material):
    pts=[local(u,d,z) for u in (u1,u2) for d,z in profile]
    n=len(profile)
    q.add(pts,[(j,j+1,n+j+1,n+j) for j in range(n-1)],material)


def nut(q,p,rad,ht,m,top=None,axis=UP):
    p=Vector(p);axis=Vector(axis).normalized()
    q.rod(p,p+axis*.002,rad*1.38,m['cut'],28)
    q.rod(p+axis*.002,p+axis*.005,rad*1.39,m['stainless'],28)
    q.rod(p+axis*.005,p+axis*(ht+.005),rad,m['galv'],6)
    if top:q.rod(p+axis*(ht+.005),p+axis*(ht+.0065),rad*.5,top,16)


def brackets(col,space,m):
    p=space.local
    q=Parts();scratch=Parts();rng=Random(201701)
    # The original levelling rod is at u=.882, depth=-.29. The inboard
    # saddle physically joins it to the steel transom bearing at the slab edge.
    for u in (.15,.85):
        def plate(lo,hi,d0,d1,z0,z1,mat):
            pts=[p(x,d,z) for z in (z0,z1) for d in (d0,d1) for x in (u+lo,u+hi)]
            q.add(pts,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(1,5,7,3),(3,7,6,2),(2,6,4,0)],mat)
        plate(-.061,.061,-.80,-.47,-.082,-.044,m['galv'])
        plate(-.061,.061,-.817,-.78,-.29,-.047,m['primer'])
        for side in (-1,1):
            lo=u+side*.048
            vertices=[p(lo+dx,d,z) for dx in (-.0022,.0022) for d,z in ((-.778,-.082),(-.487,-.082),(-.778,-.248))]
            q.add(vertices,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m['galv'])
            nut(q,p(u+side*.036,-.675,-.044),.023,.016,m,m['cut'])
        for side in (-1,1):
            x=u+.032*side
            center=p(x,-.29,.059)
            coords=[]
            for k in range(80):
                a=k*tau/13
                coords.append(center+Vector((.0122*cos(a),.0122*sin(a),.0013*(k/13)-.019)))
            tube(q,coords,.00108,m['stainless'],5)
            # Small set-out witness on the washer and connecting load plate.
            start=p(x,-.315,.0126);end=p(x,-.344,.0116)
            tube(q,[start,end],.0009,m['witness'],5)
        for i in range(39):
            x=u+rng.uniform(-.053,.053);d=rng.uniform(-.79,-.52)
            a=p(x,d,-.0425);b=p(x+rng.uniform(-.0007,.0006),d+rng.uniform(.002,.015),-.0424)
            tube(scratch,[a,b],rng.uniform(.00008,.00025),m['galv'],3)
        # Hairlines at the adjustable stop remain aligned with the actual
        # upper bearing plate after the nutrunner lifts clear.
        for i in range(52):
            x=u+rng.uniform(-.041,.041);d=rng.uniform(-.478,-.315)
            start=p(x,d,.0183)
            finish=p(x+rng.uniform(-.002,.0004),d+rng.uniform(.002,.017),.01835)
            tube(scratch,[start,finish],rng.uniform(.00009,.00023),m['stainless'],3)
        for x in (u-.023,u+.023):
            # Weld fillets between the slab-side stop and bearing. The toe
            # follows the edge of the stop and disappears behind the flange.
            path=[p(x,-.487+.0012*sin(j*1.35),.0193+.0007*cos(j*1.35))+
                  space.bay.tangent*((j-9)*.0028) for j in range(19)]
            tube(q,path,.0029,m['jaw'],9)
    # Continuous shallow nosing and the return below it leave a real recess
    # behind the sill rather than pretending the fastener floats in a shaft.
    fold(q,p,-.54,1.36,[(-.80,-.047),(-.82,-.062),(-.822,-.32),(-.875,-.341),(-1.00,-.341)],m['sheet'])
    for ua,ub in ((-.57,.14),(.18,.83),(.88,1.38)):
        fold(q,p,ua,ub,[(-.48,-.071),(-.45,-.068),(-.417,-.096),(-.16,-.096),(-.146,-.056)],m['wall'])
    for u in (-.30,-.06,.22,.46,.69,.99,1.23):
        q.rod(p(u,-.81,-.152),p(u,-.826,-.152),.013,m['cut'],17)
        q.rod(p(u,-.827,-.152),p(u,-.835,-.152),.009,m['galv'],6)
    part(q,col,'serrated slab-edge saddles, continuous folded shadow trim and threaded rods',space,((691,790),(FIRST,LAST)),.00065)
    part(scratch,col,'fine fixing marks below the level screws',space)


def operator_glove(scene,col,head):
    # Reuse the film's own posed, continuous, CC0 skinned hand. Wrist and
    # rolled cuff are sampled from the same evaluated body as the fingers.
    # Use the air tool's handle as their common rigid frame for the last turn.
    before=scene.frame_current;scene.frame_set(526)
    orig=scene.objects['107F fitter | continuous HM08 body and gauntlets']
    rig=scene.objects['107F fitter | articulated skeleton']
    deck=scene.objects['Deck datum | above the 107th floor']
    pivot=scene.objects['Connection inspection | wrench drive center']
    deps=bpy.context.evaluated_depsgraph_get();ev=orig.evaluated_get(deps)
    # Subdivision adds intermediate vertices seamlessly but does not alter
    # their world placement; selection is by the actual wrist-to-elbow line.
    me=ev.data;to_deck=deck.matrix_world.inverted()@orig.matrix_world
    pt=lambda b:deck.matrix_world.inverted()@(rig.matrix_world@rig.pose.bones[b].head)
    wrist=pt('wrist.R');elbow=pt('lowerarm01.R');forearm=(elbow-wrist).normalized()
    angle=pivot.rotation_euler.z
    grip=Vector((-2.17,1.14,.912))+Vector((cos(angle),sin(angle),0))*.218+UP*.047
    axis=Vector((cos(angle),sin(angle),0));across=Vector((-sin(angle),cos(angle),0))
    coords=[to_deck@v.co for v in me.vertices];faces=[];vout=[];index={};ids=[];mats=[]
    mesh_slots=me.materials
    # The worker's two hands overlap in this pose. Assign by connected
    # cloth faces, as nearer-wrist tests cut across the pads of curled fingers.
    glove_ids={i for i,mat in enumerate(mesh_slots) if 'knit' in mat.name or 'nitrile' in mat.name}
    gloves=[poly for poly in me.polygons if poly.material_index in glove_ids]
    adjacent={}
    for poly in gloves:
        for j in poly.vertices:adjacent.setdefault(j,[]).append(poly.index)
    start=min(adjacent,key=lambda j:(coords[j]-wrist).length_squared)
    pending=list(adjacent[start]);chosen=set()
    while pending:
        i=pending.pop()
        if i in chosen:continue
        chosen.add(i)
        for j in me.polygons[i].vertices:
            pending.extend(adjacent.pop(j,()))
    for poly in gloves:
        if poly.index not in chosen:continue
        material=mesh_slots[poly.material_index]
        if material not in mats:mats.append(material)
        f=[]
        for j in poly.vertices:
            if j not in index:
                back=coords[j]-grip
                # Increase the occupied grip diameter very slightly for the
                # larger air-tool barrel (standard ratchet grip is thinner).
                yy=back.dot(across);zz=back.z
                dist=(yy*yy+zz*zz)**.5
                expansion=1+.46*max(0.,1-dist/.068) if back.dot(forearm)<.074 else 1
                index[j]=len(vout);vout.append((.171-back.dot(axis),-yy*expansion,.137+zz*expansion))
            f.append(index[j])
        ids.append(mats.index(material));faces.append(f)
    scene.frame_set(before)
    if len(faces)<700:raise ValueError('Could not extract the original fitted arm and glove')
    def local_point(v):
        d=v-grip;return Vector((.171-d.dot(axis),-d.dot(across),.137+d.z))
    # Afixed knit cuff surrounds the terminal ring of the anatomical glove.
    # Its sleeve continues towards and beyond the camera's inboard edge.
    garment=Parts()
    start=local_point(wrist);direction=(local_point(elbow)-start).normalized()
    yarn=surface('cuff dark olive rib knit',(.056,.066,.047),.85,.02)
    sleeve=grained('worn drill at the glazier wrist',(.035,.056,.059),(.096,.122,.113),32,.87)
    from realism_construction import scanned_finish
    for mat,scale,lo,hi in ((yarn,.037,(.028,.036,.028),(.120,.133,.094)),
                           (sleeve,.091,(.029,.047,.049),(.104,.133,.125))):
        bs=scanned_finish(mat,'denim_fabric_03',scale,lo,hi,(.024,.127),(.74,.91),.00027,.90)
        bs.inputs['Sheen Weight'].default_value=.28
    # A folded hem and a tube of knitted ribs run along the wrist.
    # At this scale long ribs follow the arm and the cuff wrinkles at the seam.
    side=direction.orthogonal().normalized();up=direction.cross(side)
    rings=[]
    for j in range(27):
        t=j/26;points=[]
        for k in range(192):
            th=k*tau/192
            radius=(.037+.0045*sin(t*pi)+.00075*cos(48*th+.32*sin(pi*t))+
                    .00055*cos(11*th+6*t)+.00105*cos(6*pi*t+1.3*cos(th)))
            points.append(start+direction*(-.006+.081*t)+radius*(side*cos(th)+up*sin(th)))
        rings.append(points)
    for a,b in zip(rings,rings[1:]):
        garment.add(a+b,[(k,(k+1)%192,(k+1)%192+192,k+192) for k in range(192)],yarn,True)
    tube(garment,rings[0]+[rings[0][0]],.0013,yarn,6)
    lengths=(.065,.103,.138,.194,.245,.325,.52,.93)
    radii=(.041,.054,.052,.060,.055,.057,.064,.071)
    for j in range(len(lengths)-1):
        a=start+direction*lengths[j];b=start+direction*lengths[j+1]
        garment.rod(a,b,radii[j],sleeve,24,radii[j+1])
    arm=garment.obj('Window return | bound wrist cuff, folded sleeve and inboard forearm',col,head);shown(arm,((FIRST,2693),))
    new=bpy.data.meshes.new('Glazier grip | continuous fingers and cuff');new.from_pydata(vout,[],faces)
    # Keep the fitted pose, and shade the glazier separately from the steel
    # fitter's shared wardrobe. Knit and elastomer have different highlights.
    knit=surface('warm grey flecked nylon glove back',(.273,.253,.202),.83)
    bs=scanned_finish(knit,'denim_fabric_03',.062,(.105,.095,.073),(.350,.318,.244),
                      (.025,.139),(.73,.91),.00031,1)
    bs.inputs['Sheen Weight'].default_value=.27
    grip=grained('sandy cocoa nitrile on the finger pads',(.057,.044,.031),(.166,.120,.080),
                 185,.64,.02,distance=.00024)
    for mat in mats:new.materials.append(grip if 'nitrile' in mat.name.lower() else knit)
    new.polygons.foreach_set('material_index',ids);new.polygons.foreach_set('use_smooth',[True]*len(faces));new.update()
    hand=bpy.data.objects.new('Window return | glazier gripping the nutrunner',new);col.objects.link(hand);hand.parent=head
    shown(hand,((FIRST,2693),))
    return hand


def final_tool(scene,col,space,m):
    # A square-drive right-angle nutrunner is supported by its reaction foot
    # on the inboard saddle. Only its internal socket rotates during rundown.
    # Its high-pressure hose continues off screen to the service side.
    p=space.point;seat=p(.882,-.29,.012);stud=(p(.882,-.29,.070)-seat).normalized()
    target=seat+stud*.001;g=Parts()
    q=Parts()
    # Six internal flats fit the nut; the lower rim actually surrounds it.
    # A solid disc here would pass through the top of the levelling stud.
    bottom=[Vector((.0251*cos(k*tau/6),.0251*sin(k*tau/6),0)) for k in range(6)]
    rings=[]
    for z,r,hexagonal in ((.068,.0241,True),(.003,.0246,True),(0,.0251,True),
                          (0,.0321,False),(.0017,.033,False),(.012,.034,False),(.047,.033,False),(.056,.021,False)):
        ring=[]
        for j in range(48):
            v=bottom[j//8].lerp(bottom[(j//8+1)%6],(j%8)/8)* (r/.0251) if hexagonal else Vector((r*cos(j*tau/48),r*sin(j*tau/48),0))
            v.z=z;ring.append(v)
        rings.append(ring)
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        q.add(a+b,[(j,(j+1)%48,(j+1)%48+48,j+48) for j in range(48)],
              m['jaw'] if i<2 else m['stainless'],i>=4)
    q.rod((0,0,.056),(0,0,.081),.021,m['jaw'],24,.020)
    for i in range(14):
        a=tau*i/14
        q.rod((.0333*cos(a),.0333*sin(a),.008),(.0333*cos(a),.0333*sin(a),.021),.0006,m['cut'],5)
    q.rod((0,0,.070),(0,0,.092),.014,m['stainless'],4)
    socket=q.obj('Setting tool | chrome deep socket on the travelling head',col);shown(socket,((FIRST,2693),))
    body=bpy.data.objects.new('Setting tool | supported right-angle drive',None);col.objects.link(body);shown(body,((FIRST,2693),))
    inward=-space.bay.normal
    across=(inward-stud*inward.dot(stud)).normalized()
    mounting=Matrix((across,stud.cross(across),stud)).transposed().to_quaternion()
    body.location=target;body.rotation_euler=mounting.to_euler()
    socket.parent=body
    for z,r,r2,mat,h in ((.088,.034,.036,'jaw',.018),(.106,.036,.032,'case',.046),(.150,.031,.028,'jaw',.013)):
        g.rod((0,0,z),(0,0,z+h),r,m[mat],24,r2)
    g.rod((.003,0,.137),(.095,0,.137),.031,m['case'],24,.029)
    for x in (.049,.052,.055):
        g.rod((x,0,.137),(x+.0010,0,.137),.03075,m['case'],28)
    g.rod((.079,0,.137),(.083,0,.137),.0301,m['stainless'],28,.029)
    g.rod((.083,0,.137),(.220,0,.137),.026,m['rubber'],24,.025)
    for i in range(18):
        x=.093+i*.0065
        g.rod((x,0,.137),(x+.0021,0,.137),.0266,m['cut'],24)
    g.rod((.211,0,.137),(.241,0,.137),.023,m['stainless'],18,.016)
    g.rod((.240,0,.137),(.270,0,.137),.014,m['brass'],10)
    # The reaction shoe is visible independently of the rotating socket.
    g.box((.024,.030,.069),(.079,.014,.015),m['galv'])
    g.box((.057,.030,.042),(.014,.014,.061),m['galv'])
    g.box((.027,0,.162),(.038,.011,.0035),m['witness'])
    # Hardware at the side housing makes the direction of the gearhead visible.
    for y in (-.036,.036):
        edge=1 if y>0 else -1
        for x,z in ((-.011,.109),(.016,.144)):
            g.rod((x,y,z),(x,y+edge*.0024,z),.0057,m['cut'],14)
            g.rod((x,y+edge*.0023,z),(x,y+edge*.0036,z),.00365,m['stainless'],6)
    g.rod((.036,0,.164),(.071,0,.164),.0033,m['jaw'],9)
    g.box((.118,-.026,.131),(.081,.009,.011),m['rubber'])
    tool=g.obj('Setting tool | reaction shoe, gearhead, grip and air coupling',col,body)
    shown(tool,((FIRST,2693),))
    hose=Parts()
    path=[(.27,0,.137),(.30,-.001,.135),(.362,-.015,.115),(.47,-.027,.078),(.59,-.05,.071),(.74,-.061,.108),
          (.93,-.09,.17),(1.14,-.15,.28),(1.42,-.205,.388)]
    tube(hose,path,.0075,m['rubber'],11)
    whip=hose.obj('Setting tool | service hose behind the saddle',col,body);shown(whip,((FIRST,2693),))
    start=target.copy()
    axis=space.bay.normal
    for frame,raise_z,inboard,slide in ((2641,0,0,0),(2664,0,0,0),(2669,.003,0,0),(2675,.047,.010,.002),
                                      (2682,.115,.080,.013),(2689,.196,.26,.037),(2693,.22,.42,.071)):
        body.location=start+stud*raise_z-axis*inboard+space.bay.tangent*slide
        body.keyframe_insert('location',frame=frame)
    for frame,angle in ((2641,-22),(2646,-21),(2657,-8),(2662,-2),(2665,0),(2693,0)):
        socket.rotation_euler.z=radians(angle);socket.keyframe_insert('rotation_euler',frame=frame)
    # Give the actual levelling nut the same keyed rotation as the deep
    # socket; the stationary shank and washer remain part of the receptor.
    shoe=scene.objects['Glazing craft | fixed receptor shoes with threaded levellers']
    centre=space.local(.882,-.29,.0225)
    bm=bmesh.new();bm.from_mesh(shoe.data)
    hexagon=[f for f in bm.faces if f.material_index==2 and
             all(.019<(v.co-centre).xy.length<.026 and abs(v.co.z-centre.z)<.014 for v in f.verts)]
    if len(hexagon)!=8:raise ValueError(f'Expected eight levelling-nut faces, found {len(hexagon)}')
    bmesh.ops.delete(bm,geom=hexagon,context='FACES');bm.to_mesh(shoe.data);bm.free()
    nutmesh=Parts()
    rings=[[(r*cos(k*tau/6),r*sin(k*tau/6),z) for k in range(6)]
           for z,r in ((0,.0218),(.002,.023),(.0175,.023),(.020,.0209),(.020,.0127))]
    for a,b in zip(rings,rings[1:]):
        nutmesh.add(a+b,[(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)],m['jaw'])
    setting=nutmesh.obj('Window return | turning nut on its fixed levelling stud',col)
    setting.location=seat
    for f,ang in ((680,-22),(2641,-22),(2646,-21),(2657,-8),(2662,-2),(2665,0)):
        setting.rotation_euler=(mounting@Quaternion(UP,radians(ang))).to_euler()
        setting.keyframe_insert('rotation_euler',frame=f)
    interpolate(setting);shown(setting,((680,2784),))
    interpolate(socket);interpolate(body)
    operator_glove(scene,col,body)


def inside_camera(scene,col,space):
    p=space.point
    # World-space camera never passes the IGU or the transom. It remains on
    # the occupied side, rising above the sill and looking out across Seoul.
    path=((2641,(.579,-.703,.786),(.875,-.29,.052),56.,5.6),
          (2655,(.584,-.727,.776),(.875,-.292,.060),58.,6.3),
          (2670,(.590,-.765,.752),(.870,-.298,.083),57.,6.3),
          (2687,(.598,-.848,.770),(.834,-.23,.184),49.,7.1),
          (2710,(.502,-1.115,.88),(.762,-.12,.54),42.,7.1),
          (2738,(.080,-1.40,1.25),(.70,-.065,.91),36.,8.0),
          (2765,(-.135,-1.94,1.87),(.649,.025,1.10),32.,9.0),
          (2784,(-.226,-2.48,2.19),(.614,.055,1.15),30.,9.5))
    cam=bpy.data.cameras.new('Close-focus glazing inspection | 58 to 30 mm');cam.sensor_width=36
    cam.clip_start=.006;cam.clip_end=39000;cam.dof.use_dof=True;cam.dof.aperture_blades=9
    ob=bpy.data.objects.new(TITLE,cam);col.objects.link(ob);marker=scene.timeline_markers.new(TITLE,frame=FIRST);marker.camera=ob
    prior=None
    for f,eye,at,mm,stop in path:
        a,t=p(*eye),p(*at);ob.location=a
        rot=(t-a).to_track_quat('-Z','Y').to_euler('XYZ',prior);prior=rot.copy();ob.rotation_euler=rot
        cam.lens=mm;cam.dof.aperture_fstop=stop;cam.dof.focus_distance=(t-a).length
        ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
        cam.keyframe_insert('lens',frame=f);cam.dof.keyframe_insert('aperture_fstop',frame=f);cam.dof.keyframe_insert('focus_distance',frame=f)
    return ob


def clear_inner_view(scene,space,m):
    # Existing exterior hero material remains the weather surface. Camera-
    # and transmission-rays on the inspection see through the double IGU;
    # a Fresnel return preserves reflections from the inside face and the city.
    for name,visibility in (('Tower | Reflective coated exterior lite',.986),('Tower | Interior laminated lite',.981)):
        mat=bpy.data.materials[name];g=Graph(mat.node_tree)
        out=next(n for n in g.tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        prior=out.inputs['Surface'].links[0].from_socket
        factor=g.node('ShaderNodeValue',label='Finished unit, interior inspection')
        enable(factor.outputs[0],((FIRST,LAST),),visibility)
        # An IGU's four physical faces share the same visual pair of
        # air interfaces. A front-facing absolute incidence avoids treating
        # the outward back face of a clear sheet as total internal reflection.
        geo=g.node('ShaderNodeNewGeometry');dot=g.node('ShaderNodeVectorMath',operation='DOT_PRODUCT')
        g.put(dot.inputs[0],geo.outputs['Normal']);g.put(dot.inputs[1],geo.outputs['Incoming'])
        side=g.math('SUBTRACT',1,g.math('ABSOLUTE',dot.outputs['Value']))
        fres=g.math('ADD',.0105,g.math('MULTIPLY',.24,g.math('POWER',side,5.)))
        passglass=g.node('ShaderNodeBsdfTransparent');passglass.inputs['Color'].default_value=(.987,.993,1,1)
        spec=g.node('ShaderNodeBsdfGlossy');spec.inputs['Color'].default_value=(.92,.957,.98,1);spec.inputs['Roughness'].default_value=.057
        mu=g.node('ShaderNodeMixShader');g.put(mu.inputs[0],fres);g.put(mu.inputs[1],passglass.outputs[0]);g.put(mu.inputs[2],spec.outputs[0])
        mix=g.node('ShaderNodeMixShader');g.put(mix.inputs[0],factor.outputs[0]);g.put(mix.inputs[1],prior);g.put(mix.inputs[2],mu.outputs[0])
        g.put(out.inputs[0],mix.outputs[0])
    for mat in [bpy.data.materials['Tower | insulating glass %02d'%i] for i in range(6)]:
        g=Graph(mat.node_tree);out=next(n for n in g.tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
        prior=out.inputs['Surface'].links[0].from_socket;enabled=g.node('ShaderNodeValue',label='Exterior side of the inspection bay')
        enable(enabled.outputs[0],((FIRST,LAST),),.90)
        # Only the neighbouring cuts of glass in the actual south-west wall.
        pos=g.node('ShaderNodeNewGeometry').outputs['Position'];near=g.node('ShaderNodeVectorMath',operation='DISTANCE')
        g.put(near.inputs[0],pos);near.inputs[1].default_value=space.point(.5,0,1.65)
        distance=g.math('LESS_THAN',near.outputs['Value'],8.)
        mix=g.node('ShaderNodeMixShader');g.put(mix.inputs[0],g.math('MULTIPLY',enabled.outputs[0],distance))
        g.put(mix.inputs[1],prior);g.put(mix.inputs[2],g.node('ShaderNodeBsdfTransparent').outputs[0]);g.put(out.inputs['Surface'],mix.outputs[0])


def worklight(col,space,name,eye,target,watts,size,tint,ranges=((FIRST,LAST),)):
    data=bpy.data.lights.new(name,'AREA');data.shape='ELLIPSE';data.size,data.size_y=size;data.energy=watts;data.color=tint
    data.specular_factor=.02;data.transmission_factor=0
    ob=bpy.data.objects.new(name,data);col.objects.link(ob);ob.location=space.point(*eye)
    ob.rotation_euler=(space.point(*target)-ob.location).to_track_quat('-Z','Y').to_euler();shown(ob,ranges)
    return ob


def light_the_return(col,space):
    worklight(col,space,'Window | broad daylight in the return',(.89,-1.04,1.02),(.82,-.29,.07),33,(.72,.47),(.84,.93,1))
    worklight(col,space,'Window | reflected honey from the service floor',(.15,-.68,.55),(.79,-.33,.113),13,(.50,.24),(1,.78,.51))
    worklight(col,space,'Window | pale sky grazing the sill',(.60,.35,.61),(.80,-.38,.10),31,(1.4,.32),(.86,.92,1))
    worklight(col,space,'Window | field lamp returning the metal edge',(.16,-.72,2.4),(.41,-.02,1.31),53,(1.40,.57),(1.,.82,.62))


def external_finish(scene,col,space,m):
    tree=bpy.data.materials['Tower | Reflective coated exterior lite'].node_tree
    g=Graph(tree);bs=tree.nodes['Principled BSDF'];previous=bs.inputs['Roughness'].links[0].from_socket
    uv=g.node('ShaderNodeUVMap',uv_map='Cut lite coordinates');xy=g.node('ShaderNodeSeparateXYZ');g.put(xy.inputs[0],uv.outputs[0])
    u,v=xy.outputs['X'],xy.outputs['Y'];op=g.math
    scaled=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(scaled.inputs[0],uv.outputs[0]);scaled.inputs[1].default_value=(39.,2.1,1.)
    running=g.noise(scaled.outputs[0],1.7,2.6)
    edge=op('MINIMUM',op('MINIMUM',u,op('SUBTRACT',1,u)),op('MINIMUM',v,op('SUBTRACT',1,v)))
    rim=op('MAXIMUM',0,op('SUBTRACT',1,op('MULTIPLY',edge,26.)))
    intone=op('MULTIPLY',rim,op('MULTIPLY',.038,running))
    polish=g.node('ShaderNodeValue',label='Linear hairline on a newly set pane')
    enable(polish.outputs[0],((691,790),(FIRST,LAST)))
    g.put(bs.inputs['Roughness'],op('ADD',previous,op('MULTIPLY',polish.outputs[0],intone)))
    # Machined butyl mask and the fresh silver caps take turns reflecting a
    # warm and a cool surface as the exterior camera rises past their overlap.
    p=space.local;e=Parts()
    for x in (.021,.50,.978):
        for z0,z1 in ((.12,.52),(.583,1.45),(1.48,2.41),(2.45,3.42)):
            a=p(x,-.002,z0);b=p(x,-.002,z1)
            tube(e,[a,b],.0031,m['cut'],7)
        for y in (1.09,2.26,3.36):
            for sign in (-1,1):
                a=p(x+sign*.0058,.065,y);b=p(x+sign*.0058,.061,y+.020)
                tube(e,[a,b],.0013,m['stainless'],5)
    outside=part(e,col,'new-panel pressure cap reveals and rolled ends',space,((691,790),(FIRST,LAST)))
    moving=scene.objects['Suspended unit | top-center pivot']
    outside.parent=moving;outside.location=(0,0,0)
    # Near the end of the original installation the sheave starts to lift from
    # its slings. Roped splices and pressed metal thimbles now travel with it.
    rig=scene.objects['Hoist | twin falls, sheave, bridle and removable eyes'];q=Parts()
    peak=p(.5,-.01,HEAD+1.26-SILL)
    for x in (.15,.85):
        at=p(x,-.151,HEAD+.06-SILL);dir=(peak-at).normalized();n=dir.orthogonal().normalized();v=dir.cross(n)
        for j in range(6):
            twist=[]
            for k in range(63):
                t=k/62;ang=j*tau/6+t*tau*9.5
                tw=at.lerp(peak,t)
                twist.append(tw+.0118*(cos(ang)*n+sin(ang)*v))
            tube(q,twist,.00175,m['stainless'],4)
        for t in (.093,.119):
            c=at.lerp(peak,t);q.rod(c,c+dir*.011,.02095,m['galv'],16)
    ob=q.obj('Window installation | laid wire strands and pressed ferrules',col,rig)
    shown(ob,((691,789),))
    for idx in (0,1):
        crane=scene.objects.get('Climbing tower crane | %02d'%(idx+1))
        if not crane:continue
        a=.52 if not idx else -1.75;length=32 if not idx else 24
        def cr(x,y,z):return Vector((x*cos(a)-y*sin(a),x*sin(a)+y*cos(a),z))
        c=Parts()
        for height in range(-19,16,2):
            for x in (-.79,.79):
                for y in (-.79,.79):
                    c.rod((x,y,height-.056),(x,y,height+.07),.127,m['primer'],8)
        for x in (-.34,.34):
            c.rod((x,.33,-19.1),(x,.33,14.9),.029,m['wall'],7)
        for h in range(98):
            z=-18.9+h*.34;c.rod((-.32,.33,z),(.32,.33,z),.014,m['galv'],6)
        for x in range(-5,length,2):
            z=14.73+(x+7)*.19
            c.rod(cr(x,-.90,z+.12),cr(x,.90,z+.12),.036,m['sheet'],7)
        c.rod(cr(length*.71,-.059,14.8+(length*.71+7)*.19),
              cr(length*.71,-.059,14.8+(length*.71+7)*.19-13.8),.015,m['jaw'],7)
        obj=c.obj('Crane | mast collars, central access ladder and hoist block %02d'%idx,col,crane)
        shown(obj,((629,756+idx*7),))


def rough_water(scene):
    # A different wavelength responds in the near and far parts of this
    # physically rendered surface. Crests perturb the actual warm bank lights.
    mat=bpy.data.materials['Seokchon | wind ripples, reflected skyline and light trails']
    g=Graph(mat.node_tree);p=g.tree.nodes['Principled BSDF']
    gain=g.node('ShaderNodeValue',label='Winter completion and opening-eve lake')
    enable(gain.outputs[0],((791,1152),(1489,1584)))
    geo=g.node('ShaderNodeNewGeometry').outputs['Position']
    motion=g.node('ShaderNodeVectorMath',operation='ADD');g.put(motion.inputs[0],geo)
    for f,d in ((790,0.),(791,0.),(900,.91),(901,.91),(1152,2.68),(1489,2.68),(1584,3.43)):
        motion.inputs[1].default_value=(d*.41,d*1.23,0);motion.inputs[1].keyframe_insert('default_value',frame=f)
    previous=p.inputs['Normal'].links[0].from_socket
    for i,(xyz,scale,dist,strength,rot) in enumerate((((.18,1.12,.3),.50,.048,.52,-.45),
                                                    ((1.99,.65,1.),2.7,.0038,.24,.25))):
        rotate=g.node('ShaderNodeVectorRotate',rotation_type='Z_AXIS');g.put(rotate.inputs['Vector'],motion.outputs[0])
        rotate.inputs['Angle'].default_value=rot
        sc=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(sc.inputs[0],rotate.outputs[0]);sc.inputs[1].default_value=xyz
        wav=g.node('ShaderNodeTexWave');wav.wave_type='BANDS';wav.bands_direction='Y'
        wav.inputs['Scale'].default_value=scale;wav.inputs['Distortion'].default_value=1.95 if not i else 3.1
        wav.inputs['Detail Scale'].default_value=.72;wav.inputs['Detail'].default_value=2.2;g.put(wav.inputs['Vector'],sc.outputs[0])
        bump=g.node('ShaderNodeBump');g.put(bump.inputs['Height'],wav.outputs['Fac']);g.put(bump.inputs['Normal'],previous)
        bump.inputs['Distance'].default_value=dist;bump.inputs['Strength'].default_value=strength;previous=bump.outputs[0]
    prior=p.inputs['Normal'].links[0].from_socket
    g.put(p.inputs['Normal'],g.color('MIX',prior,previous,gain.outputs[0]))
    p.inputs['IOR'].default_value=1.333
    old=p.inputs['Roughness'].links[0].from_socket
    spatial=g.noise(motion.outputs[0],.052,2)
    new=g.math('ADD',.048,g.math('MULTIPLY',.071,spatial))
    g.put(p.inputs['Roughness'],g.color('MIX',old,new,gain.outputs[0]))


def lit_floors(col):
    # Real depths of mullions, blinds and the underside of a lit ceiling stay
    # visible around both sides of each painted room. No emission on the fins.
    q=Mesh();sheers=Mesh();rnd=Random(20170402)
    mats=[]
    for name,colour,power in (('hotel linen',(.82,.52,.30),.49),('office fluorescent',(.62,.72,.77),.53),
                              ('cream ceiling',(.95,.76,.55),.56),('blue opal',(.48,.60,.72),.37)):
        m=surface(name,tuple(c*.36 for c in colour),.59,.09)
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(*colour,1);bs.inputs['Emission Strength'].default_value=power
        mats.append(m)
    black=surface('backlit office pilaster',(.063,.079,.081),.62,.19)
    for level in range(6,119):
        if level in (40,41,73,74,105,106) or level%12==0:continue
        lo,hi=hlevel(level-1),hlevel(level);H=hi-lo
        sector=0
        while sector<N:
            cluster=rnd.choice((1,2,2,3,4,5))
            phi=tau*(sector+.5)/N
            seam=min(abs((phi-v+pi)%tau-pi) for v in (pi/2,3*pi/2))
            if rnd.random()<(.16 if level<70 else .13) and seam>.105:
                material=rnd.choice(mats);height=rnd.uniform(.11,.21) if level<70 else rnd.uniform(.20,.39)
                for j in range(sector,min(N,sector+cluster)):
                    theta=tau*j/N
                    def point(s,z,dep):return perimeter(z,theta+tau*s/N,dep)
                    if rnd.random()<.17:continue
                    # Place over the pane, but below the applied 155–230 mm
                    # deep physical pressure caps. Projected parallax across
                    # the lighted bands is set by each genuine tower facet.
                    za=hi-H*rnd.uniform(.23,.37);zb=za+height
                    q.face([point(.17,za,.003),point(.80,za,.003),point(.80,zb,.003),point(.17,zb,.003)],material)
                    if rnd.random()<.39:
                        cut=rnd.uniform(.28,.71)
                        sheers.face([point(cut-.042,za-.03,.013),point(cut+.042,za-.03,.013),
                                     point(cut+.042,zb+.02,.013),point(cut-.042,zb+.02,.013)],black)
            sector+=cluster
    for mesh,label in ((q,'set-back ceiling ribbons in occupied zones'),(sheers,'interior window mullions in silhouette')):
        o=mesh.object(col,'Opening eve | '+label);shown(o,((860,1152),(1489,1584)))


def waterfront(col,m):
    from cinematic_night_city import Edge
    data=read_asset('jamsil-osm.json.gz')
    batch=Batch();returns=Batch()
    glowing=[]
    for i,(colr,lum) in enumerate((((.95,.59,.288),1.36),((.77,.742,.57),.99),((.52,.62,.67),.60))):
        mat=surface('shore window light '+str(i),tuple(.31*c for c in colr),.56,.085)
        sh=mat.node_tree.nodes['Principled BSDF'];sh.inputs['Emission Color'].default_value=(*colr,1)
        sh.inputs['Emission Strength'].default_value=lum;glowing.append(mat)
    targets={714737979,714737953,714737985,73533847,1216011532,26281660,606461831,606461832}
    for oid,kind,h,stage,outline in data['buildings']:
        if oid not in targets:continue
        r=Random(oid);poly=ccw(outline)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            edge=Edge(batch,a,b);ret=Edge(returns,a,b);L=edge.len
            if L<4.7:continue
            count=max(1,int(L/4.7));pitch=L/count
            island=oid not in (26281660,606461831,606461832);opening=.52 if island else .77
            for j in range(count):
                if r.random()>opening:continue
                c=(j+.5)*pitch;w=min(3.5,pitch*.73);z=r.uniform(.72,1.15)
                material=r.choice(glowing if not island else glowing[:2]);z2=min(h-1.2,z+2.15)
                # Stand out past the formerly flat shop glass and make a
                # thin spring canopy silhouette at head height cross the light.
                edge.face(c-w*.5,c+w*.5,z,z2,.57,material)
                ret.face(c-w*.50,c-w*.50+.12,z-.04,z2+.08,.66,m['wall'])
                ret.face(c-.035,c+.036,z,z2+.075,.66,m['wall'])
                ret.face(c-w*.50,c+w*.50,z2-.26,z2-.20,.67,m['sheet'])
                ret.shelf(c-w*.55,c+w*.55,z2+.09,.71,.14,m['primer'])
                if not island and r.random()<.49:
                    zz=6.2+r.uniform(-.4,.37)
                    edge.face(c-w*.46,c+w*.46,zz,zz+.19,.41,material)
            if L<12 or r.random()>.63:continue
            # Architectural light grazes a local curb rather than outlining
            # a whole building with the same intensity.
            u=L*.5;under=min(h-.85,5.1)
            ret.shelf(u-L*.28,u+L*.28,under,.36,.91,m['sheet'])
            edge.face(u-L*.18,u+L*.18,under-.10,under-.07,.86,glowing[1])
    for b,n in ((batch,'individually occupied waterfront interiors'),(returns,'shop canopies, dividers and parapet undersides')):
        ob=b.finish(col,'Seokchon opening eve | '+n);shown(ob,((866,1152),(1489,1584)))
    # Low grazing lights are aimed down the shore and away from the camera.
    # The relative heights follow the scene's -2.4 m water level.
    for i,(eye,aim,w,h,power,temp) in enumerate((
            ((-137,-153,3.6),(-117,-147,-.2),8.2,1.4,1550,(1,.57,.29)),
            ((-265,-264,3.1),(-258,-249,.2),6.4,1.1,1270,(1,.72,.43)),
            ((25,-72,2.7),(31,-62,.45),4.6,1.8,970,(.78,.84,.89)),
            ((221,-266,3.7),(212,-260,.15),5.5,1.1,1050,(1,.67,.38)))):
        ld=bpy.data.lights.new('Settled shore light %02d'%i,'AREA');ld.shape='RECTANGLE'
        ld.size=w;ld.size_y=h;ld.energy=power;ld.color=temp
        lamp=bpy.data.objects.new(ld.name,ld);col.objects.link(lamp);lamp.location=eye
        lamp.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler();shown(lamp,((866,1152),(1489,1584)))


def night_raking_glass(scene,col):
    # The lantern's two silver faces and the continuous vertical cut catch a
    # cool indirect wash even as the lower, occupied office floors stay dark.
    # Sources are off camera; actual materials compute the response.
    for i,(eye,target,w,h,power,tint) in enumerate((
        ((-47,-98,454),(-13,-5,512),24,72,62000,(.64,.81,1.)),
        ((-72,68,467),(-8,6,502),32,62,48000,(.96,.81,.63)),
        ((109,-30,187),(20,-13,202),42,39,6700,(.65,.79,.96)))):
        d=bpy.data.lights.new('Opening eve | reflected city wash %02d'%i,'AREA')
        d.shape='ELLIPSE';d.size=w;d.size_y=h;d.color=tint;d.diffuse_factor=.24;d.specular_factor=0;d.transmission_factor=0
        ob=bpy.data.objects.new(d.name,d);col.objects.link(ob);ob.location=eye
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
        for f,factor in ((790,0),(791,.0),(855,.18),(901,.89),(952,.91),(1009,1.0),(1103,.88),
                         (1152,.81),(1153,0),(1488,0),(1489,.81),(1584,.65),(1585,0)):
            d.energy=power*factor;d.keyframe_insert('energy',frame=f)
        shown(ob,((791,1152),(1489,1584)))
    # Brighter yet self-contained interior suites form floor-height groupings.
    for m in bpy.data.materials:
        if not m.name.startswith('Tower | insulating glass '):continue
        g=Graph(m.node_tree);bs=g.tree.nodes['Principled BSDF'];e=bs.inputs['Emission Color']
        if not e.links:continue
        base=e.links[0].from_socket
        val=g.node('ShaderNodeValue',label='Subtle occupied rooms over the lake')
        enable(val.outputs[0],((865,1152),(1489,1584)),.85)
        occ=g.math('GREATER_THAN',g.attr('Real room occupancy'),.31)
        uv=g.node('ShaderNodeUVMap',uv_map='Room coordinates');axis=g.node('ShaderNodeSeparateXYZ')
        g.put(axis.inputs[0],uv.outputs[0]);v=axis.outputs['Y'];u=axis.outputs['X']
        bay=g.math('MULTIPLY',g.math('GREATER_THAN',u,.10),g.math('LESS_THAN',u,.87))
        band=g.math('MULTIPLY',g.math('GREATER_THAN',v,.56),g.math('LESS_THAN',v,.88))
        strength=g.math('MULTIPLY',g.math('MULTIPLY',occ,band),g.math('MULTIPLY',bay,val.outputs[0]))
        colour=g.ramp(g.attr('Real room temperature'),[(0.0,(.048,.029,.012)),(.50,(.036,.034,.027)),(1.,(.020,.036,.051))])
        g.put(e,g.color('ADD',base,g.color('MULTIPLY',colour,strength)))


def residual_light(scene):
    # Retain the existing digital particle trajectories and their exact cues.
    # Modulate the color of the residual photographic volume from a common hot
    # centre to a cooler, translucent downwind edge as the visual light fades.
    mat=bpy.data.materials.get('Photography | fine haze after the bursts')
    if not mat:return
    g=Graph(mat.node_tree);vol=next((n for n in g.tree.nodes if n.type=='PRINCIPLED_VOLUME'),None)
    if not vol:return
    geo=g.node('ShaderNodeTexCoord').outputs['Generated'];obj=g.node('ShaderNodeObjectInfo')
    ns=g.noise(geo,6.2,4.1);wisp=g.ramp(ns,[(.10,(.41,.43,.49)),(.48,(.68,.647,.61)),(.84,(.927,.775,.614))])
    old=vol.inputs['Emission Color'].links[0].from_socket
    tint=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(tint.inputs[0],old);g.put(tint.inputs[1],wisp)
    g.put(vol.inputs['Emission Color'],tint.outputs['Vector'])
    d=vol.inputs['Density'].links[0].from_socket
    factor=g.math('ADD',.71,g.math('MULTIPLY',.61,ns));g.put(vol.inputs['Density'],g.math('MULTIPLY',d,factor))
    vol.inputs['Anisotropy'].default_value=.36


def apply(scene):
    if bpy.data.collections.get(GROUP):raise ValueError('Envelope edition already installed')
    f=scene.frame_current
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    space=BaySpace();m=palette()
    receiver_surfaces(scene,m)
    brackets(col,space,m);final_tool(scene,col,space,m);clear_inner_view(scene,space,m)
    light_the_return(col,space);inside_camera(scene,col,space)
    external_finish(scene,col,space,m)
    rough_water(scene);lit_floors(col);waterfront(col,m);residual_light(scene);night_raking_glass(scene,col)
    col['Context']=776
    col['Sill elevation, metres']=SILL
    col['Construction record']='The underlying unit addresses the published upper envelope; fixing geometry and installation operation are interpretive.'
    scene.frame_set(f)
    return col
