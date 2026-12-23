"""Pattern pieces cut against the HM08 fitter's actual rest surface, in metres.

The UVs in these pattern pieces are meter coordinates. Every new vertex uses
barycentric weights from the original skin triangle; the hat follows the head.
"""
from functools import lru_cache
from math import asin, cos, exp, pi, sin, tau
from random import Random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


NAME = 'Worker | fitted vest and hard hat'
UP = Vector((0, 0, 1))


def _key_visibility(obj):
    for frame,hidden in ((1,True),(480,True),(481,False),(570,False),(571,True),(1584,True)):
        for attr in ('hide_viewport','hide_render'):
            setattr(obj,attr,hidden);obj.keyframe_insert(attr,frame=frame)


def _pbr(name,colour,rough,metal=0):
    m=bpy.data.materials.new('Fitter garment | '+name);m.diffuse_color=(*colour,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*colour,1);p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    return m,p


def _cloth(name,lo,hi,scale,sheen=.26):
    m,p=_pbr(name,hi,.78);tr=m.node_tree
    uv=tr.nodes.new('ShaderNodeUVMap');uv.uv_map='Garment | metres'
    noise=tr.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=3.2;tr.links.new(uv.outputs[0],noise.inputs['Vector'])
    r=tr.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position=.22;r.color_ramp.elements[0].color=(*lo,1)
    r.color_ramp.elements[1].position=.80;r.color_ramp.elements[1].color=(*hi,1)
    tr.links.new(noise.outputs['Fac'],r.inputs[0]);tr.links.new(r.outputs[0],p.inputs['Base Color'])
    yarn=[]
    for direc,k in (('X',705.),('Y',1040.)):
        wave=tr.nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction=direc
        wave.inputs['Scale'].default_value=k;wave.inputs['Distortion'].default_value=.24
        wave.inputs['Detail Scale'].default_value=.37;tr.links.new(uv.outputs[0],wave.inputs['Vector'])
        yarn.append(wave.outputs['Fac'])
    x=tr.nodes.new('ShaderNodeMath');x.operation='MULTIPLY'
    for a,b in zip(yarn,x.inputs):tr.links.new(a,b)
    bump=tr.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.00034
    bump.inputs['Strength'].default_value=.47;tr.links.new(x.outputs[0],bump.inputs['Height'])
    tr.links.new(bump.outputs[0],p.inputs['Normal']);p.inputs['Sheen Weight'].default_value=sheen
    p.inputs['Sheen Roughness'].default_value=.71
    return m


def _materials():
    orange=_cloth('sun-faded orange woven polyester',(.243,.043,.008),(.72,.163,.018),12.)
    dark=_cloth('charcoal binding and zipper tape',(.022,.026,.027),(.063,.068,.061),20.)
    reflective,p=_pbr('glass-bead silver tape',(.52,.55,.47),.44,.13)
    p.inputs['Coat Weight'].default_value=.20;p.inputs['Coat Roughness'].default_value=.36
    tr=reflective.node_tree;uv=tr.nodes.new('ShaderNodeUVMap');uv.uv_map='Garment | metres'
    n=tr.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1300.;n.inputs['Detail'].default_value=2.
    tr.links.new(uv.outputs[0],n.inputs[0])
    fine=tr.nodes.new('ShaderNodeBump');fine.inputs['Distance'].default_value=.00012;fine.inputs['Strength'].default_value=.28
    tr.links.new(n.outputs[0],fine.inputs['Height']);tr.links.new(fine.outputs[0],p.inputs['Normal'])
    thread,_=_pbr('sand and ochre topstitch',(.50,.31,.13),.79)
    rubber,_=_pbr('black rubber and strap anchors',(.020,.026,.026),.70,.05)
    alloy,p=_pbr('brushed zinc slider',(.27,.28,.239),.32,.79);p.inputs['Coat Weight'].default_value=.13
    white,p=_pbr('scuffed warm ivory helmet resin',(.75,.73,.61),.39,.01)
    p.inputs['Coat Weight'].default_value=.21;p.inputs['Coat Roughness'].default_value=.31
    tr=white.node_tree;uv=tr.nodes.new('ShaderNodeUVMap');uv.uv_map='Garment | metres'
    ns=tr.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=49;ns.inputs['Detail'].default_value=3.8
    tr.links.new(uv.outputs[0],ns.inputs[0]);rough=tr.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=.30;rough.inputs['To Max'].default_value=.54
    tr.links.new(ns.outputs['Fac'],rough.inputs['Value']);tr.links.new(rough.outputs[0],p.inputs['Roughness'])
    worn,_=_pbr('dust under helmet rim',(.32,.30,.235),.65)
    return dict(orange=orange,dark=dark,reflective=reflective,thread=thread,rubber=rubber,alloy=alloy,white=white,worn=worn)


