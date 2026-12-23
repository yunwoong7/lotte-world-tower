"""Photographic worksite materials and camera blocking for the excavation, pour and erection deck.

The eleven packed 2K maps are CC0, published at polyhaven.com/a/<asset>.
Rob Tuytel photographed aerial_mud_1. Amal Kumar authored excavated_soil_wall and
rusty_metal_04. Denim_fabric_03 was photographed by colormass and processed by
Rico Cilliers. Charlotte Baglioni photographed gravel_concrete_02, processed by Dario Barresi. Asset and licence URLs are also stored on each image datablock.
"""
from math import atan2, cos, exp, pi, radians, sin, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector

from photography import interpolate
from site_works import Parts

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'realism_construction'


def photograph(name, channel):
    filename=f'{name}_{channel}.jpg'
    image=bpy.data.images.get('Worksite scan | '+filename)
    if image:return image
    image=bpy.data.images.load(str(ASSETS/filename),check_existing=True)
    image.name='Worksite scan | '+filename
    image.colorspace_settings.name='sRGB' if channel=='diff' else 'Non-Color'
    image['Asset source']='https://polyhaven.com/a/'+name
    image['Licence']='CC0 1.0 • https://polyhaven.com/license'
    image.pack()
    image.filepath='//assets/realism_construction/'+filename
    return image


def mapping(material,size,warp=0):
    tree=material.node_tree;nodes=tree.nodes;links=tree.links
    coordinate=nodes.new('ShaderNodeTexCoord').outputs['Object']
    scale=nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=1/size
    links.new(coordinate,scale.inputs[0])
    if not warp:return scale.outputs[0]
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=.72/size
    noise.inputs['Detail'].default_value=2.3;links.new(coordinate,noise.inputs['Vector'])
    uneven=nodes.new('ShaderNodeVectorMath');uneven.operation='SCALE';uneven.inputs['Scale'].default_value=warp
    links.new(noise.outputs['Color'],uneven.inputs[0])
    combined=nodes.new('ShaderNodeVectorMath');combined.operation='ADD'
    links.new(scale.outputs[0],combined.inputs[0]);links.new(uneven.outputs[0],combined.inputs[1])
    return combined.outputs[0]


def photo_node(material,vec,name,channel):
    tree=material.node_tree;node=tree.nodes.new('ShaderNodeTexImage')
    node.image=photograph(name,channel);node.projection='BOX';node.projection_blend=.19
    node.extension='REPEAT';node.interpolation='Linear';node.label=name+' / '+channel
    tree.links.new(vec,node.inputs['Vector'])
    return node.outputs['Color']


def ramp(tree,src,low,high,minimum=.04,maximum=.50):
    node=tree.nodes.new('ShaderNodeValToRGB')
    a,b=node.color_ramp.elements;a.position=minimum;b.position=maximum
    a.color=(*low,1);b.color=(*high,1)
    tree.links.new(src,node.inputs[0]);return node.outputs['Color']


def add_grain(tree,shader,height,distance,strength):
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=distance;bump.inputs['Strength'].default_value=strength
    tree.links.new(height,bump.inputs['Height'])
    if shader.inputs['Normal'].is_linked:tree.links.new(shader.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])


def muddy_surface(material,wall=False,tracks=.65):
    t=material.node_tree;bs=t.nodes.get('Principled BSDF')
    mud=mapping(material,8.0,.70);cut=mapping(material,2.0,.51)
    photo=photo_node(material,cut,'excavated_soil_wall','diff')
    # Combine the 8 m surveyed ruts with independent soil strata to prevent the
    # same crawler track from repeating in a grid across an entire 90 m worksite.
    ground=photo_node(material,mud,'aerial_mud_1','diff')
    disp_mud=photo_node(material,mud,'aerial_mud_1','disp')
    disp_wall=photo_node(material,cut,'excavated_soil_wall','disp')
    earth=ramp(t,photo,(.052,.039,.026),(.300,.204,.105),.040,.157)
    ruts=ramp(t,ground,(.033,.030,.026),(.258,.216,.146),.014,.115)
    blend=t.nodes.new('ShaderNodeMixRGB')
    blend.inputs[0].default_value=.12 if wall else tracks
    t.links.new(earth,blend.inputs[1]);t.links.new(ruts,blend.inputs[2]);t.links.new(blend.outputs[0],bs.inputs['Base Color'])
    rough=photo_node(material,mud,'aerial_mud_1','rough')
    rr=t.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.40 if not wall else .68;rr.inputs['To Max'].default_value=.94
    t.links.new(rough,rr.inputs['Value']);t.links.new(rr.outputs['Result'],bs.inputs['Roughness'])
    add_grain(t,bs,disp_wall if wall else disp_mud,.057 if wall else .053,.75)


def scanned_finish(material,asset,size,low,high,color_limits,roughness,bump,amount=.88):
    """Retain the original base tone and add measured oxidation, aggregate or weave."""
    t=material.node_tree;bs=t.nodes.get('Principled BSDF');vec=mapping(material,size)
    if material.name=='Placement | falling cement and sand':
        move=t.nodes.new('ShaderNodeVectorMath');move.operation='ADD';t.links.new(vec,move.inputs[0])
        for f,z in [(103,0.),(200,8.08)]:
            move.inputs[1].default_value=(0.,0.,z);move.inputs[1].keyframe_insert('default_value',frame=f)
        vec=move.outputs[0];interpolate(t)
    pic=photo_node(material,vec,asset,'diff')
    swatch=ramp(t,pic,low,high,*color_limits)
    blend=t.nodes.new('ShaderNodeMixRGB');blend.inputs[0].default_value=amount
    if bs.inputs['Base Color'].is_linked:t.links.new(bs.inputs['Base Color'].links[0].from_socket,blend.inputs[1])
    else:blend.inputs[1].default_value=bs.inputs['Base Color'].default_value
    t.links.new(swatch,blend.inputs[2]);t.links.new(blend.outputs[0],bs.inputs['Base Color'])
    measured=photo_node(material,vec,asset,'rough')
    rr=t.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=roughness[0];rr.inputs['To Max'].default_value=roughness[1]
    t.links.new(measured,rr.inputs['Value']);t.links.new(rr.outputs['Result'],bs.inputs['Roughness'])
    add_grain(t,bs,pic,bump,.38)
    return bs


