"""Unitised facade detail, glazed unit fitting and the vertical silver filigree.

Dimensioned glass, frit masks and hardware are an interpretation of the visible
envelope. They are not Lotte's construction details or a fabrication drawing.
"""
from math import atan2, floor, pi, tau
from random import Random

import bpy
from mathutils import Vector

from panel import Bay, HEAD, LEVEL, SILL, LEFT, RIGHT, softened
from photography import interpolate
from realism_evening import Graph
from tower import AZ, N, Mesh, hlevel, perimeter


NAME='Facade craft | ceramic edge and silver vertical filigree'
EDGE='Cut lite coordinates'
WIDTH='Physical glazed width'
ROUGH='Pane forming variation'
COAT='Pane coating batch'
UP=Vector((0,0,1))


def stated(name,co,rough,metal=0):
    mat=bpy.data.materials.new('Glazing craft | '+name);mat.diffuse_color=(*co,1);mat.use_nodes=True
    p=mat.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*co,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return mat


def scalar(mesh,name,values):
    attr=mesh.attributes.get(name) or mesh.attributes.new(name,'FLOAT','FACE')
    attr.data.foreach_set('value',values)


def least_d(a,b):return (Vector(a)-Vector(b)).length


def label_panes(ob,hero=False):
    me=ob.data
    uv=[0.]*(2*len(me.loops));width=[];form=[];batch=[]
    for f in me.polygons:
        c=f.center;co=[me.vertices[k].co for k in f.vertices]
        if hero and len(co)==4:
            # Glazing boxes are made with two four-corner loops. Their exterior
            # sheets follow one planar lite, both sides of which use the same cut.
            span=max(least_d(co[0],co[1]),least_d(co[2],co[3]))
            if span>5:span=1.45
        else:
            span=max(.24,least_d(co[0],co[1])) if len(co)>2 else 1.5
        width.append(span)
        theta=atan2(c.y,c.x)-AZ
        j=int(floor((theta%tau)*N/tau))
        zlevel=int((c.z if not hero else c.z+HEAD)/4.16)
        s=Random(38191+zlevel*823+(j//2)*653)
        form.append(.12+.81*s.random());batch.append(.13+.73*s.random())
        if hero:
            z0=min(v.z for v in co);z1=max(v.z for v in co);vv=max(.001,z1-z0)
            right=Vector(co[1])-Vector(co[0])
            if abs(right.z)>right.xy.length:
                rt=(Vector(co[-1])-Vector(co[0])).xy
            else:rt=right.xy
            if rt.length<.001:rt=Vector((1.,0.))
            rt.normalize();dist=[v.xy.dot(rt) for v in co];lo,hi=min(dist),max(dist)
            for li,k in zip(f.loop_indices,range(len(co))):
                uv[2*li:2*li+2]=[(dist[k]-lo)/max(.0001,hi-lo),(co[k].z-z0)/vv]
        else:
            for i,li in enumerate(f.loop_indices):
                uv[2*li:2*li+2]=((0,0),(1,0),(1,1),(0,1))[i%4]
    layer=me.uv_layers.get(EDGE) or me.uv_layers.new(name=EDGE)
    layer.data.foreach_set('uv',uv)
    for name,values in ((WIDTH,width),(ROUGH,form),(COAT,batch)):scalar(me,name,values)
    me.update()


def surface_axes(g):
    uv=g.node('ShaderNodeUVMap',uv_map=EDGE);xy=g.node('ShaderNodeSeparateXYZ')
    g.put(xy.inputs[0],uv.outputs[0]);return uv.outputs[0],xy.outputs['X'],xy.outputs['Y']


def scalevec(g,co,factor):
    n=g.node('ShaderNodeVectorMath',operation='MULTIPLY');g.put(n.inputs[0],co)
    n.inputs[1].default_value=factor;return n.outputs['Vector']


def bounds(g,u,v):
    op=g.math
    x=op('MAXIMUM',0,op('MULTIPLY',op('MINIMUM',u,op('SUBTRACT',1,u)),g.attr(WIDTH)))
    z=op('MINIMUM',v,op('SUBTRACT',1,v))
    return x,z


def microsurface(g,p,u,v,glass):
    op=g.math
    # Broad, shallow pane bow, zero at the spacer. Its sign and magnitude
    # vary by unit, and the normal is stable as its lifting frame travels.
    dx=op('MULTIPLY',op('MULTIPLY',u,op('SUBTRACT',1,u)),4)
    dy=op('MULTIPLY',op('MULTIPLY',v,op('SUBTRACT',1,v)),4)
    form=op('MULTIPLY',op('SUBTRACT',g.attr(ROUGH),.38),1.32)
    height=op('MULTIPLY',op('MULTIPLY',dx,dy),form)
    bu=g.node('ShaderNodeBump',label='Edge-supported lite forming');g.put(bu.inputs['Height'],height)
    bu.inputs['Distance'].default_value=.0080 if glass else .0034;bu.inputs['Strength'].default_value=.82
    g.put(p.inputs['Normal'],bu.outputs[0]);g.put(p.inputs['Coat Normal'],bu.outputs[0])


def coat_material(mat,hero=False):
    g=Graph(mat.node_tree);p=mat.node_tree.nodes['Principled BSDF']
    uv,u,v=surface_axes(g);op=g.math;dx,dz=bounds(g,u,v)
    # Frit on the protected inner face. A solid bite hides spacer and sealant,
    # opening into fine screen-printed dots in a short ceramic fade.
    solid=op('MAXIMUM',op('LESS_THAN',dx,.017 if hero else .022),op('LESS_THAN',dz,.0055))
    fade=op('MULTIPLY',op('LESS_THAN',dx,.062 if hero else .075),op('GREATER_THAN',dx,.015))
    # Explicitly filtered at architectural-view distances; do not let a 4 mm
    # ceramic dot alias at a subpixel footprint or shimmer during camera moves.
    cam=g.node('ShaderNodeCameraData');d=g.math('MINIMUM',1,g.math('MAXIMUM',0,g.math('MULTIPLY',
              g.math('SUBTRACT',cam.outputs['View Distance'],18),1/25)))
    x=g.math('MULTIPLY',u,g.attr(WIDTH));y=g.math('MULTIPLY',v,3.0)
    inner=g.node('ShaderNodeVectorMath',operation='DISTANCE')
    cmb=g.node('ShaderNodeCombineXYZ')
    g.put(cmb.inputs[0],op('FRACT',op('MULTIPLY',x,177.)))
    g.put(cmb.inputs[1],op('FRACT',op('MULTIPLY',y,177.)))
    g.put(inner.inputs[0],cmb.outputs[0]);inner.inputs[1].default_value=(.5,.5,0)
    fade_factor=op('MAXIMUM',0,op('SUBTRACT',1,op('MULTIPLY',dx,14.5)))
    dots=op('LESS_THAN',inner.outputs['Value'],op('MULTIPLY',fade_factor,.44))
    dotfill=op('ADD',op('MULTIPLY',dots,op('SUBTRACT',1,d)),op('MULTIPLY',d,
                op('MULTIPLY',op('POWER',fade_factor,2),.54)))
    mask=op('MAXIMUM',solid,op('MULTIPLY',fade,dotfill))
    # Low-iron vision glass has a neutral silvery-blue coat and a minute
    # batch undertone; the thicker exposed polished edge alone looks green.
    base=g.color('MIX',(.092,.114,.146,1),(.154,.174,.183,1),g.attr(COAT))
    finish=g.color('MIX',base,(.34,.339,.315,1),op('MULTIPLY',mask,.87))
    g.put(p.inputs['Base Color'],finish)
    p.inputs['Metallic'].default_value=.13 if hero else .19
    p.inputs['IOR'].default_value=1.52;p.inputs['Specular IOR Level'].default_value=.63
    p.inputs['Coat Weight'].default_value=.87;p.inputs['Coat Roughness'].default_value=.041
    p.inputs['Transmission Weight'].default_value=.24 if hero else .085
    dry=op('ADD',.063,op('MULTIPLY',.027,g.attr(ROUGH)))
    g.put(p.inputs['Roughness'],op('ADD',dry,op('MULTIPLY',.245,mask)))
    microsurface(g,p,u,v,True)


def support_finish():
    # Existing animated room occupancy and applied three-dimensional fins keep
    # their original animation. Only the surface reflection and depth change.
    for key,near,far,r,me in (
            ('spandrel',(.126,.143,.156),(.173,.181,.182),.275,.24),
            ('Dark ceramic spandrel backpan',(.086,.098,.107),(.137,.151,.157),.32,.27),
            ('powder-coated aluminium',(.245,.259,.265),(.52,.509,.466),.32,.62),
            ('fritted silver edge',(.47,.476,.474),(.74,.724,.651),.31,.53)):
        mat=bpy.data.materials['Tower | '+key];g=Graph(mat.node_tree);p=mat.node_tree.nodes['Principled BSDF']
        local=g.node('ShaderNodeTexCoord').outputs['Object']
        texture=g.noise(scalevec(g,local,(1.4,1.4,.09)),4.2,2)
        toned=g.color('MIX',(*near,1),(*far,1),texture)
        g.put(p.inputs['Base Color'],toned);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=me
        if key in ('powder-coated aluminium','fritted silver edge'):
            p.inputs['Coat Weight'].default_value=.27;p.inputs['Coat Roughness'].default_value=.19
            aniso=p.inputs.get('Anisotropic IOR Level') or p.inputs.get('Anisotropy')
            if aniso:aniso.default_value=.28
        else:
            p.inputs['Coat Weight'].default_value=.54;p.inputs['Coat Roughness'].default_value=.108


def folded_cap(mesh,point,u,half,offset,lo,hi,al,face,shadow):
    # A narrow folded cover with a flat powder-coated nose, darker flanks
    # and a recessed pressure seal. Profile is measured perpendicular to the bay.
    profile=[(-half,-.013),(-half,.035),(-half*.39,offset),(half*.39,offset),
             (half,.034),(half,-.013)]
    a=[point(u+w,d,lo) for w,d in profile];b=[point(u+w,d,hi) for w,d in profile]
    for i,mt in enumerate((shadow,al,face,al,shadow)):
        mesh.face((a[i],a[i+1],b[i+1],b[i]),mt)
    mesh.face(tuple(reversed(a)),al);mesh.face(tuple(b),al)


def add_vertical_filaments(scene,col,m):
    count=0
    for obj in list(scene.objects):
        if not obj.name.startswith('Curtain wall | L') or not obj.name.endswith('profiled fins and transoms'):continue
        level=int(obj.name.split(' | L')[1][:3])
        lo,hi=hlevel(level-1),hlevel(level)
        mesh=Mesh()
        for j in range(0,N,2):
            if level==LEVEL and LEFT<=j<RIGHT:continue
            phi=tau*j/N
            # Preserve the uninterrupted dark structural split in the porcelain profile.
            notch=min(abs((phi-pi/2+pi)%tau-pi),abs((phi-3*pi/2+pi)%tau-pi))
            if notch<.10:continue
            v0=Vector(perimeter(lo,phi));v1=Vector(perimeter(lo,phi+tau/N))
            width=(v1-v0).length
            half=min(.115,.079/width)
            def at(u,depth,z):return Vector(perimeter(z,phi+u*tau/N,depth))
            folded_cap(mesh,at,0,half,.230 if level<105 else .195,lo+.082,hi-.090,
                       m['side'],m['white'],m['rubber'])
        new=mesh.object(col,'Glazing craft | L%03d silver vertical pressure caps'%level)
        if obj.animation_data and obj.animation_data.action:
            new.animation_data_create();new.animation_data.action=obj.animation_data.action
            if obj.animation_data.action_slot:new.animation_data.action_slot=obj.animation_data.action_slot
        count+=1
    return count


def rigged(mesh,col,name,carrier,radius=0):
    ob=mesh.object(col,'Glazing craft | '+name,690 if carrier else 680)
    if carrier:ob.parent=carrier
    else:ob.location=Bay().pivot
    if radius:softened(ob,radius)
    return ob


def hero_units(scene,col,m):
    bay=Bay();p=bay.p;box=bay.box;carrier=scene.objects['Suspended unit | top-center pivot']
    # Use actual facet width for the gaskets, shoulder fillets and weep apertures.
    pane_width=(p(.5,0.,HEAD)-p(0.,0.,HEAD)).length
    du=.5/pane_width
    caps=Mesh();extruded=Mesh();hardware=Mesh();glass=Mesh()
    low,high=SILL+.057,HEAD-.047
    for ii,u in enumerate((.017,.50,.983)):
        folded_cap(caps,p,u,.030*du,.102 if ii==1 else .074,low,high,m['side'],m['white'],m['rubber'])
        for sig in (-1,1):
            n=u+sig*.032*du
            box(extruded,n-.0035*du,n+.0035*du,.002,.012,low+.013,high-.013,m['rubber'])
            # Seat lip and hooked back flange remain recognisable at grazing angles.
            n=u+sig*.026*du
            box(extruded,n-.0045*du,n+.0045*du,-.182,-.058,low+.015,high-.021,m['side'])
    for j,(ua,ub) in enumerate(((.021,.490),(.510,.979))):
        for z in (SILL+.061,SILL+.549,HEAD-.047):
            box(extruded,ua,ub,-.008,.009,z-.008,z+.008,m['rubber'])
        for at in (ua+.020*du,ub-.020*du):
            box(extruded,at-.0025*du,at+.0025*du,-.057,-.028,SILL+.088,HEAD-.071,m['spacer'])
        # The outer lite has two polished return faces and the laminated
        # interlayer is visible only through its outer 6 mm, never over the face.
        for at,sign in ((ua+.003,-1),(ub-.003,1)):
            x1=at+sign*.0021*du
            box(glass,min(at,x1),max(at,x1),-.0271,-.0144,SILL+.093,HEAD-.069,m['edge'])
            box(glass,min(at,x1),max(at,x1),-.0488,-.0473,SILL+.091,HEAD-.070,m['interlayer'])
        # A closed returned sill is jointed at the actual drain positions.
        # Dark openings are voids between extruded faces. The sloped inner
        # ledge and exterior drip send water away from the IGU edge.
        holes=(ua+(ub-ua)*.20,ua+(ub-ua)*.82)
        cursor=ua
        for x in (*holes,ub+.027*du):
            a=cursor;b=min(ub,x-.027*du)
            if b>a:box(extruded,a,b,.005,.041,SILL+.017,SILL+.067,m['side'])
            cursor=x+.027*du
        for x in holes:
            box(extruded,x-.027*du,x+.027*du,-.009,.006,SILL+.018,SILL+.064,m['rubber'])
            box(extruded,x-.029*du,x+.029*du,.005,.041,SILL+.017,SILL+.030,m['side'])
            box(extruded,x-.029*du,x+.029*du,.006,.046,SILL+.046,SILL+.066,m['side'])
        verts=[p(ua,-.075,SILL+.104),p(ub,-.075,SILL+.104),p(ub,.051,SILL+.066),p(ua,.051,SILL+.066)]
        extruded.face(verts,m['side'])
        for t in (3,4,5):
            z=hlevel(LEVEL-1)+(hlevel(LEVEL)-hlevel(LEVEL-1))*t/6
            # Silvery existing snap-on covers were formerly one pale band. A
            # dark reveal and slanted return let the section describe its depth.
            for zoff,dep,mt in ((-.011,.032,m['rubber']),(.006,.113,m['rail lip'])):
                box(extruded,ua+.002,ub-.002,dep-.009,dep,z+zoff,z+zoff+.014,mt)
        for u in (ua+.054,ub-.054):
            # Twin pressure clips sit on the frame flange behind the glazing.
            for z in (SILL+.18,HEAD-.20):
                box(hardware,u-.035*du,u+.035*du,-.153,-.095,z-.065,z+.065,m['clip'])
                hardware.bar(p(u,-.155,z),p(u,-.177,z),.017,m['nut'],6,smooth=False)
                hardware.bar(p(u,-.1775,z),p(u,-.182,z),.0065,m['rubber'],6,smooth=False)
        # Actual drained rebate and isolated elastomer packers lie beneath
        # each lite; the lifted module exposes the sill from the low camera.
        for u in (ua+.068,ub-.068):
            box(hardware,u-.046*du,u+.046*du,-.116,-.031,SILL+.067,SILL+.079,m['packer'])
    for u in (.005,.995):
        for z in (SILL+.16,SILL+.65,HEAD-.19):
            box(hardware,u-.022*du,u+.022*du,-.165,-.083,z-.018,z+.018,m['clip'])
            hardware.bar(p(u,-.152,z-.023),p(u,-.152,z-.032),.012,m['nut'],6,smooth=False)
    rigged(caps,col,'fitted pressure caps on both jambs and centre post',carrier,radius=.0015)
    rigged(extruded,col,'split weep sill, doubled EPDM lips and hooked extrusions',carrier,radius=.0009)
    rigged(hardware,col,'glazing packers, clamping clips and socket fasteners',carrier,radius=.0011)
    rigged(glass,col,'polished outer lite edge and laminated interlayer',carrier)
    # A permanent fixed receptor, its slotted washer and threaded adjuster
    # are unveiled below the glass during its final 60 cm of descent.
    rec=Mesh()
    for u in (.15,.85):
        box(rec,u-.065,u+.065,-.44,-.235,SILL-.043,SILL+.006,m['clip'])
        for of in (-.032,.032):
            x=u+of
            rec.bar(p(x,-.29,SILL+.006),p(x,-.29,SILL+.011),.029,m['side'],20)
            rec.bar(p(x,-.29,SILL+.012),p(x,-.29,SILL+.033),.023,m['nut'],6,smooth=False)
            rec.bar(p(x,-.29,SILL+.033),p(x,-.29,SILL+.070),.012,m['clip'],12)
            for k in range(5):rec.bar(p(x,-.29,SILL+.035+k*.0054),p(x,-.29,SILL+.037+k*.0054),.0131,m['nut'],10)
    rigged(rec,col,'fixed receptor shoes with threaded levellers',None,radius=.001)


def panel_lens(scene,col):
    # From the proper hanging glass, trace the hoist, then move up to the
    # pressure cap and receiver during the last 54 cm of seating. The camera
    # still looks along the wall and catches the real sky reflected in it.
    marker=next(m for m in scene.timeline_markers if m.frame==691 and m.camera)
    original=marker.camera;cam=original.copy();cam.data=original.data.copy()
    cam.name='09 · Closing the skin | unit and recessed sill'
    cam.animation_data_clear();cam.data.animation_data_clear();col.objects.link(cam)
    b=Bay();carrier=scene.objects['Suspended unit | top-center pivot']
    settings=((691,35.8,.51,497.35, .36),(712,44.0,.56,497.22,.52),
              (734,59.5,.60,496.18,.78),(755,67.0,.63,495.57,.90),
              (771,66.0,.63,495.39,.92),(790,62.0,.62,495.73,.90))
    for frame,focal,u,height,weight in settings:
        scene.frame_set(frame)
        eye=original.matrix_world.translation.copy()
        prev_view=original.matrix_world.to_quaternion()@Vector((0,0,-1))
        point=carrier.matrix_world@b.p(u,0,height)
        aim=prev_view.lerp((point-eye).normalized(),weight).normalized()
        cam.location=eye;cam.rotation_euler=aim.to_track_quat('-Z','Y').to_euler()
        cam.data.lens=focal;cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=7.1
        cam.data.dof.focus_distance=(point-eye).length
        cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
        cam.data.keyframe_insert('lens',frame=frame);cam.data.dof.keyframe_insert('focus_distance',frame=frame)
    interpolate(cam);interpolate(cam.data);marker.camera=cam


def occupants(scene):
    # The early neighbouring units were installed before the room UVs. Their
    # floor coverage and glass position are retained; the new material needs
    # a panel-local coordinate frame to form its reflected image.
    count=0
    for ob in scene.objects:
        if ob.type!='MESH':continue
        is_ring=ob.name.startswith('Curtain wall | L') and ob.name.endswith('vision units and spandrels')
        is_extra=ob.name.startswith('Previously glazed neighbors |') and ob.name.endswith('vision units and spandrels')
        if is_ring or is_extra:
            label_panes(ob);count+=int(is_ring)
    label_panes(scene.objects['Unit | edge-bevelled spandrel and double glazing'],True)
    return count


def apply(scene):
    if bpy.data.collections.get(NAME):raise RuntimeError('The finished glazing detail is already installed')
    current=scene.frame_current
    col=bpy.data.collections.new(NAME);scene.collection.children.link(col)
    n=occupants(scene)
    for mat in list(bpy.data.materials):
        if mat.name.startswith('Tower | insulating glass '):coat_material(mat)
    coat_material(bpy.data.materials['Tower | Reflective coated exterior lite'],True)
    # The original room cards were opaque during construction and could look
    # like a second blue/green sheet pasted on the outer lite in daytime. Use
    # a faint veiled shade while the weatherproof layer remains consistent.
    for mat in bpy.data.materials:
        if not mat.name.startswith('Tower | office vision '):continue
        p=mat.node_tree.nodes['Principled BSDF']
        p.inputs['Base Color'].default_value=(.107,.127,.143,1)
        p.inputs['Metallic'].default_value=.13;p.inputs['Roughness'].default_value=.18
        p.inputs['Coat Weight'].default_value=.76;p.inputs['Coat Roughness'].default_value=.065
    support_finish()
    m={k:stated(k,colour,rough,metal) for k,colour,rough,metal in (
            ('white',(.68,.657,.589),.27,.60),('side',(.27,.282,.276),.34,.73),
            ('rubber',(.015,.019,.020),.79,.012),('spacer',(.275,.281,.264),.38,.65),
            ('edge',(.084,.25,.216),.19,.12),('interlayer',(.165,.239,.222),.31,.04),
            ('rail lip',(.36,.36,.329),.27,.74),('clip',(.196,.216,.215),.38,.69),
            ('nut',(.367,.387,.368),.24,.79),('packer',(.039,.057,.059),.74,0))}
    for key in ('white','side','rail lip'):
        p=m[key].node_tree.nodes['Principled BSDF'];p.inputs['Coat Weight'].default_value=.30
        p.inputs['Coat Roughness'].default_value=.24
        aniso=p.inputs.get('Anisotropic IOR Level') or p.inputs.get('Anisotropy')
        if aniso:aniso.default_value=.25
    pane=m['edge'].node_tree.nodes['Principled BSDF'];pane.inputs['Transmission Weight'].default_value=.39;pane.inputs['IOR'].default_value=1.52
    rings=add_vertical_filaments(scene,col,m)
    hero_units(scene,col,m)
    panel_lens(scene,col)
    col['Units labelled']=n;col['Floors with drawn metal returns']=rings
    col['Reference']='KPF, Lotte World Tower, 2017; CTBUH architect project description, distinguished by its pale glass and vertical metal filigree.'
    col['Construction detail']='Drainage, protected silver ceramic enamel, gasket and receiver profile widths are interpreted from ordinary unitised practice; project-specific shop details are not publicly verified.'
    scene.frame_set(current)
    return col
