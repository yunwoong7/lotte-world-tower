"""Refine the 35F placement shot inside its existing photography interval."""
from math import cos, sin, tau

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from photography import interpolate
from rise_floor import D, POUR, LAST, outlet


def read(block):
    xyz=np.empty((len(block.data),3),'f')
    block.data.foreach_get('co',xyz.ravel())
    return xyz


def mix_fraction(x):
    u=np.clip(x,0,1)
    return u*u*(3.-2.*u)


def landing(f):
    ox,oy,_=outlet(f)
    return ox+.026+.014*sin(8*(f-POUR)/24),oy-.017


def paste_ridges(x,y,f):
    ox,oy=landing(f)
    t=(f-POUR)/24
    dx=x-ox;dy=y-oy
    angle=np.arctan2(dy,dx);r=np.hypot(dx,dy)
    curving=r*(1.+.13*np.sin(3*angle+1.19)+.075*np.sin(5*angle+4.2*r-1.1))
    # Outflow leaves short overlapping folds on the downstream side and a
    # shallow trough beneath the jet, with a staggered edge around the foot.
    side=.62+.23*np.cos(angle+.63)+.15*np.cos(2*angle+1.1)
    first=.0105*np.exp(-((curving-.103-.009*np.sin(3*t+angle))/.025)**2)
    following=.0055*np.sin(63*curving-4.65*t+1.4*np.sin(2*angle)) * np.exp(-((r-.17)/.105)**2)
    trough=-.0090*np.exp(-((r/.053)**2))
    return (side*(first+following)+trough)*(1-mix_fraction((f-2189)/7))


def smooth_confluence(xyz, f):
    # The impact displaces the coarse depression and presses a smooth cushion
    # into the fresh material. Fit the local slope just outside the impact.
    bx,by=landing(f)
    dx=xyz[:,0]-bx
    dy=xyz[:,1]-by
    r=np.hypot(dx,dy)
    ring=(r>.10)&(r<.16)
    if ring.sum()<6:return
    plane=np.column_stack((np.ones(ring.sum()),dx[ring],dy[ring]))
    z0,gx,gy=np.linalg.lstsq(plane,xyz[ring,2],rcond=None)[0]
    falloff=1-mix_fraction((r-.058)/.114)
    alive=mix_fraction((2194-f)/5)
    local=z0+gx*dx+gy*dy+.016*np.exp(-(r/.086)**2)
    xyz[:,2]+=(local-xyz[:,2])*falloff*alive


def mesh_at(wet, keys, faces, f):
    previous=keys[0]
    for key in keys[1:]:
        if key[0]>=f:break
        previous=key
    lo,p=previous
    hi,q=key
    weight=max(0,min(1,(f-lo)/max(1,hi-lo)))
    xyz=p+weight*(q-p)
    return BVHTree.FromPolygons(xyz,faces,all_triangles=False)


def height_at(tree,x,y):
    hit,normal,_,_=tree.ray_cast((x,y,D+.80),(0.,0.,-1.),1.25)
    if hit is None:return D-.018,0.,0.
    if normal.z<0:normal=-normal
    return hit.z,-normal.x/max(.40,normal.z),-normal.y/max(.40,normal.z)


def worn_chip_material():
    material=bpy.data.materials.new('Placement | wet mineral faces with cement on the edges')
    material.use_nodes=True
    tree=material.node_tree
    shader=tree.nodes.get('Principled BSDF')
    color=tree.nodes.new('ShaderNodeVertexColor');color.layer_name='Wet chip and cement'
    coord=tree.nodes.new('ShaderNodeTexCoord')
    noise=tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1250;noise.inputs['Detail'].default_value=3
    tree.links.new(coord.outputs['Object'],noise.inputs['Vector'])
    speck=tree.nodes.new('ShaderNodeValToRGB')
    speck.color_ramp.elements[0].color=(.66,.67,.64,1)
    speck.color_ramp.elements[1].color=(1,1,1,1)
    tree.links.new(noise.outputs['Fac'],speck.inputs[0])
    mult=tree.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=.59
    tree.links.new(color.outputs['Color'],mult.inputs[1]);tree.links.new(speck.outputs[0],mult.inputs[2])
    tree.links.new(mult.outputs[0],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.46;shader.inputs['Coat Weight'].default_value=.25
    shader.inputs['Coat Roughness'].default_value=.22
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.00024
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);tree.links.new(bump.outputs[0],shader.inputs['Normal'])
    return material