def field_materials():
    get=bpy.data.materials.get
    for name,weight in [('aggregate',.64),('compacted',.91),('rut',.96),('spoil',.15)]:
        if m:=get('Working ground | '+name):muddy_surface(m,tracks=weight)
    for name in ['Tower | earth','Site works | mud']:
        if m:=get(name):muddy_surface(m,wall=True)
    for name in ['Tower | mill scale in shade','Tower | lower mat steel','Tower | oxidised bar',
                 'Site works | cinematic / rebar','Tower | mud steel','Site works | cinematic / shoring']:
        m=get(name)
        if m:
            scanned_finish(m,'rusty_metal_04',.81,(.037,.032,.026),(.243,.160,.100),(.017,.45),(.37,.69),.0012)
    if m:=get('Tower | polished crowns of rolled ribs'):
        scanned_finish(m,'rusty_metal_04',.83,(.089,.068,.048),(.344,.269,.176),(.017,.45),(.32,.55),.00035)
    for name in ['Placement | wet cement paste','Placement | falling cement and sand','Placement | cement below top steel']:
        m=get(name)
        if m:
            bs=scanned_finish(m,'gravel_concrete_02',.39,(.056,.058,.049),(.175,.175,.148),(.12,.43),(.36,.54),.00135,.74)
            # Fine grains show through the grey cement skin; the water film is
            # limited to isolated depressions rather than a full glossy coat.
            if bs.inputs['Coat Weight'].is_linked:
                socket=bs.inputs['Coat Weight'];previous=socket.links[0].from_socket
                mask=m.node_tree.nodes.new('ShaderNodeMath');mask.operation='MULTIPLY';mask.inputs[1].default_value=.55
                m.node_tree.links.new(previous,mask.inputs[0]);m.node_tree.links.new(mask.outputs[0],socket)
            bs.inputs['Coat Roughness'].default_value=.28
    for name,lo,hi in [
        ('faded navy duck canvas',(.018,.032,.044),(.084,.118,.134)),
        ('charcoal drill',(.023,.032,.033),(.091,.108,.105)),
        ('woven amber hi-vis',(.242,.067,.011),(.715,.239,.041)),
        ('suede and knit gloves',(.09,.062,.040),(.229,.172,.102)),
        ('braided textile web',(.025,.038,.042),(.090,.106,.098))]:
        if m:=get('Tower | '+name):
            bs=scanned_finish(m,'denim_fabric_03',.271,lo,hi,(.040,.119),(.69,.94),.0008,.81)
            bs.inputs['Sheen Weight'].default_value=.22
    for name in ['ochre helmet shell','ivory helmet shell']:
        if m:=get('Tower | '+name):
            bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.46
            bs.inputs['Coat Weight'].default_value=.08
    return get('Working ground | aggregate'),get('Working ground | spoil')


def gate(obj,start,end):
    for frame,hidden in [(1,start!=1),(max(1,start-1),True),(start,False),(end,False),(end+1,True),(1584,True)]:
        for attr in ('hide_render','hide_viewport'):
            setattr(obj,attr,hidden);obj.keyframe_insert(attr,frame=frame)


def mesh_object(collection,name,verts,faces,material):
    geom=bpy.data.meshes.new(name);geom.from_pydata(verts,[],faces);geom.materials.append(material);geom.update()
    ob=bpy.data.objects.new(name,geom);collection.objects.link(ob);return ob


def ground_detail(collection,ground,earth):
    rng=Random(24309);n=107;verts=[];faces=[]
    for j in range(n):
        for i in range(n):
            x=-43.34+i*86.68/(n-1);y=-43.34+j*86.68/(n-1)
            if i not in (0,n-1):x+=rng.uniform(-.20,.20)
            if j not in (0,n-1):y+=rng.uniform(-.20,.20)
            # Compacted travel lanes, slumped spoil and shallow permeable low points.
            ridge=exp(-((y-16.2-.12*x)/7.0)**2)
            ruts=cos(2.9*(y-.10*x))*.046*ridge
            h=.055*sin(.43*x+.8*sin(.35*y))+.073*sin(.36*y-.23*x)+rng.uniform(-.043,.043)+ruts
            verts.append((x,y,-17.585+h))
            if i and j:
                ix=j*n+i;faces.extend([(ix-n-1,ix-n,ix),(ix-n-1,ix,ix-1)])
    floor=mesh_object(collection,'Working formation | scarified subgrade over the pile field',verts,faces,ground)
    floor.data.polygons.foreach_set('use_smooth',np.full(len(faces),True));gate(floor,1,102)
    berm=bpy.data.objects.get('Spoil windrows | excavated soil and aggregate')
    if berm:
        mod=berm.modifiers.new('Slumped spoil silhouette','SUBSURF');mod.levels=2;mod.render_levels=2
        texture=bpy.data.textures.new('Uneven soil at the spoil crest',type='CLOUDS');texture.noise_scale=.56
        mod=berm.modifiers.new('Excavator bucket spoil and loose clods','DISPLACE');mod.texture=texture;mod.strength=.42;mod.mid_level=.48
    # Broken clay and grey stones at the windrow toes catch the grazing sunlight.
    shapes=[];polys=[]
    for cx,cy,ax,ay,base,count in [(23,-53,8.4,3.6,.073,470),(31,-52.3,6.7,4.15,.075,260),(-53,29,6.,5.4,.076,330),(49,30,4.2,6.5,.075,280),
                                   (7,-9,25,15,-17.54,520),(-18.2,7,18,20,-17.54,350)]:
        for j in range(count):
            a=rng.random()*tau;r=rng.uniform(.72,1.46) if base>0 else rng.random()**.53
            x=cx+ax*r*cos(a);y=cy+ay*r*sin(a);rad=.030+(rng.random()**3)*(.43 if base>0 else .31)
            offset=len(shapes);rot=rng.uniform(0,tau);squish=rng.uniform(.72,1.36)
            for ring,h in [(1,-.02),(.69,.49),(.24,.96)]:
                for k in range(6):
                    angle=rot+k*tau/6+rng.uniform(-.18,.18)
                    q=rad*ring*rng.uniform(.73,1.15)
                    shapes.append((x+q*cos(angle),y+q*squish*sin(angle),base+rad*h*rng.uniform(.6,1.26)))
            for row in range(2):
                for k in range(6):
                    idx=offset+row*6;polys.append((idx+k,idx+(k+1)%6,idx+(k+1)%6+6,idx+k+6))
            polys.append(tuple(offset+12+k for k in range(6)))
    fragments=mesh_object(collection,'Spoil detail | clay clods, rock chips and pile-head debris',shapes,polys,earth)
    gate(fragments,1,102)


