"""Skinned HM08 ironworker. All distances are metres in the 107F deck coordinate system.

The rest body, mature male target and the 163-bone MakeHuman rig and its weights are
CC0. Source URLs and attribution travel in the derived data and in the .blend.
"""
import gzip
import json
from math import cos, exp, pi, radians, sin, sqrt, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree


DATA = Path(__file__).resolve().parents[1] / 'assets' / 'worker_body_hm08.json.gz'
ORIGIN = Vector((-2.061, 1.686, .037))
Z = Vector((0., 0., 1.))
IDENTITY = Quaternion()
PREFIX = '107F fitter | '


def frame_rotation(forward, side):
    a = Vector(forward).normalized()
    b = (Vector(side) - a * a.dot(Vector(side))).normalized()
    return Matrix((a, b, a.cross(b))).transposed().to_quaternion()


def align_pair(a, b, target_a, target_b):
    return frame_rotation(target_a, target_b) @ frame_rotation(a, b).inverted()


def material(name, dark, light, roughness, grain, bump, existing=None):
    if existing and (result := bpy.data.materials.get(existing)):
        return result
    mat = bpy.data.materials.new(PREFIX + name)
    mat.diffuse_color = (*light, 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = roughness
    coords = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = grain
    noise.inputs['Detail'].default_value = 3
    links.new(coords.outputs['Generated'], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    links.new(noise.outputs['Fac'], ramp.inputs[0])
    links.new(ramp.outputs[0], shader.inputs['Base Color'])
    node = nodes.new('ShaderNodeBump')
    node.inputs['Distance'].default_value = bump
    node.inputs['Strength'].default_value = .27
    links.new(noise.outputs['Fac'], node.inputs['Height'])
    links.new(node.outputs[0], shader.inputs['Normal'])
    return mat


def factory():
    return {
        'skin':material('complexion and fine pores',(.285,.134,.079),(.49,.266,.16),.50,180,.00022),
        'lip':material('muted lip',(.213,.087,.062),(.362,.158,.101),.53,170,.00013),
        'hair':material('hairline and brow',(.013,.012,.011),(.042,.035,.028),.72,230,.00021),
        'shirt':material('washed drill work shirt',(.028,.049,.055),(.074,.115,.12),.83,220,.00044,'Tower | faded navy duck canvas'),
        'pants':material('reinforced slate twill',(.035,.046,.054),(.090,.105,.115),.87,260,.00043,'Tower | charcoal drill'),
        'knit':material('sand knit glove backs',(.199,.176,.125),(.565,.493,.342),.84,360,.00037),
        'grip':material('weathered nitrile palm',(.109,.033,.018),(.303,.093,.037),.70,305,.00031),
        'leather':material('dark protective boot uppers',(.028,.023,.019),(.119,.079,.049),.63,99,.00052),
        'rubber':material('tread and kick bumper',(.014,.017,.017),(.039,.041,.036),.80,150,.00069),
        'stitch':material('welt and eyelet thread',(.116,.08,.047),(.270,.193,.112),.84,65,.00049),
        'sclera':material('warm sclera',(.37,.28,.22),(.62,.51,.415),.39,50,.00003),
        'iris':material('brown iris',(.015,.012,.009),(.065,.038,.017),.31,30,.000015),
        'pupil':material('pupil',(.005,.004,.003),(.008,.007,.005),.25,24,.000005)
    }


def mesh_object(collection, label, coords, faces, mats, indices, root):
    mesh = bpy.data.meshes.new(PREFIX + label)
    mesh.from_pydata(coords, [], faces)
    mesh.update()
    for mat in mats:
        mesh.materials.append(mat)
    if indices:
        mesh.polygons.foreach_set('material_index', indices)
    for poly in mesh.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(PREFIX + label, mesh)
    collection.objects.link(ob)
    ob.parent = root
    return ob


def bind(ob, rig):
    modifier = ob.modifiers.new('Anatomical deformation', 'ARMATURE')
    modifier.object = rig
    modifier.use_deform_preserve_volume = True


def spawn_skeleton(collection, root, bones):
    skeleton = bpy.data.armatures.new(PREFIX + 'HM08')
    arm = bpy.data.objects.new(PREFIX + 'articulated skeleton', skeleton)
    collection.objects.link(arm)
    arm.parent = root
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    ordered = []
    pending = list(bones)
    while pending:
        for name in pending[:]:
            parent, head, tail = bones[name]
            if parent and parent not in ordered:
                continue
            b = skeleton.edit_bones.new(name)
            b.head, b.tail = head, tail
            if parent:
                b.parent = skeleton.edit_bones[parent]
            pending.remove(name)
            ordered.append(name)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.hide_render = True
    arm.select_set(False)
    return arm, ordered


def make_body(collection, root, arm, data, mats):
    names = list(mats)
    ob = mesh_object(collection, 'continuous HM08 body and gauntlets', data['vertices'],
                     data['faces'], [mats[n] for n in names], [], root)
    mesh = ob.data
    memberships = [[] for _ in mesh.vertices]
    for name, weights in data['weights'].items():
        vg = ob.vertex_groups.new(name=name)
        for idx, weight in weights:
            vg.add([idx], weight, 'REPLACE')
            memberships[idx].append((name,weight))
    bones = data['bones']
    tags = []
    offsets = []
    for v, weighted in zip(mesh.vertices, memberships):
        p, n = v.co, v.normal
        x,y,z = p
        side = '.R' if x<0 else '.L'
        wrist = Vector(bones['wrist'+side][1])
        elbow = Vector(bones['lowerarm01'+side][1])
        glove = (p-wrist).dot((wrist-elbow).normalized())
        hand = any(key.startswith(('finger','metacarpal','wrist','lowerarm02')) and w>.015 for key,w in weighted)
        if hand and glove>-.021:
            # One continuous surface through the wrist. The coating runs up the
            # palm, around the fingernails, and over the tips of the work glove.
            grade = 1 if x<0 else -1
            finger = max((w for key,w in weighted if key.startswith('finger')),default=0)
            sidewall = n.x*grade
            tag = 'grip' if sidewall>.25 or (finger>.45 and sidewall>-.30) else 'knit'
            disp = .0026 + .0018*exp(-((glove+.012)/.008)**2)
        elif any(key.startswith(('upperarm','lowerarm','shoulder','clavicle')) and w>.05 for key,w in weighted):
            tag = 'shirt'
            along = (p-elbow).dot((wrist-elbow).normalized())
            fold = (.0060*sin(155*along+6*y)+.0020*cos(92*along+12*z))*exp(-(along/.082)**2)
            cuff = .005*exp(-((glove+.035)/.018)**2)
            disp = .019 + 1.35*fold + cuff + .0041*sin(95*along+22*x+8*y)
        elif z < 1.015 and not any(key.startswith(('neck','head','jaw')) for key,w in weighted):
            tag = 'pants'
            leg = abs(x)
            k = exp(-((z-.47)/.12)**2)
            disp = .0255 + .0059*sin(64*z+19*y+leg*2) + k*.012*sin(88*z+17*y+8*x)
            disp += .009*exp(-((z-.205)/.075)**2)*(1+.55*sin(135*z+15*x-17*y))
        elif z < 1.462 and not any(key.startswith(('neck','head','jaw')) and w>.3 for key,w in weighted):
            tag,disp = 'shirt',.009+.0029*sin(55*z+18*x+8*y)
        else:
            tag,disp = 'skin',0.
            if z>1.60 and z > 1.677 - .069*max(0,(y+.061)/.14) + .016*cos(32*x) and y>-.116:
                tag,disp='hair',.0014
        tags.append(tag)
        offsets.append(n.copy()*disp)
    for v, shift in zip(mesh.vertices, offsets):
        v.co += shift
    mindex = {name:i for i,name in enumerate(names)}
    for face in mesh.polygons:
        face_tags=[tags[i] for i in face.vertices]
        tag=max(face_tags,key=face_tags.count)
        face.material_index=mindex[tag]
    mesh.update()
    bind(ob,arm)
    smooth=ob.modifiers.new('Glove knuckles and facial subdivision','SUBSURF')
    smooth.levels=1
    smooth.render_levels=1
    ob['source']=data['source']
    return ob


class AnatomyPose:
    """FK in armature-local coordinates; calibrated two-link arm and leg solves."""
    def __init__(self, bones):
        self.bones=bones
        self.positions={}
        self.rotations={}
        self.reach_errors={}
        self.wrist_contacts={}

    def rest(self,name,tail=False):
        return Vector(self.bones[name][2 if tail else 1])

    def add(self,name,rotation=None,head=None):
        parent=self.bones[name][0]
        q=self.rotations.get(parent, IDENTITY)
        if head is None:
            head=self.positions[parent]+q@(self.rest(name)-self.rest(parent)) if parent else self.rest(name)
        self.positions[name]=head
        self.rotations[name]=rotation if rotation is not None else q

    def pair(self,upper_a,upper_b,lower_a,lower_b,end,requested,pole):
        self.add(upper_a)
        start=self.positions[upper_a]
        a,b,c=self.rest(upper_a),self.rest(lower_a),self.rest(end)
        upper,lower=(b-a).length,(c-b).length
        distance=(requested-start).length
        ray=(requested-start).normalized()
        reach=min(upper+lower-.0001,distance)
        self.reach_errors[end]=max(0,distance-reach)
        along=(upper*upper-lower*lower+reach*reach)/(2*reach)
        apart=sqrt(max(0,upper*upper-along*along))
        orth=(pole-ray*pole.dot(ray)).normalized()
        mid=start+ray*along+orth*apart
        achieved=start+ray*reach
        q1=align_pair(b-a,c-b,mid-start,achieved-mid)
        q2=align_pair(c-b,b-a,achieved-mid,mid-start)
        self.add(upper_a,q1)
        self.add(upper_b,q1)
        self.add(lower_a,q2,mid)
        self.add(lower_b,q2)
        return achieved

    def set_hand(self,side,grip,across,forward,wrist_height,plate=False):
        wrist='wrist.'+side
        names=['finger%d-1.%s'%(n,side) for n in (2,3,4,5)]
        centroid=sum((self.rest(n) for n in names),Vector())/4
        across_rest=self.rest(names[-1])-self.rest(names[0])
        flat=(centroid-self.rest(wrist))
        target_orientation=align_pair(flat,across_rest,forward+Z*wrist_height,across)
        wrist_target=grip-target_orientation@(centroid-self.rest(wrist))
        self.wrist_contacts[side]=(wrist_target,target_orientation)
        suffix='.'+side
        prefixed=[n+suffix for n in ('upperarm01','upperarm02','lowerarm01','lowerarm02')]
        pole=Vector((-.59,.65,-.58) if side=='R' else (.59,-.13,-.76)).normalized()
        reached=self.pair(*prefixed,wrist,wrist_target,pole)
        self.add(wrist,target_orientation,reached)
        for digit in range(2,6):
            meta='metacarpal%d.%s'%(digit-1,side)
            self.add(meta)
            for k in (1,2,3):
                n='finger%d-%d.%s'%(digit,k,side)
                self.add(n)
                if plate:
                    # Compressed contact pads give a steady open supporting hand.
                    spread=across*((digit-3.4)*.115)
                    height=self.positions[n].z+ORIGIN.z
                    descend=max(-.51,min(.16,(.8976-height)/max(.002,(self.rest(n,True)-self.rest(n)).length)))
                    direction=forward+spread+Z*descend
                else:
                    push,down=((.95,-.32),(.29,-.96),(-.93,-.38))[k-1]
                    direction=forward*push + Z*down + across*((digit-3.4)*.044)
                v=self.rest(n,True)-self.rest(n)
                # Project the back of this finger consistently through its curl.
                self.add(n,align_pair(v,across_rest,direction,across))
        for k in (1,2,3):
            n='finger1-%d.%s'%(k,side)
            if plate:
                aim=(-across*1.15+forward*(.40+.18*k)-Z*(.22 if k<3 else .13))
            else:
                aim=((-across*.78+forward*.61-Z*.14),
                     (-across*.36+forward*.85-Z*.40),
                     (across*.28+forward*.37-Z*.86))[k-1]
            v=self.rest(n,True)-self.rest(n)
            self.add(n,align_pair(v,flat,aim,forward+Z*.13))


def animate(arm,order,data,scene):
    bones=data['bones']
    rest={b:arm.data.bones[b].matrix_local.copy() for b in order}
    relative={}
    controlled=set()
    for n in order:
        if n=='root' or n.startswith(('spine','neck','head','clavicle','shoulder','upperarm','lowerarm','upperleg','lowerleg','foot','wrist','metacarpal','finger','pelvis')):
            controlled.add(n)
            parent=bones[n][0]
            relative[n]=rest[n].inverted()@rest[parent] if parent else rest[n].inverted()
    previous={}
    errors={}
    samples={}
    last=scene.frame_current
    pivot=bpy.data.objects.get('Connection inspection | wrench drive center')
    for f in sorted(set(range(481,571,3))|{570}):
        scene.frame_set(f)
        u=(f-481)/89
        angle=pivot.rotation_euler.z if pivot else .61+.31*sin(u*3.75*pi-.50)+.071*sin(u*7.15*pi)
        along=Vector((cos(angle),sin(angle),0))
        across=Vector((sin(angle),-cos(angle),0))
        travel=cos(3.75*pi*u-.5)
        breath=sin(u*pi*2-.4)
        yaw=radians(13+1.7*travel)
        turn=Quaternion(Z,yaw)
        pitch=lambda x: turn@Quaternion((1,0,0),radians(x))
        p=AnatomyPose(bones)
        p.add('root',pitch(7),Vector((.003*travel,.010+.005*breath,.862)))
        for name in ('pelvis.R','pelvis.L'):
            p.add(name)
        for i,n in enumerate(('spine05','spine04','spine03','spine02','spine01','neck01','neck02','neck03','head')):
            tilt=(19,26,34,39,43,48,52,55,58)[i]+.9*breath+.7*travel
            q=pitch(tilt)
            if n=='head':
                q=Quaternion(Z,radians(2+.9*breath))@Quaternion((1,0,0),radians(57+.95*travel))
            p.add(n,q)
        for side in ('L','R'):
            p.add('clavicle.'+side)
            p.add('shoulder01.'+side)
        for s,sign in [('R',-1),('L',1)]:
            ankle=Vector((sign*.179-.014, (.123 if s=='R' else -.069),.06454))
            knee_pole=turn@Vector((.19*sign,-1,.15)).normalized()
            stem=[n+'.'+s for n in ('upperleg01','upperleg02','lowerleg01','lowerleg02')]
            foot='foot.'+s
            a=p.pair(*stem,foot,ankle,knee_pole)
            p.add(foot,Quaternion(Z,yaw+sign*.115),a)
        tool=Vector((-2.17,1.14,.912))+along*.218+Z*.047-ORIGIN
        # Dorsal knuckles ride just behind the top of the handle; PIP and DIP joints fold underneath.
        p.set_hand('R',tool-across*.018+Z*.029,-along,across,-.11)
        p.set_hand('L',Vector((-2.075+.0017*breath,1.016,.9132))-ORIGIN,
                   Vector((.925,-.380,0)),Vector((-.380,-.925,0)),-.27,True)
        for name in order:
            if name not in p.positions:
                p.add(name)
        matrices={}
        for n in order:
            basis=p.rotations[n].to_matrix()
            rotation=basis@rest[n].to_3x3()
            pose=rotation.to_4x4()
            pose.translation=p.positions[n]
            matrices[n]=pose
            if n not in controlled:
                continue
            parent=bones[n][0]
            local=relative[n]@matrices[parent].inverted()@pose if parent else relative[n]@pose
            loc,q,sc=local.decompose()
            b=arm.pose.bones[n]
            if n in previous:
                q.make_compatible(previous[n])
            previous[n]=q.copy()
            b.rotation_mode='QUATERNION'
            b.location=loc
            b.rotation_quaternion=q
            b.keyframe_insert('rotation_quaternion',frame=f,group=n)
            if n=='root' or loc.length>1e-5:
                b.keyframe_insert('location',frame=f,group=n)
        for k,v in p.reach_errors.items():
            errors[k]=max(v,errors.get(k,0.))
        if f in (481,526,570):
            samples[f]={n:tuple(round(i,4) for i in ORIGIN+p.positions[n]) for n in ('root','head','wrist.R','wrist.L','foot.R','foot.L','upperarm01.R','upperarm01.L','finger3-3.R','finger3-3.L')}
    arm['maximum_reach_residual_m']=json.dumps(errors)
    arm['deck_local_samples']=json.dumps(samples)
    scene.frame_set(last)
    return errors,samples


class StitchMesh:
    """A skinned continuous loft or small round seam bound to a supplied bone."""
    def __init__(self):
        self.v=[]; self.f=[]; self.mat=[]; self.bone=[]

    def ringed(self, rows, bone, material=0, close=False):
        start=len(self.v)
        count=len(rows[0])
        for row in rows:
            self.v.extend(row)
            self.bone.extend([bone]*count)
        for j in range(len(rows)-1):
            for i in range(count):
                self.f.append(tuple(start+k for k in (j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i)))
                self.mat.append(material)
        if close:
            self.f.extend((tuple(start+i for i in reversed(range(count))),
                           tuple(start+(len(rows)-1)*count+i for i in range(count))))
            self.mat.extend((material,material))

    def tube(self,path,radii,bone,material=0,sides=8):
        rows=[]
        for i,p in enumerate(map(Vector,path)):
            axis=(Vector(path[min(len(path)-1,i+1)])-Vector(path[max(0,i-1)])).normalized()
            aux=Vector((0,0,1)) if abs(axis.z)<.85 else Vector((1,0,0))
            a=axis.cross(aux).normalized()
            b=axis.cross(a).normalized()
            rows.append([p+radii[i]*(a*cos(tau*j/sides)+b*sin(tau*j/sides)) for j in range(sides)])
        self.ringed(rows,bone,material,True)

    def make(self,collection,name,mats,root,rig):
        ob=mesh_object(collection,name,self.v,self.f,mats,self.mat,root)
        for bone in set(self.bone):
            group=ob.vertex_groups.new(name=bone)
            group.add([i for i,b in enumerate(self.bone) if b==bone],1,'REPLACE')
        bind(ob,rig)
        return ob


def make_footwear(collection,root,rig,data,mats):
    out=StitchMesh()
    for side,sign in [('R',-1),('L',1)]:
        bone='foot.'+side
        at=Vector(data['bones'][bone][1]); cx=at.x;cy=at.y
        # Traverse from heel around the outside then the anatomic big-toe side.
        # All sections describe one continuous leather upper over a welted sole.
        points=[(-.035,.064),(.013,.069),(.044,.048),(.052,.00),(.053,-.064),(.062,-.118),(.065,-.151),(.050,-.190),(.027,-.211),(-.013,-.215),(-.043,-.204),(-.056,-.180),(-.059,-.136),(-.042,-.074),(-.040,-.005),(-.045,.035)]
        def outline(z,sx,sy,yoff=0):
            return [(cx+sign*x*sx, cy+y*sy+yoff,z + (.004*max(0,-y-.12)/.1)) for x,y in points]
        out.ringed([outline(.001,.95,.98),outline(.008,1.02,1.005),outline(.020,1.04,1.012),
                    outline(.024,1.025,1.008)],bone,1,True)
        out.ringed([outline(.023,1.02,1.003),outline(.032,1.,1.),outline(.051,.98,.986),
                    outline(.066,.94,.956),outline(.075,.88,.918)],bone,0,True)
        cuff=[]
        for z,yn,yp,width in [(.056,-.204,.053,.055),(.080,-.157,.058,.054),(.098,-.107,.057,.052),
                              (.132,-.055,.060,.048),(.166,-.048,.057,.046),(.185,-.052,.058,.049)]:
            row=[]
            for j in range(40):
                a=tau*j/40
                yy=(yp+yn)*.5+(yp-yn)*.5*sin(a)
                row.append((cx+width*cos(a),cy+yy,z-.004*sin(a)))
            cuff.append(row)
        out.ringed(cuff,bone,0,True)
        for boundary in [outline(.031,1.019,1.008),outline(.040,1.016,1.009)]:
            out.tube(boundary+[boundary[0]],[.0010]*(len(points)+1),bone,2,6)
        for j in range(5):
            z=.073+j*.014; y=-.148+j*.024
            for other in (-1,1):
                out.tube([(cx-.034,cy+y,z),(cx,cy+y-.005,z+.005),
                          (cx+.033,cy+y+.011*other,z+.009)],
                         [.0019,.0023,.0019],bone,2,6)
        for s in (-1,1):
            line=[(cx+s*.044,cy+.028,.170),(cx+s*.049,cy+.018,.128),
                  (cx+s*.053,cy-.036,.091),(cx+s*.050,cy-.103,.072)]
            out.tube(line,[.0012]*4,bone,2,6)
        ring=cuff[-1]+[cuff[-1][0]]
        out.tube(ring,[.004]*len(ring),bone,1,8)
    return out.make(collection,'stitched leather safety boots and lug soles',
                    [mats[k] for k in ('leather','rubber','stitch')],root,rig)


def make_face(collection,root,rig,data,mats):
    out=StitchMesh()
    bvh=BVHTree.FromPolygons([Vector(v) for v in data['vertices']],data['faces'],all_triangles=False)
    def front(x,z):
        hit,n,f,d=bvh.ray_cast(Vector((x,-.27,z)),Vector((0,1,0)),.45)
        return hit.y if hit is not None else -.10
    for side,sign in [('R',-1),('L',1)]:
        bone='eye.'+side; center=Vector(data['bones'][bone][1])
        # Anatomical globe, limbus and pupil. An anterior dome brings only the iris
        # through the open eyelids of the underlying face.
        size=.0121
        rows=[]
        for j in range(19):
            a=pi*(j+.0001)/18.0002
            rows.append([center+size*Vector((sin(a)*cos(tau*k/28),-cos(a),sin(a)*sin(tau*k/28))) for k in range(28)])
        out.ringed(rows,bone,0)
        for radius,inner,mi,shift in ((.0061,.00255,1,.00021),(.00256,.000001,2,.00035)):
            rr=[]
            for r in (inner,radius*.75,radius):
                rr.append([center+Vector((r*cos(tau*k/32),-sqrt(size**2-r**2)-shift,
                                               -.0010+r*sin(tau*k/32))) for k in range(32)])
            out.ringed(rr,bone,mi,inner<.001)
        # Brow hairs taper from their medial root towards the temple and vary by
        # strand. The cut hairline survives a hard-hat worn low over the brow.
        for i in range(41):
            t=i/40;xi=sign*(.015+t*.046);zi=center.z+.0177+.0057*sin(pi*t)-.0031*t
            xi+=sign*.00055*sin(i*2.12); zi+=.00145*sin(i*1.31)
            path=[]
            for k in range(3):
                xx=xi+sign*(k*.0010+.0011*t*k);zz=zi+.0018*k*(1-.79*t)
                path.append((xx,front(xx,zz)-.00066,zz))
            out.tube(path,[.00057,.00048,.0002],'head',3,5)
    return out.make(collection,'eyes and individually laid brows',[mats[k] for k in ('sclera','iris','pupil','hair')],root,rig)


def build(scene):
    """Return the new body, armature and stance. Companion wardrobe binds in rest space."""
    if bpy.data.objects.get(PREFIX+'stance'):
        raise ValueError('107F fitter already exists in this scene')
    with gzip.open(DATA,'rt') as stream:
        data=json.load(stream)
    coll=bpy.data.collections.new('107F | HM08 steelworker')
    scene.collection.children.link(coll)
    root=bpy.data.objects.new(PREFIX+'stance',None);coll.objects.link(root)
    root.parent=bpy.data.objects['Deck datum | above the 107th floor']
    root.location=ORIGIN
    arm,order=spawn_skeleton(coll,root,data['bones'])
    mats=factory()
    body=make_body(coll,root,arm,data,mats)
    boots=make_footwear(coll,root,arm,data,mats)
    face=make_face(coll,root,arm,data,mats)
    errors,samples=animate(arm,order,data,scene)
    return dict(body=body,armature=arm,root=root,boots=boots,face=face,collection=coll)