def aggregate(wet,old,keys,faces):
    rng=np.random.default_rng(23523511)
    count=1190
    positions=np.column_stack([rng.uniform(-2.02,1.37,count),rng.uniform(-2.95,-1.04,count)])
    sizes=np.clip(rng.lognormal(np.log(.0061),.47,count),.0025,.0185)
    stone=[]
    for i in range(count):
        r=sizes[i];a=rng.uniform(0,tau);aspect=rng.uniform(.46,.96)
        height=r*rng.uniform(.50,1.05)
        n=int(rng.integers(5,11))
        angles=(np.arange(n)+rng.uniform(-.20,.20,n))*tau/n
        radius=rng.uniform(.80,1.16,n)
        u=radius*np.cos(angles);v=radius*np.sin(angles)
        tx,ty=rng.uniform(-.28,.28,2);tilt=rng.uniform(-.32,.32)
        exposure=rng.uniform(.04,.53)
        # The upper face is offset, split along a diagonal and cropped by the
        # paste plane. Chips emerge as shoulders, slivers, or several cut faces.
        belt=np.column_stack([u,v,rng.uniform(-.30,.22,n)])
        lower=belt*np.array([.77,.78,0]);lower[:,2]=-.97
        top_factor=rng.uniform(.38,.79,n)
        top=np.column_stack([u*top_factor+tx,v*top_factor+ty,.56+tilt*u+rng.uniform(-.13,.13,n)])
        val=np.row_stack([lower,belt,top])
        val[:,2]=height*(val[:,2]-.54+exposure)
        ux,vy=r*val[:,0],r*aspect*val[:,1]
        coords=np.column_stack([ux*cos(a)-vy*sin(a),ux*sin(a)+vy*cos(a),val[:,2]])
        fs=[(j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n)]
        fs.extend((n+j,2*n+j,2*n+(j+1)%n,n+(j+1)%n) for j in range(n))
        split=n//2
        fs.extend([tuple(2*n+j for j in range(split+1)),tuple([2*n,*range(2*n+split,3*n)])])
        fs=[tuple(reversed(f)) for f in fs[:2*n]]+fs[2*n:]
        palette=((.051,.058,.056),(.080,.081,.071),(.113,.117,.107),(.128,.122,.101),(.067,.079,.080))
        mineral=np.array(palette[rng.choice(5,p=(.21,.25,.28,.10,.16))])*rng.uniform(.90,1.11)
        paste=np.array((.085,.092,.085))*rng.uniform(.87,1.16)
        covered=rng.choice([.04,.26,.54,.78],p=[.18,.31,.34,.17])
        topcoat=np.clip(covered+rng.normal(0,.10,n),0,.95)
        c=np.vstack([np.tile(paste,(n,1)),np.tile(paste*.95+mineral*.05,(n,1)),
                     (1-topcoat[:,None])*mineral+topcoat[:,None]*paste])
        stone.append((coords,fs,c,n))
    offsets=np.concatenate([[0],np.cumsum([len(s[0]) for s in stone])])
    stoneids=np.repeat(np.arange(count),np.diff(offsets))
    offsets_xy=np.row_stack([s[0] for s in stone]).astype('f')
    colors=np.row_stack([s[2] for s in stone]).astype('f')
    geometry_faces=[tuple(offsets[i]+q for q in face) for i,(_,fs,_,_) in enumerate(stone) for face in fs]
    def positions_at(f):
        bvh=mesh_at(wet,keys,faces,f)
        level=np.array([height_at(bvh,x,y) for x,y in positions])
        reveal=mix_fraction((level[:,0]-D-.074)/.049)
        # Each base sits partly under the local plane even on a steep shoulder.
        xyz=np.empty_like(offsets_xy)
        xyz[:,:2]=positions[stoneids]+offsets_xy[:,:2]*reveal[stoneids,None]
        xyz[:,2]=(level[stoneids,0]-.00035+reveal[stoneids]*(offsets_xy[:,2]+
                   level[stoneids,1]*offsets_xy[:,0]+level[stoneids,2]*offsets_xy[:,1]))
        return xyz
    mesh=bpy.data.meshes.new('35F | irregular damp crushed aggregate')
    mesh.from_pydata(positions_at(POUR).tolist(),[],geometry_faces)
    mesh.materials.append(worn_chip_material())
    # Worn sides stay soft; the two broad broken faces retain their edges.
    mesh.polygons.foreach_set('use_smooth',np.array([soft for s in stone for soft in ([True]*(2*s[3])+[False,False])],dtype=bool))
    rgba=np.column_stack([colors,np.ones(len(colors),'f')]).astype('f')
    attr=mesh.color_attributes.new(name='Wet chip and cement',type='FLOAT_COLOR',domain='POINT')
    attr.data.foreach_set('color',rgba.ravel());mesh.update()
    # Swap only this shot's old five-sided grit. Its visibility keys and parent
    # survive and it cannot appear at the earlier foundation placement.
    old.data=mesh
    old.shape_key_add(name='Rest')
    old.data.shape_keys.use_relative=False
    for f in sorted(set(range(POUR,LAST+1,4))|{LAST}):
        block=old.shape_key_add(name=f'Settlement at {f}')
        block.data.foreach_set('co',positions_at(f).ravel());block.interpolation='KEY_LINEAR'
        sk=old.data.shape_keys;sk.eval_time=block.frame;sk.keyframe_insert('eval_time',frame=f)
    interpolate(old.data.shape_keys)