def solid(name,rgb,rough,metal=0):
    m=bpy.data.materials.new('On site | '+name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m


def workwear(collection):
    cloth=bpy.data.materials['Tower | braided textile web']
    thread=solid('sand-coloured harness stitching',(.375,.315,.205),.84)
    steel=solid('galvanized dorsal ring',(.239,.241,.207),.36,.76)
    nape=solid('dark knitted nape protection',(.039,.044,.042),.89)
    scanned_finish(nape,'denim_fabric_03',.163,(.019,.023,.023),(.058,.062,.056),(.043,.117),(.73,.93),.00039,.76)
    for who in ('spotter','fitter'):
        root=bpy.data.objects['Erection crew | '+who]
        pivot=next(c for c in root.children if 'weight over' in c.name)
        head=next(c for c in pivot.children if 'face and' in c.name)
        q=Parts()
        # Gaiter follows the actual head when the signalman turns. Its turned hem
        # sits below the rear suspension cradle; the visor and front face stay open.
        for j in range(5):
            heights=(.004,.042,.086,.147,.197,.222)
            dims=[(.074,.062),(.079,.074),(.089,.083),(.101,.093),(.104,.102),(.101,.105)]
            for i in range(30):
                a=pi*.80 + i*(1.40*pi/30);b=pi*.80+(i+1)*(1.40*pi/30)
                def p(h,k):
                    rx,ry=dims[k];fold=.0024*sin(7*h+18*heights[k])+.0015*cos(9*h-22*heights[k])
                    return ((rx+fold)*cos(h),(ry+fold)*sin(h)-.012,heights[k]+.003*sin(3*h))
                q.add([p(a,j),p(b,j),p(b,j+1),p(a,j+1)],[(0,1,2,3)],nape,True)
        # Ratchet and suspension around the nape of the hard hat.
        for a,b in zip(np.linspace(pi,2*pi,28)[:-1],np.linspace(pi,2*pi,28)[1:]):
            q.add([(.105*cos(a),.105*sin(a)-.013,.190),(.105*cos(b),.105*sin(b)-.013,.190),
                   (.106*cos(b),.107*sin(b)-.013,.211),(.106*cos(a),.107*sin(a)-.013,.211)],[(0,1,2,3)],cloth)
        q.box((0,-.124,.197),(.073,.017,.032),cloth)
        q.rod((0,-.132,.20),(0,-.143,.20),.020,steel,16)
        hood=q.obj('Erection crew | neck gaiter and rear helmet cradle',collection,head);gate(hood,481,570)
        back=Parts()
        def strap(start,end,width):
            start=Vector(start);end=Vector(end)
            along=end-start
            across=Vector((along.z,0,-along.x)).normalized()*width/2
            segments=12;pts=[]
            for i in range(segments+1):
                u=i/segments;p=start.lerp(end,u);p.y-=.011*sin(pi*u)
                pts.append(p)
            for i in range(segments):
                a,b=pts[i:i+2]
                back.add([a-across,b-across,b+across,a+across],[(0,1,2,3)],cloth)
                if i%2==0:
                    for k in (-.80,.80):back.rod(a+across*k+Vector((0,-.001,0)),b+across*k+Vector((0,-.001,0)),.0015,thread,5)
        # Garment coordinates are relative to the upper-body pivot at 0.915 m.
        for sign in (-1,1):
            strap((sign*.115,-.103,.548),(sign*.026,-.167,.351),.041)
            strap((sign*.031,-.167,.316),(sign*.134,-.116,.080),.040)
            back.box((sign*.086,-.155,.192),(.047,.011,.024),steel)
        chain=[(-.037,-.170,.330),(-.036,-.177,.361),(-.023,-.181,.382),(.002,-.181,.386),(.025,-.181,.377),(.039,-.176,.353),(.039,-.170,.330),(-.037,-.170,.330)]
        for a,b in zip(chain,chain[1:]):back.rod(a,b,.0052,steel,9)
        back.box((.0,-.167,.329),(.083,.013,.033),cloth)
        rig=back.obj('Erection crew | sewn back harness, adjusters and dorsal D-ring',collection,pivot);gate(rig,481,570)
        # Cloth creases follow the garment around its waist and shoulder; these
        # deform the silhouetted edge as well as the normal seen by the work light.
        body=next(c for c in pivot.children if 'workwear, harness and radio' in c.name)
        mesh=body.data.copy();body.data=mesh
        cloth_indices={i for i,a in enumerate(mesh.materials) if any(k in a.name for k in ('duck canvas','woven amber','webbing'))}
        selected={v for face in mesh.polygons if face.material_index in cloth_indices for v in face.vertices}
        for idx in selected:
            vert=mesh.vertices[idx];x,y,z=vert.co;radius=max(.042,(x*x+y*y)**.5);az=atan2(y,x)
            waist=exp(-((z-1.105)/.17)**2)
            tilt=.025*sin(az*2+.4)+.015*cos(az*3-1.)
            fold=.0075*sin((z-tilt)*73.+1.2*sin(4*az))*(.39+.61*waist)+.0035*cos(7*az+4*z)
            vert.co.x+=x/radius*fold;vert.co.y+=y/radius*fold
        mesh.update()


def staged_steel(collection):
    deck=bpy.data.objects['Deck datum | above the 107th floor'];q=Parts()
    metal=solid('oxide on a lifted diagonal',(.242,.105,.050),.56,.48)
    scanned_finish(metal,'rusty_metal_04',1.68,(.075,.055,.038),(.295,.176,.076),(.023,.49),(.39,.69),.00125)
    mill=solid('ground lifting lug',(.143,.143,.125),.43,.67)
    lined=solid('worn lifting webbing',(.247,.203,.099),.81)
    a=Vector((-3.48,5.52,-.70));b=Vector((.05,5.96,1.61));axis=(b-a).normalized()
    across=axis.cross(Vector((0,0,1))).normalized();n=axis.cross(across);segments=40
    # An open, bevelled tube; its dark bore and metal cut face remain readable at the far rail.
    for i in range(segments):
        angle=2*pi*i/segments;other=2*pi*(i+1)/segments
        def at(t,ang,r):return a.lerp(b,t)+(across*cos(ang)+n*sin(ang))*r
        q.add([at(0,angle,.193),at(0,other,.193),at(1,other,.193),at(1,angle,.193)],[(0,1,2,3)],metal,True)
        q.add([at(1,angle,.193),at(1,other,.193),at(1,other,.161),at(1,angle,.161)],[(0,1,2,3)],mill)
        q.add([at(.88,angle,.161),at(1,angle,.161),at(1,other,.161),at(.88,other,.161)],[(0,1,2,3)],metal,True)
    hook=Vector((-1.78,5.75,3.22))
    for t in (.19,.76):
        c=a.lerp(b,t)
        for sign in (-1,1):
            end=c+across*(.19*sign)-n*.035
            along=(hook-end).normalized();width=along.cross(Vector((0,1,0))).normalized()*.021
            q.add([end-width,hook-width,hook+width,end+width],[(0,1,2,3)],lined)
        for j in range(16):
            u=j*pi/16;v=(j+1)*pi/16
            first=c+across*.191*cos(u)-n*.191*sin(u);second=c+across*.191*cos(v)-n*.191*sin(v)
            q.add([first-axis*.021,second-axis*.021,second+axis*.021,first+axis*.021],[(0,1,2,3)],lined)
    for k in range(8):
        a1=tau*k/8;aa=tau*(k+1)/8
        q.rod(hook+Vector((.071*cos(a1),0,.096*sin(a1))),hook+Vector((.071*cos(aa),0,.096*sin(aa))),.019,mill,8)
    q.rod(hook+Vector((0,0,.08)),hook+Vector((0,0,11)),.017,mill,10)
    ob=q.obj('Erection deck | suspended diagonal outside the far rail',collection,deck);gate(ob,481,570)
    for f,x,z,turn in ((481,-.30,.30,-.07),(506,-.23,.20,-.04),(539,-.09,.06,.018),(570,.017,-.11,.055)):
        ob.location=(x,.05*sin(f*.032),z);ob.rotation_euler.z=turn
        ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)