def _interpolate(x,rows):
    for (a,u),(b,v) in zip(rows,rows[1:]):
        if x<=b:
            t=max(0,min(1,(x-a)/(b-a)));return u+(v-u)*t
    return rows[-1][1]


def _bary(p,a,b,c):
    u=b-a;v=c-a;w=p-a
    aa=u.dot(u);bb=u.dot(v);cc=v.dot(v);s=w.dot(u);t=w.dot(v);den=aa*cc-bb*bb
    if abs(den)<1e-12:return (1.,0.,0.)
    y=(cc*s-bb*t)/den;z=(aa*t-bb*s)/den
    weights=[max(0.,min(1.,x)) for x in (1-y-z,y,z)]
    total=sum(weights) or 1.
    return tuple(a/total for a in weights)


class Skin:
    def __init__(self,body):
        self.me=body.data;self.me.calc_loop_triangles();self.coords=[v.co.copy() for v in self.me.vertices]
        self.normals=[v.normal.copy() for v in self.me.vertices]
        self.tris=[];arm_names={g.index for g in body.vertex_groups if any(s in g.name.lower() for s in ('upperarm','lowerarm','wrist','finger','hand','thumb'))}
        arm=[sum(g.weight for g in v.groups if g.group in arm_names) for v in self.me.vertices]
        for t in self.me.loop_triangles:
            ids=tuple(t.vertices);p=[self.coords[i] for i in ids]
            center=sum(p,Vector())/3
            if .83<center.z<1.54 and abs(center.x)<.27 and sum(arm[i] for i in ids)/3<.67:
                self.tris.append(ids)
        self.bvh=BVHTree.FromPolygons(self.coords,self.tris,all_triangles=True)
        self.vweights=[tuple((body.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>.0001) for v in self.me.vertices]

    def hit(self,start,ray,guess):
        p,n,idx,_=self.bvh.ray_cast(start,ray,.87)
        if p is None:
            p,n,idx,_=self.bvh.find_nearest(guess)
        if p is None:raise RuntimeError('The fitter rest body does not contain a torso')
        ids=self.tris[idx];w=_bary(p,*(self.coords[i] for i in ids))
        averaged=sum((self.normals[i]*fac for i,fac in zip(ids,w)),Vector())
        if averaged.length>.05:n=averaged.normalized()
        out={}
        for i,fac in zip(ids,w):
            for group,weight in self.vweights[i]:out[group]=out.get(group,0.)+fac*weight
        out={g:v for g,v in out.items() if v>.0002}
        norm=sum(out.values()) or 1.
        return p,n.normalized(),tuple((g,z/norm) for g,z in out.items())

    @lru_cache(maxsize=26000)
    def surface(self,theta,z):
        # The ray starts inside the rib cage. It hits the torso before it can
        # reach the adjacent arm, even in the axilla of the neutral A-pose.
        cy=_interpolate(z,((.89,-.029),(1.05,-.055),(1.24,-.038),(1.38,.003),(1.45,.002)))
        direction=Vector((sin(theta),-cos(theta),0));start=Vector((0,cy,z))
        p,n,w=self.hit(start,direction,start+direction*.154)
        if n.dot(direction)<0:n=-n
        # Above the chest the pattern follows shoulder breadth. A horizontal
        # radial projection here would taper both straps into the neck.
        v=max(0.,min(1.,(z-1.175)/.15));v=v*v*(3-2*v)
        c=cos(theta)
        side_blend=max(0.,min(1.,(abs(c)-.16)/.22))
        if v*side_blend>.0001:
            front=1 if c>0 else -1
            x=.181*sin(theta)
            outside=Vector((x,-front*.46,z))
            q,qn,qw=self.hit(outside,Vector((0,front,0)),Vector((x,-front*.053,z)))
            if qn.y*front>0:qn=-qn
            fac=v*side_blend
            p=p.lerp(q,fac);n=n.lerp(qn,fac).normalized()
            weights={}
            for source,amount in ((w,1-fac),(qw,fac)):
                for name,weight in source:weights[name]=weights.get(name,0.)+amount*weight
            w=tuple((k,value) for k,value in weights.items() if value>.00001)
        if n.dot(direction)<.08:n=(n+.12*direction).normalized()
        return p,n,w

    @staticmethod
    def top(theta):
        t=abs((theta+pi)%(2*pi)-pi)
        return _interpolate(t,((0,1.292),(.13,1.312),(.30,1.354),(.49,1.407),(.71,1.413),(.99,1.401),
                               (1.10,1.358),(1.31,1.292),(pi*.5,1.248),(1.82,1.292),(2.04,1.365),
                               (2.15,1.406),(2.39,1.419),(2.65,1.415),(2.87,1.414),(pi,1.412)))
    @staticmethod
    def bottom(theta):return .947+.0032*cos(3*theta-.41)+.0020*sin(6*theta)
    @staticmethod
    def allowance(theta,z):
        v=(z-.947)/.50
        belly=exp(-((z-1.01-.012*sin(theta*2))/.055)**2)
        arm=exp(-((z-1.259+.041*cos(theta*2))/.112)**2)
        folds=.0038*sin(51*z+4*theta+.82*cos(4.3*theta))*belly
        folds+=.0039*cos(3.5*theta+6.2*v)*arm+.0019*sin(12*theta+1.8*v)+.0011*cos(26*theta-4*v)
        side=abs((theta+pi)%tau-pi)
        underarm=.0075*exp(-((side-1.57)/.34)**2-((z-1.20)/.105)**2)
        return .0078+(.0060 if z<1.05 else .0023)+folds+underarm
    def at(self,theta,z,offset=0):
        p,n,w=self.surface(round(theta,6),round(z,6))
        return (p+n*(self.allowance(theta,z)+offset),n,w)
    def over(self,side,theta,v,offset=0):
        left=self.at(side*theta,self.top(side*theta),0);br=side*(pi-theta)
        right=self.at(br,self.top(br),0)
        if v<.0001:return self.at(side*theta,self.top(side*theta),offset)
        if v>.9999:return self.at(br,self.top(br),offset)
        a=left[0].lerp(right[0],v)
        p,n,w=self.hit(Vector((a.x,a.y,1.55)),-UP,Vector((a.x,a.y,1.44)))
        if n.z<0:n=-n
        # Keep the pattern continuous at both shoulder seams.
        raw=p+n*(.0100+offset+.0009*sin(9*v))
        correction=exp(-v/.11)*(left[0]-raw)+exp(-(1-v)/.11)*(right[0]-raw)
        return raw+correction,n,w


class Piece:
    def __init__(self):
        self.v=[];self.w=[];self.uv=[];self.f=[];self.ids=[];self.mats=[]
    def vertex(self,data,u=0,v=0):
        self.v.append(tuple(data[0]));self.w.append(data[2]);self.uv.append((u,v))
        return len(self.v)-1
    def face(self,ids,m):
        if m not in self.mats:self.mats.append(m)
        self.f.append(tuple(ids));self.ids.append(self.mats.index(m))
    def grid(self,nx,ny,fn,m,uv=None,flip=False):
        beg=len(self.v)
        for j in range(ny+1):
            y=j/ny
            for i in range(nx+1):
                x=i/nx;uvv=uv(x,y) if uv else (x,y)
                self.vertex(fn(x,y),*uvv)
        for j in range(ny):
            for i in range(nx):
                a=beg+j*(nx+1)+i;row=nx+1;idx=(a,a+1,a+row+1,a+row)
                self.face(idx[::-1] if flip else idx,m)
    def ribbon(self,pts,width,m):
        if len(pts)<2:return
        beg=len(self.v);d=0.
        for i,(p,n,w) in enumerate(pts):
            p=Vector(p);axis=(Vector(pts[min(len(pts)-1,i+1)][0])-Vector(pts[max(0,i-1)][0])).normalized()
            side=n.cross(axis).normalized()*width/2
            if i:d+=(p-Vector(pts[i-1][0])).length
            self.vertex((p-side,n,w),0,d);self.vertex((p+side,n,w),width,d)
        for i in range(len(pts)-1):
            j=beg+2*i;self.face((j,j+2,j+3,j+1),m)
    def tube(self,pts,r,m,sides=6):
        if len(pts)<2:return
        beg=len(self.v);d=0;previous=None
        for i,(p,n,w) in enumerate(pts):
            p=Vector(p);t=(Vector(pts[min(len(pts)-1,i+1)][0])-Vector(pts[max(0,i-1)][0])).normalized()
            if i:d+=(p-Vector(pts[i-1][0])).length
            a=(n-t*n.dot(t)).normalized() if previous is None else (previous-t*previous.dot(t)).normalized()
            if a.length<.03:a=t.orthogonal().normalized()
            b=t.cross(a).normalized();previous=a
            for j in range(sides):
                off=r*(a*cos(j*tau/sides)+b*sin(j*tau/sides))
                self.vertex((p+off,n,w),r*tau*j/sides,d)
        for i in range(len(pts)-1):
            for j in range(sides):
                k=(j+1)%sides;a=beg+i*sides
                self.face((a+j,a+k,a+sides+k,a+sides+j),m)
    def finish(self,name,col,body,rig,solid=0):
        if not self.f:return None
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(self.v,[],self.f)
        for m in self.mats:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.ids)
        mesh.polygons.foreach_set('use_smooth',[True]*len(self.f))
        uv=mesh.uv_layers.new(name='Garment | metres')
        uv.data.foreach_set('uv',[k for poly in mesh.polygons for idx in poly.vertices for k in self.uv[idx]])
        mesh.update()
        ob=bpy.data.objects.new(name,mesh);col.objects.link(ob)
        ob.parent=body.parent;ob.matrix_parent_inverse=body.matrix_parent_inverse.copy();ob.matrix_basis=body.matrix_basis.copy()
        groups={}
        for i,weights in enumerate(self.w):
            for bone,value in weights:
                if bone not in groups:groups[bone]=ob.vertex_groups.new(name=bone)
                groups[bone].add([i],value,'REPLACE')
        ar=ob.modifiers.new('Follow the fitter', 'ARMATURE');ar.object=rig
        original=next((m for m in body.modifiers if m.type=='ARMATURE'),None)
        if original:ar.use_deform_preserve_volume=original.use_deform_preserve_volume
        if solid:
            thick=ob.modifiers.new('Turned textile edge','SOLIDIFY');thick.thickness=solid;thick.offset=-.60
        _key_visibility(ob)
        return ob