def stream_film(flow,wet):
    # Both surfaces share exactly the same cement and water response where
    # they meet. Higher up, the texture travels down with the discharged mix.
    mat=wet.material_slots[0].material.copy()
    mat.name='Placement | descending mix blending into the same wet paste'
    slot=flow.material_slots[0];slot.link='OBJECT';slot.material=mat
    mesh=flow.data
    row=np.repeat(np.arange(23),28)
    adv=mesh.attributes.new('Downstream movement','FLOAT','POINT')
    adv.data.foreach_set('value',(1-mix_fraction((row-14)/6)).astype('f'))
    tree=mat.node_tree
    mask=tree.nodes.new('ShaderNodeAttribute');mask.attribute_name='Downstream movement'
    # Move small material streaks at a constant speed, then fade their
    # contrast as the paste fans out. A varying texture-coordinate offset
    # here would stretch the noise derivatives used by the wet-paste bump.
    tc=tree.nodes.new('ShaderNodeTexCoord')
    moving=tree.nodes.new('ShaderNodeVectorMath');moving.operation='ADD'
    tree.links.new(tc.outputs['Object'],moving.inputs[0])
    for f,rise in ((2075,0),(2193,3.35)):
        moving.inputs[1].default_value=(0,0,rise)
        moving.inputs[1].keyframe_insert('default_value',frame=f)
    stretch=tree.nodes.new('ShaderNodeVectorMath');stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(96,96,26)
    tree.links.new(moving.outputs[0],stretch.inputs[0])
    grain=tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=1.0;grain.inputs['Detail'].default_value=2.0
    tree.links.new(stretch.outputs[0],grain.inputs['Vector'])
    dye=tree.nodes.new('ShaderNodeValToRGB')
    dye.color_ramp.elements[0].color=(.72,.73,.72,1)
    dye.color_ramp.elements[1].color=(1.,1.,1.,1)
    tree.links.new(grain.outputs['Fac'],dye.inputs[0])
    shader=tree.nodes.get('Principled BSDF')
    color=shader.inputs['Base Color'].links[0].from_socket
    pigment=tree.nodes.new('ShaderNodeMixRGB');pigment.blend_type='MULTIPLY'
    tree.links.new(mask.outputs['Fac'],pigment.inputs[0])
    tree.links.new(color,pigment.inputs[1]);tree.links.new(dye.outputs[0],pigment.inputs[2])
    tree.links.new(pigment.outputs[0],shader.inputs['Base Color'])
    # In the last few millimetres paste spreads over the bed. Transfer the
    # bed's evaluated split normals at each frame so the wet reflection turns
    # continuously across the join. The original strip winding faces inward.
    mesh.flip_normals()
    # Interpolate evaluated bed normals only where both surfaces share a tangent.
    blend=flow.vertex_groups.new(name='Confluence with bed')
    for i in range(18,23):
        blend.add(list(range(i*28,(i+1)*28)),float(mix_fraction((i-18)/2.2)),'REPLACE')
    transfer=flow.modifiers.new('Surface normals at confluence','DATA_TRANSFER')
    transfer.object=wet
    transfer.use_loop_data=True
    transfer.data_types_loops={'CUSTOM_NORMAL'}
    transfer.loop_mapping='POLYINTERP_NEAREST'
    transfer.vertex_group=blend.name
    attr=mesh.attributes.new('Contact film coverage','FLOAT','POINT')
    coverage=(1-mix_fraction((row-17.4)/2.25)).astype('f')
    attr.data.foreach_set('value',coverage)
    coverage_node=tree.nodes.new('ShaderNodeAttribute');coverage_node.attribute_name=attr.name
    out=next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    surface=out.inputs['Surface'].links[0].from_socket
    veil=tree.nodes.new('ShaderNodeMixShader')
    clear=tree.nodes.new('ShaderNodeBsdfTransparent')
    shadow=tree.nodes.new('ShaderNodeLightPath')
    cube=tree.nodes.new('ShaderNodeMath');cube.operation='POWER';cube.inputs[1].default_value=4
    tree.links.new(coverage_node.outputs['Fac'],cube.inputs[0])
    visibility=tree.nodes.new('ShaderNodeMixRGB')
    tree.links.new(shadow.outputs['Is Shadow Ray'],visibility.inputs[0])
    tree.links.new(coverage_node.outputs['Fac'],visibility.inputs[1])
    tree.links.new(cube.outputs[0],visibility.inputs[2])
    tree.links.new(visibility.outputs[0],veil.inputs[0])
    tree.links.new(clear.outputs[0],veil.inputs[1]);tree.links.new(surface,veil.inputs[2])
    tree.links.new(veil.outputs[0],out.inputs['Surface'])
    interpolate(tree)