def camera_path(scene,collection,start,poses,deck=None):
    marker=next(m for m in scene.timeline_markers if m.frame==start)
    source=marker.camera;cam=source.copy();cam.data=source.data.copy()
    cam.name=source.name+' | on location';cam.animation_data_clear();cam.data.animation_data_clear()
    collection.objects.link(cam)
    for frame,eye,aim,focus,lens,aperture in poses:
        eye,aim,focus=map(Vector,(eye,aim,focus))
        if deck:eye,aim,focus=(deck.matrix_world@v for v in (eye,aim,focus))
        cam.location=eye;cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=lens;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=aperture;cam.data.dof.focus_distance=(focus-eye).length
        for key in ('location','rotation_euler'):cam.keyframe_insert(key,frame=frame)
        cam.data.keyframe_insert('lens',frame=frame)
        for key in ('aperture_fstop','focus_distance'):cam.data.dof.keyframe_insert(key,frame=frame)
    interpolate(cam);interpolate(cam.data);marker.camera=cam


def concrete_response():
    mound=bpy.data.objects['Concrete placement | folded contact mound and progressive slump front']
    for key in mound.data.shape_keys.key_blocks:
        points=np.empty((len(key.data),3),dtype=np.float32);key.data.foreach_get('co',points.ravel())
        x=points[:,0].copy();y=points[:,1].copy();z=points[:,2]
        # Beads of wet paste overlap laterally; the fall lands in a shallow,
        # off-centre saddle with a compressive fold on its downstream side.
        mask=np.exp(-((x-.045)**2/.52+(y-.03)**2/.27))
        z[:]=z-.036*mask-.014*np.exp(-((x-.065)**2+(y-.025)**2)/.035)
        z+=.010*np.sin(13.4*x+2.9*y+1.7*np.sin(8*y))*np.exp(-((x+.22)**2/.14+(y-.06)**2/.36))
        key.data.foreach_set('co',points.ravel())
    # Move the angular aggregate with the adjusted surface so the stony skin
    # remains partially embedded, including after the last delivery pulse.
    grit=bpy.data.objects['Concrete placement | angular aggregate embedded in the moving paste']
    for key in grit.data.shape_keys.key_blocks:
        pts=np.empty((len(key.data),3),dtype=np.float32);key.data.foreach_get('co',pts.ravel());x=pts[:,0].copy();y=pts[:,1].copy()
        pts[:,2]-=.036*np.exp(-((x-.045)**2/.52+(y-.03)**2/.27))+.014*np.exp(-((x-.065)**2+(y-.025)**2)/.035)
        pts[:,2]+=.010*np.sin(13.4*x+2.9*y+1.7*np.sin(8*y))*np.exp(-((x+.22)**2/.14+(y-.06)**2/.36))
        key.data.foreach_set('co',pts.ravel())
    key=bpy.data.lights.get('Placement | raking surface light')
    if key:key.energy=103.;key.color=(1.,.84,.69);key.size=1.45;key.size_y=.32
    fill=bpy.data.lights.get('Placement | open sky return')
    if fill:fill.energy=62.