def _stitches(piece,track,m,step=.0080):
    if len(track)<2:return
    carried=0.;next_begin=0.;draw=[]
    for a,b in zip(track,track[1:]):
        length=(b[0]-a[0]).length
        if length<.00001:continue
        while next_begin<carried+length:
            lo=max(0.,(next_begin-carried)/length);hi=min(1.,(next_begin+step*.58-carried)/length)
            if hi>lo:
                w=a[2] if lo<.5 else b[2]
                def sample(t):
                    n=a[1].lerp(b[1],t).normalized()
                    return a[0].lerp(b[0],t)+n*.00042,n,w
                piece.tube([sample(lo),sample(hi)],.00040,m,5)
            next_begin+=step
        carried+=length


def _vest(s,m):
    cloth=Piece();trim=Piece();thread=Piece();accessories=Piece()
    gap=.042
    def theta(u):return gap+u*(tau-2*gap)
    def band_material(a,z):
        t=abs((a+pi)%tau-pi)
        t=min(t,pi-t)
        return m['reflective'] if (1.099<z<1.149) or (z>=1.149 and tlo<t<thi) else m['orange']
    # Reflective tape and orange base share one tailor's grid. The material
    # seam can bend through a shoulder without the two surfaces crossing.
    t0,t1=.49,1.00
    tlo,thi=.555,.913
    breaks={gap,tau-gap}
    for reflect_edge in (t0,t1,tlo,thi):
        for t in (reflect_edge,pi-reflect_edge,pi+reflect_edge,tau-reflect_edge):
            if gap<t<tau-gap:breaks.add(t)
    for i in range(125):breaks.add(gap+(tau-2*gap)*i/124)
    angles=sorted(breaks)
    def lower_z(a,v):
        if v<.35:return s.bottom(a)+(1.099-s.bottom(a))*v/.35
        if v<.45:return 1.099+(1.149-1.099)*(v-.35)/.10
        return 1.149+(s.top(a)-1.149)*(v-.45)/.55
    columns=len(angles)
    for j in range(61):
        for i,t in enumerate(angles):
            z=lower_z(t,j/60)
            cloth.vertex(s.at(t,z),t*.149,z)
            if j and i:
                k=j*columns+i
                angle=(angles[i-1]+t)*.5
                cloth.face((k-columns-1,k-columns,k,k-1),band_material(angle,lower_z(angle,(j-.5)/60)))
    # Patches reach over the shoulder crest rather than bridging in a plane.
    for side in (-1,1):
        for a,b,material in ((t0,tlo,m['orange']),(tlo,thi,m['reflective']),(thi,t1,m['orange'])):
            cloth.grid(11,21,lambda u,v:s.over(side,a+(b-a)*u,v),material,lambda x,y:(x*.05,y*.167),flip=side<0)
        for t in (t0,t1):
            track=[s.over(side,t,j/44,.0011) for j in range(45)]
            trim.tube(track,.0023,m['dark'])
        for direction in ('front','back'):
            def a(t):return side*(t if direction=='front' else pi-t)
            for lo,hi in ((.04,t0),(t1,pi*.5)):
                ts=[lo+(hi-lo)*k/50 for k in range(51)]
                trim.tube([s.at(a(t),s.top(a(t)),.0012) for t in ts],.0026,m['dark'])
        # Vertical shoulder tape runs over the actual crest, around each side
        # of the scooped neck. Its edges are sewn, with no luminous material.
        for front in (True,False):
            def angle(u):
                t=tlo+u*(thi-tlo)
                return side*(t if front else pi-t)
            def strip(u,v):
                a=angle(u);z=1.150+(s.top(a)-1.150)*v
                return s.at(a,z,.0028)
            for u in (.07,.93):
                _stitches(thread,[strip(u,j/80) for j in range(81)],m['thread'])
        for t in (tlo+.015,thi-.015):_stitches(thread,[s.over(side,t,j/50,.0029) for j in range(51)],m['thread'])
    for a,b in ((1.099,1.147),):
        for z in (a+.003,b-.003):_stitches(thread,[s.at(theta(i/240),z,.0028) for i in range(241)],m['thread'])
    trim.tube([s.at(theta(k/172),s.bottom(theta(k/172))+.005,.0014) for k in range(173)],.0034,m['dark'])
    _stitches(thread,[s.at(theta(k/220),s.bottom(theta(k/220))+.012,.0014) for k in range(221)],m['thread'])
    # A low bellows map pocket, plus a smaller upper tool slip. The fabric
    # projects at the middle and returns to the body at the stitched sides.
    for side,z0,height,ta,tb in ((1,.967,.112,.25,.94),(-1,1.176,.089,.24,.83)):
        def pa(u):return side*(ta+(tb-ta)*u)
        def pock(u,v):
            extension=.0019+.0090*(sin(pi*u)**.73)*(.30+.70*sin(v*pi/2))+.0023*sin(2*pi*u)*v
            return s.at(pa(u),z0+height*v,extension)
        accessories.grid(16,12,pock,m['orange'],lambda u,v:(u*.102,v*height))
        for u in (.025,.973):_stitches(thread,[pock(u,k/47) for k in range(48)],m['thread'],.0064)
        _stitches(thread,[pock(k/46,.055) for k in range(47)],m['thread'],.0064)
        def flap(u,v):
            z=z0+height+.014-v*(.030+.008*sin(pi*u))
            return s.at(pa(u),z,.006+.010*sin(pi*u)+.003*v)
        accessories.grid(17,5,flap,m['orange'],lambda u,v:(u*.102,v*.036))
        accessories.tube([flap(k/40,1.) for k in range(41)],.0015,m['dark'])
        _stitches(thread,[flap(k/45,.82) for k in range(46)],m['thread'],.0065)
    # Two narrow tapes and individually interleaved teeth. The centre is the
    # front of the chest (local -Y), and remains attached as the fitter bends.
    for side in (-1,1):
        def zband(u,v):
            ang=side*(.002+.096*u);z=.953+v*(s.top(ang)-.953)
            return s.at(ang,z,.0022)
        trim.grid(3,37,zband,m['dark'],lambda u,v:(u*.015,v*.34))
        track=[s.at(side*.080,.965+j*.325/70,.0028) for j in range(71)]
        _stitches(thread,track,m['thread'],.0071)
        for i in range(75):
            z=.959+i*.0044+(.0021 if side<0 else 0.)
            trim.ribbon([s.at(side*a,z+b,.00355) for a,b in ((.002,.0003),(.019,.0010),(.030,.0021))],.0020,m['alloy'])
    # Pull tab with a genuine open centre resting on the garment.
    def zippt(dx,z,off):
        a=asin(max(-.25,min(.25,dx/.133)));return s.at(a,z,.0047+off)
    for path in (((-.004,1.284),(-.006,1.274),(.002,1.268),(.006,1.279),(-.004,1.284)),
                 ((0.,1.274),(.008,1.267),(.014,1.246),(.008,1.243),(.0,1.263),(0.,1.274))):
        trim.tube([zippt(x,z,.0005) for x,z in path],.0019,m['alloy'],8)
    return cloth,trim,thread,accessories