def apply(scene):
    wet=bpy.data.objects['Floor pour | growing concrete edge closing around the mesh']
    flow=bpy.data.objects['Floor pour | irregular free-falling pump discharge']
    old=bpy.data.objects['Floor pour | individual aggregate settling in wet ridges']
    if wet.get('Impact and embedded aggregate'):return
    previous=scene.frame_current
    for ob in (wet,flow,old):
        assert ob.data.users==1
    before={}
    for f in (1,200,2074,2197,2353,2497,2641,2784):
        scene.frame_set(f)
        before[f]=[(ob.hide_render,ob.hide_viewport) for ob in (wet,flow,old)]
        assert all(render and view for render,view in before[f])
    keys=[]
    for block in wet.data.shape_keys.key_blocks:
        label=block.name.split()[-1];f=int(label) if label.isdigit() else POUR
        xyz=read(block)
        xyz[:,2]+=paste_ridges(xyz[:,0],xyz[:,1],f)
        smooth_confluence(xyz,f)
        block.data.foreach_set('co',xyz.ravel())
        if label.isdigit():keys.append((f,xyz))
    keys.sort(key=lambda q:q[0])
    faces=[list(p.vertices) for p in wet.data.polygons]
    for block in flow.data.shape_keys.key_blocks:
        label=block.name.split()[-1];f=int(label) if label.isdigit() else POUR
        xyz=read(block).reshape(23,28,3)
        frac=mix_fraction((2193.5-f)/5);bx,by=landing(f)
        t=(f-POUR)/24
        bvh=mesh_at(wet,keys,faces,f)
        # Relax the stream into an almost axisymmetric flared foot. The
        # turning profile arrives tangent to the local deposit before the
        # mesh terminates below it, without an overhanging flange.
        for j in range(28):
            a=tau*j/28
            cx,cy,cz=xyz[13,j]
            near_r=np.hypot(cx-bx,cy-by)
            foot_r=(.164+.011*cos(a+.7)+.007*sin(3*a-1.2*t))*frac
            initial_z=cz-height_at(bvh,cx,cy)[0]
            for row in range(14,23):
                u=(row-13)/9
                raw=xyz[row,j]
                ease=mix_fraction(u/.62)
                r=near_r+(foot_r-near_r)*u**2.2
                x=raw[0]+(bx+r*cos(a)-raw[0])*ease
                y=raw[1]+(by+r*sin(a)-raw[1])*ease
                bed=height_at(bvh,x,y)[0]
                dz=initial_z*(1-u)**2.70-.009*mix_fraction((u-.80)/.2)
                z=raw[2]+(bed+dz-raw[2])*mix_fraction(u/.50)
                xyz[row,j]=(x,y,z)
        block.data.foreach_set('co',xyz.ravel())
    stream_film(flow,wet)
    aggregate(wet,old,keys,faces)
    wet['Impact and embedded aggregate']=True
    for f,observed in before.items():
        scene.frame_set(f)
        assert observed==[(ob.hide_render,ob.hide_viewport) for ob in (wet,flow,old)]
    scene.frame_set(previous)