def apply(scene):
    """Apply to the native photography scene. All used image maps are packed in the .blend."""
    name='Photographed construction | earth, steel and erection work'
    if col:=bpy.data.collections.get(name):return col
    col=bpy.data.collections.new(name);scene.collection.children.link(col)
    ground,spoil=field_materials();ground_detail(col,ground,spoil);crane_dressing(col);workwear(col);staged_steel(col);concrete_response();placement_column()
    deck=bpy.data.objects['Deck datum | above the 107th floor']
    camera_path(scene,col,1,[
        (1,(-87,-72,39),(-7.5,3,-4.6),(-8,3,-7),31.5,10.),
        (48,(-83,-66,35),(-9,3.6,-4.9),(-10,3,-7),31,10.),
        (102,(-78.6,-60,31.5),(-12.5,4.0,-5.6),(-12,4,-7),30.5,10.)])
    p=Vector((-18.15,-20.05,-11.15))
    pour=[]
    for f,eye,aim,focus,mm,stop in [
        (103,(-1.88,-2.13,.97),(.035,.034,.31),(-.07,.04,.5),46.,4.7),
        (154,(-1.77,-2.21,.90),(.09,.033,.27),(.08,.065,.095),46.,4.9),
        (200,(-1.65,-2.32,.94),(.145,.045,.30),(.121,.08,.12),43.5,5.4)]:
        pour.append((f,p+Vector(eye),p+Vector(aim),p+Vector(focus),mm,stop))
    camera_path(scene,col,103,pour)
    torque_detail(scene,col,deck)
    task_light(col,deck,'Erection deck | sun through steelwork',(-.55,-.23,2.79),(-2.23,1.18,.965),(1.03,.39),203.,(1.,.82,.66))
    task_light(col,deck,'Erection deck | skylight on the tools',(-3.50,.55,2.10),(-2.23,1.14,.943),(1.15,1.68),56.,(.71,.85,1.))
    camera_path(scene,col,481,[
        (481,(-1.23,.78,1.28),(-2.248,1.14,.991),(-2.12,1.18,.99),47.5,4.0),
        (526,(-1.31,.87,1.21),(-2.245,1.14,.988),(-2.146,1.16,.973),47,4.3),
        (570,(-1.40,.90,1.18),(-2.23,1.141,.973),(-2.17,1.14,.956),47.2,4.8)],deck)
    scene.frame_set(scene.frame_current)
    return col


def glove_surface(collection,deck,materials,rest):
    """Build one continuous knit glove around the knuckles and bent finger joints."""
    palm,latex=materials
    step=.0030
    axes=[np.arange(a,b,step) for a,b in ((-.082,.091),(-.065,.23),(-.076,.052))]
    X,Y,Z=np.meshgrid(*axes,indexing='ij');shape=X.shape
    field=np.full(shape,1.,dtype=np.float32)
    def join(dist,blend):
        h=np.maximum(blend-abs(field-dist),0)/blend
        field[:]=np.minimum(field,dist)-h*h*blend*.25
    def oval(c,r,blend=.008):
        dist=(np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)-1)*min(r)
        join(dist,blend)
    def capsule(a,b,r0,r1,blend):
        a=np.asarray(a);b=np.asarray(b);v=b-a
        t=np.clip(((X-a[0])*v[0]+(Y-a[1])*v[1]+(Z-a[2])*v[2])/(v@v),0,1)
        dist=np.sqrt((X-a[0]-t*v[0])**2+(Y-a[1]-t*v[1])**2+(Z-a[2]-t*v[2])**2)-(r0+(r1-r0)*t)
        join(dist,blend)
    oval((.006,-.014,-.003),(.032,.048,.025));oval((.001,.044,.002),(.043,.065,.022));oval((0,.076,.002),(.050,.036,.023))
    for j,x in enumerate((-.0355,-.0115,.0135,.037)):
        y=.081+(0 if j==3 else .007);length=(.90,1.,.95,.74)[j];r=(.0107,.0118,.0112,.0101)[j]
        if rest:
            points=[(x,y,.003),(x*(1.13),y+.036*length,.007),(x*1.28,y+.071*length,-.003),(x*1.36,y+.097*length,-.013)]
        else:
            points=[(x,y,.003),(x*1.02,y+.030*length,.006),(x*1.03,y+.051*length,-.009),(x*1.02,y+.053*length,-.031),(x*.98,y+.034*length,-.043)]
        for k,(a,b) in enumerate(zip(points,points[1:])):capsule(a,b,r*(1-k*.045),r*(.94-k*.047),.0054)
    thumb=[(.034,.026,-.002),(.051,.040,-.011),(.059,.057,-.024),(.048,.080,-.035),(.028,.088,-.041 if not rest else -.021)]
    for j,(a,b) in enumerate(zip(thumb,thumb[1:])):capsule(a,b,.0150-j*.0015,.0138-j*.0017,.006)
    # Extract the isosurface of the union; shared edge indices prevent seams
    # and yield continuous surface normals across the palm and fingers.
    corners=np.array([(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)],int)
    views=[field[dx:shape[0]-1+dx,dy:shape[1]-1+dy,dz:shape[2]-1+dz] for dx,dy,dz in corners]
    active=np.argwhere((np.minimum.reduce(views)<0)&(np.maximum.reduce(views)>=0))
    vertices=[];faces=[];cache={};stride=np.array([shape[1]*shape[2],shape[2],1]);origin=np.array([v[0] for v in axes]);flat=field.ravel()
    tetra=((0,1,2,6),(0,2,3,6),(0,3,7,6),(0,7,4,6),(0,4,5,6),(0,5,1,6))
    for base in active:
        pts=base+corners;ids=pts@stride;values=flat[ids]
        def edge(i,j):
            key=tuple(sorted((int(ids[i]),int(ids[j]))))
            if key not in cache:
                t=values[i]/(values[i]-values[j])
                pos=origin+(pts[i]+(pts[j]-pts[i])*t)*step
                cache[key]=len(vertices);vertices.append(tuple(pos))
            return cache[key]
        for tet in tetra:
            inside=[i for i in tet if values[i]<0];outside=[i for i in tet if values[i]>=0]
            if not inside or not outside:continue
            if len(inside)==1:
                tri=[edge(inside[0],i) for i in outside]
            elif len(outside)==1:
                tri=[edge(outside[0],i) for i in inside]
            else:
                a,b=inside;i,j=outside
                tri=[edge(a,i),edge(b,i),edge(b,j),edge(a,j)]
            v=np.array([vertices[i] for i in tri[:3]])
            outward=np.mean(pts[outside],axis=0)-np.mean(pts[inside],axis=0)
            if np.dot(np.cross(v[1]-v[0],v[2]-v[0]),outward)<0:tri.reverse()
            faces.append(tuple(tri))
    ob=mesh_object(collection,'Fitter | supporting glove' if rest else 'Fitter | ratchet hand',vertices,faces,palm)
    ob.parent=deck;ob.data.materials.append(latex)
    ids=[]
    for f in ob.data.polygons:
        p=f.center
        boundary=.096+.011*sin(p.x*63)+.0011*sin(p.x*420)
        dipped=p.y>boundary or (p.z<-.004 and p.y>.021 and (p.z<-.011 or p.x>.045))
        ids.append(int(dipped))
    ob.data.polygons.foreach_set('material_index',np.asarray(ids,dtype=np.int32));ob.data.polygons.foreach_set('use_smooth',np.ones(len(ids),dtype=np.bool_))
    gate(ob,481,570);return ob