def _collar(s):
    """A bound crew neck and shoulder yoke trace the base of the moving neck."""
    piece=Piece()
    base=_cloth('ribbed indigo crew neck',(.035,.054,.059),(.079,.105,.109),29.)
    def at(u,v,offset=0):
        a=tau*u
        low=1.458-.018*cos(a)
        high=1.490-.018*cos(a)
        z=low+(high-low)*v
        cy=-.030
        d=Vector((sin(a),-cos(a),0));o=Vector((0,cy,z))
        # A slightly flared knit collar fits around the base of the neck. The
        # wearer may turn his head independently of his raised shoulder.
        rx=.084-.015*v+.0015*sin(3*a)
        ry=.083-.015*v+.0020*cos(2*a)
        q=Vector((rx*sin(a),cy-ry*cos(a),z))
        closest,normal,idx,_=s.bvh.find_nearest(q)
        _,_,w=s.hit(closest+normal*.004,-normal,closest)
        n=Vector((sin(a),-cos(a),.22)).normalized()
        p=q
        if n.dot(d)<0:n=-n
        dist=.0032+.0008*sin(pi*v)+offset
        return p+n*dist,n,w
    piece.grid(116,20,at,base,lambda u,v:(u*.46,v*.065))
    upperedge=[at(i/155,1.,.00065) for i in range(156)]
    loweredge=[at(i/155,.17,.00025) for i in range(156)]
    piece.tube(upperedge,.00165,base,7)
    piece.tube(loweredge,.00085,base,6)
    return piece