def sleeve_object(collection,deck,name,scale_profile,cloth,web):
    q=Parts();levels=36;sides=32
    points=[];faces=[]
    for i in range(levels):
        u=i/(levels-1);radius=float(np.interp(u,[0,.14,.42,.73,.88,1],scale_profile))
        for j in range(sides):
            a=tau*j/sides
            slack=(.040+.048*sin(pi*u)**2)*cos(3*a+6*u)+.095*cos(24*u+2.2*sin(2*a+.38))*sin(pi*u)**1.5
            slack+=.043*sin(39*u+.70*cos(3*a))*sin(pi*u)**2
            points.append((radius*(1+slack)*cos(a),radius*(.91+slack)*sin(a),.28*u))
    for i in range(levels-1):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides;faces.append((a,b,b+sides,a+sides))
    q.add(points,faces,cloth,True)
    if 'forearm' in name:
        for j in range(11):
            z=.235+j*.004;q.rod((0,0,z),(0,0,z+.003),.0398-.002*j/10,web,32)
    obj=q.obj(name,collection,deck);gate(obj,481,570);return obj


def torque_detail(scene,collection,deck):
    woven=solid('sanded white cotton knit',(.54,.49,.36),.86)
    scanned_finish(woven,'denim_fabric_03',.119,(.164,.148,.117),(.650,.615,.503),(.042,.118),(.70,.96),.0007,.86)
    cotton_detail(woven)
    red=solid('brick-red rubber palm',(.246,.064,.039),.71)
    scanned_finish(red,'denim_fabric_03',.102,(.093,.033,.020),(.369,.085,.047),(.043,.119),(.55,.81),.00039,.75)
    cloth=bpy.data.materials['Tower | faded navy duck canvas'];web=bpy.data.materials['Tower | braided textile web']
    steel=solid('ratchet satin chrome',(.327,.348,.333),.29,.91)
    scanned_finish(steel,'rusty_metal_04',.57,(.178,.187,.184),(.349,.361,.343),(.023,.46),(.24,.43),.00009,.67)
    handle=solid('used black elastomer tool grip',(.033,.041,.039),.61,.05)
    plate=solid('mill steel, inspection splice plate',(.155,.166,.155),.49,.72)
    scanned_finish(plate,'rusty_metal_04',.98,(.067,.057,.046),(.268,.249,.202),(.021,.50),(.33,.59),.00066,.90)
    # Replace the featureless sample coupon with a rolled, lightly scored plate.
    q=Parts();q.box((-2.35,1.03,.875),(.627,.352,.018),plate)
    for x in (-2.54,-2.17):
        for y in (.94,1.14):
            q.rod((x,y,.883),(x,y,.889),.034,steel,28);q.rod((x,y,.889),(x,y,.912),.024,plate,6)
    chalk=solid('abraded ochre witness line',(.39,.247,.090),.82)
    rng=Random(29)
    for j in range(4):
        x=-2.180+j*.0017;y=1.068+j*.0082
        q.add([(x,y,.8844),(x+.0038,y-.0004,.8844),(x+.0054,y+.0068,.8844),(x+.0015,y+.0073,.8844)],[(0,1,2,3)],chalk)
    for j in range(41):
        x=-2.612+rng.uniform(0,.031);y=.871+rng.uniform(.001,.031)
        length=rng.uniform(.009,.041)
        q.rod((x,y,.88435),(x+length,y+.003*rng.random(),.88440),.00035,steel,4)
    panel=q.obj('Connection inspection | shop coupon, washers and four bolts',collection,deck);gate(panel,481,570)
    pivot=bpy.data.objects.new('Connection inspection | wrench drive center',None);collection.objects.link(pivot)
    pivot.parent=deck;pivot.location=(-2.17,1.14,.912)
    q=Parts()
    for z0,z1,r0,r1 in [(-.024,-.013,.030,.031),(-.013,.018,.031,.030),(.018,.025,.031,.026),(.025,.035,.018,.018)]:
        q.rod((0,0,z0),(0,0,z1),r0,steel,32,r1)
    q.rod((0,0,.035),(0,0,.052),.037,steel,36);q.rod((0,0,.052),(0,0,.056),.028,handle,30)
    q.rod((.002,0,.056),(.002,0,.063),.013,steel,20)
    q.rod((.011,-.016,.057),(.024,-.023,.058),.006,handle,9)
    sections=[(.015,.027,.009),(.043,.021,.009),(.072,.010,.007),(.13,.010,.007),(.164,.014,.009),(.177,.014,.012),(.204,.017,.014),(.256,.016,.013),(.271,.011,.008)]
    for k,((x,w,h),(nx,nw,nh)) in enumerate(zip(sections,sections[1:])):
        profile=[]
        for xx,ww,hh in [(x,w,h),(nx,nw,nh)]:
            for j in range(20):profile.append((xx,ww*cos(tau*j/20),.047+hh*sin(tau*j/20)))
        q.add(profile,[(j,(j+1)%20,(j+1)%20+20,j+20) for j in range(20)],steel if k<5 else handle,True)
    q.add([(.2711,.011*cos(tau*j/20),.047+.008*sin(tau*j/20)) for j in range(20)],[tuple(range(20))],handle)
    for z in (-.008,-.004,.015):
        q.rod((0,0,z),(0,0,z+.00125),.0309,steel,36)
    wrench=q.obj('Connection inspection | reversible ratchet, socket and grip',collection,pivot);gate(wrench,481,570)
    gl=[];pose_sources=[];sleeves=[]
    for idx in (0,1):
        original=bpy.data.objects['Erection crew | stitched sleeve and signalling glove.'+('002' if idx==0 else '003')]
        # These two pieces are unique to the fitter. Restore their original poses
        # outside the work-deck interval by leaving all their transform keys intact.
        for f in (481,570):
            for prop in ('hide_render','hide_viewport'):
                setattr(original,prop,True);original.keyframe_insert(prop,frame=f)
        pose_sources.append(original)
        glove=glove_surface(collection,deck,(woven,red),bool(idx));gl.append(glove)
        sleeves.append((sleeve_object(collection,deck,'Fitter %d | upper sleeve'%idx,(.068,.084,.078,.074,.065,.058),cloth,web),
                        sleeve_object(collection,deck,'Fitter %d | forearm and cuff'%idx,(.063,.071,.067,.059,.044,.039),cloth,web)))
    original_frame=scene.frame_current
    for f in list(range(481,571,4))+[570]:
        scene.frame_set(f);u=(f-481)/89
        zangle=.61+.31*sin(u*3.75*pi-.50)+.071*sin(u*7.15*pi)
        pivot.rotation_euler.z=zangle;pivot.keyframe_insert('rotation_euler',frame=f)
        d=Vector((cos(zangle),sin(zangle),0));forward=Vector((sin(zangle),-cos(zangle),0))
        grip=pivot.location+d*.212+Vector((0,0,.052))
        wrist=grip-forward*.118+Vector((0,0,.024))
        deckinv=deck.matrix_world.inverted()
        for i,(ob,src,(upper,lower)) in enumerate(zip(gl,pose_sources,sleeves)):
            if not i:
                pose=wrist;yaw=zangle+pi
            else:
                pose=Vector((-2.463+.004*sin(u*5.7),1.214,.919+.003*cos(u*9.)))
                yaw=pi+.08+.05*sin(.3+u*5)
            ob.location=pose;ob.rotation_euler=(.05 if not i else -.095,.05 if not i else -.09,yaw);ob.keyframe_insert('location',frame=f);ob.keyframe_insert('rotation_euler',frame=f)
            shoulder=(deckinv@src.matrix_world).translation
            delta=pose-shoulder;direction=delta.normalized()
            bend_axis=Vector((1 if not i else -.92,.63,.15))
            bend_axis=(bend_axis-direction*bend_axis.dot(direction)).normalized()
            elbow=(pose+shoulder)*.5+bend_axis*max(.08,(max(.285**2-(delta.length*.5)**2,0.))**.5)
            for piece,start,end in ((upper,shoulder,elbow),(lower,elbow,pose)):
                axis=end-start;piece.location=start;piece.rotation_mode='QUATERNION';piece.rotation_quaternion=axis.to_track_quat('Z','Y')
                piece.scale.z=axis.length/.28
                for key in ('location','rotation_quaternion','scale'):piece.keyframe_insert(key,frame=f)
    scene.frame_set(original_frame)


def crane_dressing(collection):
    root=bpy.data.objects.get('Crawler crane | interpreted material lift')
    if not root:return
    paint=bpy.data.materials['Site works | cinematic / mustard']
    scanned_finish(paint,'rusty_metal_04',1.58,(.232,.139,.036),(.648,.377,.085),(.014,.27),(.41,.66),.00064,.43)
    for name in ('Site works | cinematic / tracks','Site works | track','Site works | ochre'):
        if m:=bpy.data.materials.get(name):
            lo,hi=((.155,.085,.019),(.656,.336,.064)) if name.endswith('ochre') else ((.047,.045,.034),(.17,.135,.084))
            scanned_finish(m,'rusty_metal_04',1.21,lo,hi,(.019,.27),(.49,.73),.0011,.51)
    q=Parts();steel=bpy.data.materials['Site works | cinematic / iron'];glass=bpy.data.materials['Site works | cinematic / cabglass'];dark=bpy.data.materials['Site works | cinematic / tracks']
    # Raked windscreen with rubber gasket and single wiper; the previous hull
    # only had a side window and looked solid when seen from the pit.
    wind=[(1.662,-1.59,3.51),(1.662,-.31,3.51),(1.45,-.31,4.65),(1.32,-.39,4.98),(1.32,-1.55,4.98),(1.46,-1.61,4.64)]
    q.add(wind,[tuple(range(len(wind)))],glass)
    for a,b in zip(wind,wind[1:]+wind[:1]):q.rod(a,b,.034,dark,8)
    q.rod((1.64,-.92,3.61),(1.51,-1.40,4.44),.013,dark,8)
    q.rod((1.55,-1.57,4.25),(1.47,-1.24,4.62),.018,dark,8)
    for sy in (-1,1):
        y=sy*1.96
        q.box((-1.07,y,2.44),(4.35,.44,.12),steel)
        for x in (-3.02,-1.99,-.94,.22,.85):
            q.rod((x,y+sy*.12,2.48),(x,y+sy*.12,3.57),.035,paint,9)
        for z in (3.08,3.57):q.rod((-3.05,y+sy*.12,z),(.89,y+sy*.12,z),.034,paint,9)
    for i in range(8):
        xx=-2.82+i*.18
        q.box((xx,1.571,3.29),(.060,.043,.48),dark)
    for sy in (-1,1):
        q.rod((1.17,sy*1.62,4.48),(1.57,sy*1.99,4.57),.032,steel)
        q.box((1.56,sy*1.99,4.43),(.073,.20,.32),dark)
        q.box((1.516,sy*1.99,4.43),(.015,.167,.269),glass)
    for y in (-.73,.73):
        q.rod((-4.69,y,2.84),(-4.78,y,2.84),.105,dark,16)
    ob=q.obj('Crawler | access deck, cab glazing, mirrors and service rails',collection,root);gate(ob,1,102)
    # Portable cabins are supported above the dirt on steel skids.
    q=Parts();roof=bpy.data.materials['Site works | mint'];frame=bpy.data.materials['Site works | frame']
    for x,y in [(-51,-34),(-51,-21),(48,21)]:
        for dx in (-1.83,1.83):q.box((x+dx,y,.13),(.15,10.6,.22),frame)
        for j in range(25):q.box((x-2.54+j*.212,y,3.134),(.061,10.46,.055),roof)
        for j in range(7):
            yy=y-4.85+j*1.62
            q.box((x-2.622,yy,1.44),(.032,.026,2.43),frame)
        q.box((x,y+2.78,3.34),(.79,1.36,.39),bpy.data.materials['Site works | cream'])
        for j in range(8):
            q.box((x-.409,y+2.29+j*.13,3.34),(.021,.047,.25),frame)
    ob=q.obj('Yard | cabin bases, corrugated roofs and louvred plant',collection);gate(ob,1,102)