def _helmet(m):
    hp=Piece();fittings=Piece();head=(('head',1.),)
    def point(x,y,z):return (Vector((x,y,z)),UP,head)
    # Brim is deepest at the forehead; the swept back rises clear of the collar.
    def rim(a):
        f=max(0,cos(a));z=1.641+.019*cos(a)
        return ((.110+.006*f)*sin(a),-.041-(.124+.043*f**3)*cos(a),z)
    def profile(a,j):
        front=cos(a);sx=sin(a)
        rx,ry,lon,z=_interpolate_hat(j)
        ridge=.0043*exp(-((abs(rx*sx)-.031)/.0095)**2)*max(0,sin(pi*j))**.47
        shore=(1.-j)**2
        x=rx*sx;y=-.041-(ry+.004*(1-j))*front-lon*front
        return point(x,y,1.644+z+.017*front*shore+ridge)
    hp.grid(96,35,lambda i,j:profile(tau*i,j),m['white'],lambda i,j:(i*.72,j*.18))
    # The rim is a return, not a paper-thin annulus.
    for part in range(3):
        def brim(i,j):
            a=i*tau;x,y,z=rim(a);base=profile(a,0)[0]
            outside=Vector((x,y,z))
            if part==0:p=base.lerp(outside,j)+UP*(.0015*sin(pi*j))
            elif part==1:p=outside-UP*.0050*j
            else:p=(outside-UP*.0050).lerp(base-UP*.0028,j)
            return p,UP,head
        hp.grid(98,4,brim,m['worn'] if part==2 else m['white'],lambda i,j:(i*.78,j*.035),flip=True)
    # Injection-moulded lateral slots, a shallow rib around their inset, and
    # attachment buttons below. Kept above the eyes and clear of the ear.
    for side in (-1,1):
        for j in range(3):
            tt=1.55+j*.163
            def vent(u,v):
                a=side*(tt+(u-.5)*.116)
                p,n,w=profile(a,.175+.028*v)
                n=Vector((sin(a),-cos(a),.17)).normalized()
                return p+n*.0007,n,w
            fittings.grid(7,2,vent,m['rubber'],lambda u,v:(u*.012,v*.004))
        track=[profile(side*(1.42+k*.66/31),.24+.006*sin(pi*k/31)) for k in range(32)]
        fittings.tube(track,.00145,m['white'],7)
        a=side*1.86
        sidepoint=profile(a,.013)[0]
        n=Vector((sin(a),-cos(a),0))
        fittings.tube([(sidepoint,n,head),(sidepoint+n*.008,n,head)],.0076,m['rubber'],14)
    # Narrow textile Y-straps, a dark nape band, and the small offset adjuster
    # give the helmet a readable underside when its wearer looks down.
    for side in (-1,1):
        path=[point(side*.101,-.070,1.648),point(side*.089,-.086,1.611),
              point(side*.083,-.088,1.577),point(side*.069,-.097,1.546),
              point(side*.048,-.109,1.519),point(side*.027,-.124,1.499),
              point(0,-.129,1.491)]
        def sided(p):
            return [(p0,Vector((side*.95,-.25,.08)).normalized(),w) for p0,n,w in p]
        fittings.ribbon(sided(path),.0092,m['dark'])
        back=[point(side*.095,.013,1.634),point(side*.087,-.010,1.603),point(side*.083,-.045,1.574),path[2]]
        fittings.ribbon(sided(back),.0081,m['dark'])
        if side>0:
            b=path[2][0];n=Vector((1,-.23,0)).normalized()
            loop=[(-.009,-.007),(.009,-.007),(.009,.007),(-.009,.007),(-.009,-.007)]
            pts=[(b+Vector((.006,y,z)),n,head) for y,z in loop]
            fittings.tube(pts,.00155,m['rubber'],7)
    back=[]
    for i in range(46):
        a=pi*.64+i*pi*.72/45
        p=Vector((.088*sin(a),-.047-.098*cos(a),1.628+.005*cos(2*a)))
        back.append((p,Vector((sin(a),-cos(a),0)),head))
    fittings.ribbon(back,.015,m['dark'])
    # A few shallow worn arcs catch a highlight at the bill. These do not sit
    # in front of the shell silhouette and carry no invented trade logo.
    r=Random(2713)
    for i in range(17):
        a=r.uniform(-.99,1.0);d=r.uniform(.015,.071);t=r.uniform(.018,.20)
        path=[profile(a+d*u,t+.004*sin(pi*u)) for u in (0.,.34,.68,1.)]
        fittings.tube(path,.00024,m['worn'],4)
    return hp,fittings