def task_light(collection,deck,name,eye,aim,size,power,color):
    light=bpy.data.lights.new(name,'AREA');light.shape='RECTANGLE';light.size,light.size_y=size;light.energy=power;light.color=color
    ob=bpy.data.objects.new(name,light);collection.objects.link(ob);ob.parent=deck;ob.location=eye
    ob.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler();gate(ob,481,570)


def cotton_detail(material):
    t=material.node_tree;bs=t.nodes.get('Principled BSDF')
    coordinate=t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    waves=[]
    for axis,scale in [('X',270.),('Y',208.)]:
        w=t.nodes.new('ShaderNodeTexWave');w.wave_type='BANDS';w.bands_direction=axis
        w.inputs['Scale'].default_value=scale;w.inputs['Distortion'].default_value=1.5
        t.links.new(coordinate,w.inputs['Vector']);waves.append(w.outputs['Fac'])
    knit=t.nodes.new('ShaderNodeMath');knit.operation='MULTIPLY';t.links.new(waves[0],knit.inputs[0]);t.links.new(waves[1],knit.inputs[1])
    add_grain(t,bs,knit.outputs[0],.00058,.65)
    used=t.nodes.new('ShaderNodeTexNoise');used.inputs['Scale'].default_value=37.;used.inputs['Detail'].default_value=4.5;t.links.new(coordinate,used.inputs['Vector'])
    patina=ramp(t,used.outputs['Fac'],(.28,.231,.175),(1.,.981,.943),.22,.70)
    tint=t.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.inputs[0].default_value=.72
    t.links.new(bs.inputs['Base Color'].links[0].from_socket,tint.inputs[1]);t.links.new(patina,tint.inputs[2]);t.links.new(tint.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Sheen Weight'].default_value=.35


def placement_column():
    stream=bpy.data.objects['Pumped concrete | moving free-fall with granular broken surface']
    keys=stream.data.shape_keys.key_blocks
    for key in keys:
        f=int(key.name.split()[-1]) if key.name.split()[-1].isdigit() else 103
        time=(f-103)/24
        points=np.empty((len(key.data),3),dtype=np.float32);key.data.foreach_get('co',points.ravel())
        grid=points.reshape(-1,55,3)
        centre=grid.mean(axis=1,keepdims=True);xy=grid[:,:,:2]-centre[:,:,:2]
        a=np.arctan2(xy[:,:,1],xy[:,:,0]);u=np.linspace(0,1,len(grid))[:,None]
        # Different parts of the thick flow accelerate down the open drop; small
        # slugs of cement travel down the edge and collapse into the contact zone.
        rough=(.064*np.sin(13.6*u-5.35*time+2*a)+.056*np.sin(21*u-8.11*time-3*a+.71*np.sin(5*a)))
        grid[:,:,:2]+=xy*(rough*(.5+.5*u))[:,:,None]
        grid[:,:,2]-=.071*u**3.4*max(0.,min(1.,(f-108)/5.))
        key.data.foreach_set('co',points.ravel())