def _interpolate_hat(t):
    rows=((0.,.103,.116,0.,0.),(.063,.104,.118,0.,.012),(.17,.103,.115,0.,.032),
          (.31,.099,.110,0.,.054),(.49,.091,.100,.001,.080),(.66,.077,.084,.002,.103),
          (.81,.058,.066,.001,.119),(.925,.036,.041,.001,.129),(1.,.0003,.0003,0.,.134))
    for row,q in zip(rows,rows[1:]):
        if t<=q[0]:
            frac=(t-row[0])/(q[0]-row[0]);return tuple(a+(b-a)*frac for a,b in zip(row[1:],q[1:]))
    return rows[-1][1:]


def build(scene,body=None,armature=None):
    """Attach to the fitter created by worker_body.build, using its rest mesh and rig."""
    if bpy.data.collections.get(NAME):return bpy.data.collections[NAME]
    if body is None:body=bpy.data.objects['107F fitter | continuous HM08 body and gauntlets']
    if armature is None:armature=bpy.data.objects['107F fitter | articulated skeleton']
    if body.type!='MESH' or armature.type!='ARMATURE' or 'head' not in armature.data.bones:
        raise ValueError('A skinned HM08 fitter with its head bone is required')
    mat=_materials();col=bpy.data.collections.new(NAME);scene.collection.children.link(col)
    s=Skin(body)
    shell,bands,thread,acc=_vest(s,mat);collar=_collar(s);hard,hardware=_helmet(mat)
    for piece,label,thick in ((shell,'Tailored orange shell, curved armholes and shoulder joins',.0018),
            (bands,'Bound hems and interlocking centre zip',0),
            (collar,'Rib-knit navy collar and twin turned edges',.00065),
            (thread,'Individual topstitch on reflective tape and garment edges',0),
            (acc,'Curved bellows pocket and breast slip with flaps',.0008),
            (hard,'Moulded ivory hard hat, two raised ribs and returned bill',.0012),
            (hardware,'Helmet anchors, woven chin strap, nape band and vents',0)):
        piece.finish('107F fitter | '+label,col,body,armature,thick)
    col['Fit']='All vest pieces use barycentrically interpolated weights from the HM08 torso. Scale is in meters.'
    scene.frame_set(scene.frame_current)
    return col
