"""Construction detail tied to the current cycle, fit-up assembly and skinned worker.

Lotte E&C's Lee Byung Koo, MIDAS Square 2024, slide 7 documents main and
secondary hoists on a common tower. Doka documents the 20 m telescopic enclosure.
The hoist station, temporary fittings, garment patterns and surface wear are reconstructions.
"""
from math import cos, exp, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cinematic_details import _tube
from realism_construction import add_grain, gate, mapping, ramp, scanned_finish
from site_works import Parts
from tower import Mesh, hlevel, pt, radius, stage

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'site_craft'
NAME = 'Construction | climbing hoist, workwear and steel fabrication'
Z = Vector((0,0,1))


def paint(name, rgb, rough, metal):
    m = bpy.data.materials.new('Craft | '+name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*rgb,1)
    shader.inputs['Roughness'].default_value=rough
    shader.inputs['Metallic'].default_value=metal
    return m


def scanned_steel(name, low, high, metal=.60, tile=1.25, bump=.0007):
    material=paint(name,high,.54,metal)
    scanned_finish(material,'rusty_metal_04',tile,low,high,(.021,.39),(.38,.68),bump,.94)
    return material


def materials():
    return {
        'ochre':scanned_steel('scraped yellow gantry paint',(.238,.105,.018),(.63,.327,.035),.20,1.4),
        'steel':scanned_steel('exposed rolled angles',(.076,.077,.069),(.243,.240,.201)),
        'silver':scanned_steel('galvanized sheeting',(.237,.253,.249),(.474,.509,.486),.49,1.9),
        'deep':scanned_steel('scale in cut recesses',(.035,.039,.043),(.116,.112,.094),.70,.63),
        'rust':scanned_steel('iron oxide primer',(.151,.045,.023),(.354,.117,.055),.34,1.37),
        'weld':scanned_steel('cool rolled weld reinforcement',(.104,.094,.075),(.314,.280,.195),.71,.15,.00035),
        'chalk':paint('soapstone fit-up mark',(.600,.569,.379),.87,.03),
        'cloth':paint('knee panel slate',(.092,.112,.106),.88,.01),
        'pocket':paint('washed cargo pocket',(.106,.124,.115),.88,.01),
        'thread':paint('double-needle seam',(.175,.186,.162),.90,.01),
    }


def precast_surface():
    """Use a measured concrete finish over broad walls and slab edges."""
    images={}
    for ch in ('Diffuse','Rough','Displacement'):
        filename='precast_concrete_wall_'+ch+'.jpg'
        image=bpy.data.images.load(str(ASSETS/filename),check_existing=True)
        image.name='Construction scan | '+filename
        image.colorspace_settings.name='sRGB' if ch=='Diffuse' else 'Non-Color'
        image['Source']='Dimitrios Savva · https://polyhaven.com/a/precast_concrete_wall'
        image['Licence']='CC0 1.0 · https://polyhaven.com/license'
        image.pack()
        image.filepath='//assets/site_craft/'+filename
        images[ch]=image
    for name,low,high in [('fresh concrete',(.126,.124,.112),(.365,.354,.303)),
                          ('exposed slab edge',(.104,.104,.095),(.315,.306,.271))]:
        m=bpy.data.materials['Tower | '+name]
        tree=m.node_tree;shader=tree.nodes.get('Principled BSDF');vec=mapping(m,3.65)
        sockets={}
        for ch,image in images.items():
            n=tree.nodes.new('ShaderNodeTexImage');n.image=image;n.projection='BOX';n.projection_blend=.23
            tree.links.new(vec,n.inputs['Vector']);sockets[ch]=n.outputs[0]
        color=ramp(tree,sockets['Diffuse'],low,high,.06,.47)
        blend=tree.nodes.new('ShaderNodeMixRGB');blend.inputs[0].default_value=.62
        if shader.inputs['Base Color'].is_linked:
            tree.links.new(shader.inputs['Base Color'].links[0].from_socket,blend.inputs[1])
        else:blend.inputs[1].default_value=shader.inputs['Base Color'].default_value
        tree.links.new(color,blend.inputs[2]);tree.links.new(blend.outputs[0],shader.inputs['Base Color'])
        rr=tree.nodes.new('ShaderNodeMapRange');rr.inputs['To Min'].default_value=.53;rr.inputs['To Max'].default_value=.93
        tree.links.new(sockets['Rough'],rr.inputs['Value']);tree.links.new(rr.outputs[0],shader.inputs['Roughness'])
        add_grain(tree,shader,sockets['Displacement'],.006,.44)


def hoist(collection,m):
    """Segmented transport mast. Its landing bridge changes length with the tapered floor plate."""
    # Fixed site location, outside the early lower façade; later levels receive
    # a second temporary stage set inboard, as visible in the contractor's photograph.
    theta_index=62
    for low,high,ix in ((1,49,theta_index),(50,101,theta_index-2)):
        low_z=hlevel(low-1)
        axis=Vector(pt(low_z,ix,2.1));axis.z=0
        out=axis.normalized();lat=Vector((-out.y,out.x,0))
        mast_center=axis+out*(1.15 if low==1 else .50)
        def p(u,v,z):
            return mast_center+lat*u+out*v+Z*z
        for lvl in range(low,high+1,2):
            za=hlevel(lvl-1);zb=hlevel(min(high,lvl+1))
            parts=Parts()
            for x in (-.58,.58):
                for y in (-.58,.58):
                    parts.rod(p(x,y,za),p(x,y,zb),.052,m['ochre'],6)
            n=max(3,round((zb-za)/1.55))
            for j in range(n):
                z=za+(zb-za)*j/n;z1=za+(zb-za)*(j+1)/n
                for x0,y0,x1,y1 in ((-.58,-.58,.58,-.58),(.58,-.58,.58,.58),(.58,.58,-.58,.58),(-.58,.58,-.58,-.58)):
                    parts.rod(p(x0,y0,z),p(x1,y1,z),.030,m['steel'],5)
                    a,b=(p(x0,y0,z),p(x1,y1,z1)) if j%2 else (p(x1,y1,z),p(x0,y0,z1))
                    parts.rod(a,b,.039,m['ochre'],6)
            # A properly triangulated bridge between the stationary tower and
            # this floor, with the landing gate and guardrails protruding over the slab.
            floor_z=hlevel(lvl)
            slab=Vector(pt(floor_z,ix,-.45));inset=(slab-mast_center).dot(out)
            for x in (-1.74,-.70):
                parts.rod(p(x,.11,floor_z),p(x,inset,floor_z),.105,m['deep'],6)
                parts.rod(p(x,.11,floor_z+.98),p(x,inset,floor_z+.98),.043,m['ochre'],6)
                parts.rod(p(x,.11,floor_z+.55),p(x,inset,floor_z+.55),.040,m['ochre'],5)
                for u in (0,.5,1):parts.rod(p(x,inset*u,floor_z),p(x,inset*u,floor_z+1.04),.041,m['ochre'],5)
            parts.add([p(x,v,floor_z+.065) for x,v in [(-1.74,.12),(-.70,.12),(-.70,inset),(-1.74,inset)]],[(0,1,2,3)],m['silver'])
            if lvl%4 in (1,2):
                for x in (-.53,.53):
                    anchor=Vector(pt(zb-.4,ix,0))+lat*x
                    parts.rod(p(x,-.53,zb-1.75),anchor,.102,m['steel'],7)
            ob=parts.obj('Common tower | anchored mast and landing L%03d'%lvl,collection)
            gate(ob,max(201,stage(za+1)),570)
        # Twin rack-driven cages rise to the active work front and pause at landings.
        for k,sx in enumerate((-2.11,2.11)):
            cab=Parts();sy=.10
            def c(x,y,z):return lat*(x+sx)+out*(y+sy)+Z*z
            for zz in (.05,2.48):
                cab.add([c(x,y,zz) for x,y in [(-1.37,-.88),(1.37,-.88),(1.37,.88),(-1.37,.88)]],[(0,1,2,3)],m['ochre'])
            for sign in (-1,1):
                for y in (-.88,.88):
                    cab.rod(c(sign*1.37,y,.02),c(sign*1.37,y,2.55),.074,m['ochre'],5)
                    cab.rod(c(-1.37,y,.12),c(1.37,y,.12),.092,m['ochre'],6)
                    cab.rod(c(-1.37,y,.68),c(1.37,y,.68),.068,m['deep'],5)
                    cab.rod(c(-1.37,y,2.47),c(1.37,y,2.47),.082,m['ochre'],5)
            for j in range(12):
                xx=-1.31+j*.235
                for yy in (-.88,.88):cab.rod(c(xx,yy,.64),c(xx,yy,2.45),.021,m['steel'],5)
            for oy in (-.88,.88):
                cab.add([c(x,oy,z) for x,z in [(-1.36,.11),(1.36,.11),(1.36,.72),(-1.36,.72)]],[(0,1,2,3)],m['rust'])
            cab= cab.obj('Common tower | rack lift cage %d-%d'%(low,k),collection)
            for lvl in range(low,high+1,4):
                z=hlevel(lvl)-3.0-(2.0 if k else 0)
                f=stage(hlevel(lvl))
                for frame,travel in ((f,0),(f+2,0),(f+5,2.4 if k else 3.4)):
                    cab.location=mast_center+Z*max(low_z+.15,z+travel);cab.keyframe_insert('location',frame=frame)
            gate(cab,max(201,stage(low_z)+4),570)


def screens(m):
    # Alter the actual animated screen faces. No coplanar second envelope.
    for ob in bpy.data.objects:
        if not ob.name.startswith('Perimeter work enclosure | lift L'):continue
        lvl=int(ob.name.rsplit('L',1)[1]);z=hlevel(lvl)
        if z<305:continue
        mesh=ob.data;mesh.materials.append(m['silver']);slot=len(mesh.materials)-1
        for p in mesh.polygons:
            orig=mesh.materials[p.material_index].name
            if 'coated perforated screen' in orig and p.center.z<z-8.3:
                p.material_index=slot


def crown(collection,m):
    A=Vector(pt(520.6,56,-1));normal=Vector((A.x,A.y,0)).normalized();right=Vector((-normal.y,normal.x,0))
    def at(x,y,z):return A+x*right+y*normal+z*Z
    node=bpy.data.objects['Crown connection | gussets, witness welds, four guides']
    incoming=bpy.data.objects['Diagrid splice | incoming upper steelwork']
    for ob in (node,incoming):
        for slot in ob.material_slots:
            if slot.material.name=='Tower | primer':slot.material=m['rust']
            elif slot.material.name=='Tower | flange':slot.material=m['weld']
    for key,lo,hi,bump in (
        ('primer worn at the cut',(.084,.028,.021),(.314,.107,.044),.0009),
        ('sheltered mill scale inside the bore',(.026,.030,.028),(.123,.119,.085),.00072),
        ('machined bevel and scored end grain',(.154,.162,.151),(.494,.486,.420),.00019)):
        mat=bpy.data.materials['Tower | '+key]
        amount=.26 if key.startswith('machined') else .82
        scanned_finish(mat,'rusty_metal_04',.64,lo,hi,(.021,.39),(.32,.62),bump,amount)
    grain=Mesh();fixture=Parts()
    # Circumferential tool feed lines on the dressed face are concentric with the bore.
    rng=Random(5206)
    for side in (-1,1):
        foot=at(side*.16,-.06,0);mouth=at(side*1.18,-.27,2.3)
        axis=(mouth-foot).normalized();first=axis.orthogonal().normalized();second=axis.cross(first)
        def wall(angle,axial,r):
            return mouth+axis*axial+r*(first*cos(angle)+second*sin(angle))
        for ring_no in (0,1,3,5,8,10):
            r=.265+.0027*ring_no
            for start,stop in ((.12,2.38),(2.62,5.95)):
                verts=[]
                for k in range(139):
                    theta=start+(stop-start)*k/138
                    for dr in (-.00020,.00020):verts.append(wall(theta,.00201,r+dr))
                grain.group(verts,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(138)],m['weld'],True)
        # Heat-darkened shoulder adjoining the bevel, with a bright dressed edge.
        for k in range(190):
            lo=tau*k/190;hi=tau*(k+1)/190
            depth=.0145+.0031*sin(13*lo)+.0028*cos(27*lo)
            tip=.0056+.0018*sin(17*lo+.7)
            verts=[wall(lo,-depth,.3120),wall(hi,-depth,.3120),wall(hi,-tip,.3121),wall(lo,-tip,.3121)]
            grain.face(verts,m['deep'])
        # Short witness lines and a doubled circumferential check mark are used
        # for fit-up. The part number is omitted because no original number survives.
        for i in range(12):
            theta=.18+i*tau/12+.028*rng.uniform(-1,1)
            for shift in (0,.009) if i in (2,6,9) else (0,):
                p=[wall(theta+shift+.003*sin(j*.8),-.170+j*.024,.3118) for j in range(5)]
                _tube(grain,p,.0019 if i%3 else .0025,m['chalk'],6,True)
        for i in range(7):
            theta=i*.896+.25
            for j in range(7):
                ang=theta+j*.020
                p=[wall(ang,-.060+.005*sin(j),.3119),wall(ang+.008,-.062+.003*cos(j),.3121)]
                _tube(grain,p,.00062,m['deep'],5,True)
        # The root pass has a shallow heat-tinted track and a fillet with a
        # physical, scalloped crown. One connected ring avoids thousands of spheres.
        for axial in (-.265,-1.185):
            rows=[];width=.012
            for k in range(321):
                angle=tau*k/320;beat=(.50+.50*sin(angle*104+.38*sin(angle*5)))**1.5
                across=[]
                for off,raise_by in ((-width,0),(-.007,.002),(-.002,.0065+.0022*beat),(.004,.005+.0029*beat),(.010,.001),(.016,0)):
                    across.append(wall(angle,axial+off+.0017*beat,.3103+raise_by))
                rows.extend(across)
            grain.group(rows,[(j*6+i,j*6+i+1,(j+1)*6+i+1,(j+1)*6+i)
                              for j in range(320) for i in range(5)],m['weld'],True)
        # Two gussets meet the plate: model the fillet and toe, plus dressed
        # ends and washers under the fixture fasteners.
        for y in (-.36,.32):
            a,b=at(side*.22,y,.022),at(side*1.01,y,.022)
            _tube(grain,[a.lerp(b,j/40)+Z*(.0007*sin(j*2.2)) for j in range(41)],.010,m['weld'],8)
        for sy in (-1,1):
            o=at(side*.88,sy*.55,.020)
            fixture.rod(o,o+Z*.012,.098,m['deep'],28)
            fixture.rod(o+Z*.013,o+Z*.021,.087,m['silver'],28)
    g=grain.object(collection,'Splice | feathered bevel, two fillet passes and fit-up marks')
    h=fixture.obj('Fit-up bench | hardened washers and weld toes',collection)
    # Original 571–690 and the cut-to-crown insert use the same rig in different construction snapshots.
    for ob in (g,h):
        for f,hide in [(1,True),(570,True),(571,False),(690,False),(691,True),(1320,True),(1321,False),(1488,False),(1489,True)]:
            for k in ('hide_render','hide_viewport'):
                setattr(ob,k,hide);ob.keyframe_insert(k,frame=f)


def stockyard(collection,m):
    """Actual conduit stock, collar joints and drain outlets on the inside wall."""
    q=Parts()
    bore=m['deep'];metal=m['silver'];oxide=m['rust'];rng=Random(1171)
    # Stacked steel casing kept on timber chocks. Leave both ends genuinely hollow.
    for i in range(9):
        row=0 if i<5 else 1;col=i if row==0 else i-5
        x=49.0+col*.94+row*.46;y=-17.0+rng.uniform(-.22,.22);z=.49+row*.79;r=.446
        rings=[];n=22
        for yy,rr in [(y-5.9,r),(y+5.9,r),(y+5.9,r-.028),(y-5.9,r-.028)]:
            rings.extend((x+rr*cos(tau*k/n),yy,z+rr*sin(tau*k/n)) for k in range(n))
        for j,material in enumerate((oxide,metal,bore,metal)):
            q.add(rings,[(j*n+k,j*n+(k+1)%n,((j+1)%4)*n+(k+1)%n,((j+1)%4)*n+k) for k in range(n)],material,True)
    # Staining follows outward-facing shoring; geometry is irregularly divided
    # vertically to give the damp streaks a narrow toe.
    drips=paint('wet streaks below the drainage outlets',(.084,.071,.047),.37,.01)
    for side in (-1,1):
        for axis in (0,1):
            def wall(x,z,off):
                return (x,side*(43.48-off),z) if axis==0 else (side*(43.48-off),x,z)
            for j in range(15):
                x=-39.1+j*5.59+rng.uniform(-.57,.57)
                for z in (-5.77,-10.68):
                    zz=z+.31*rng.uniform(-1,1);L=rng.uniform(.75,2.78)
                    a,b=wall(x,zz,.03),wall(x,zz-.07,.33)
                    q.rod(a,b,.10,metal,12)
                    norm=(Vector(b)-Vector(a)).normalized()
                    q.rod(b,Vector(b)+norm*.0015,.072,bore,14)
                    rows=[]
                    for k in range(6):
                        t=k/5;wd=(.38*(1-t)**1.4+.022)*(1+.12*sin(j+t*8));dx=.065*sin(j+t*5)
                        rows.extend((wall(x+dx-wd,zz-.10-L*t,.008),wall(x+dx+wd,zz-.10-L*t,.008)))
                    q.add(rows,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(5)],drips)
    obj=q.obj('Excavation | hollow shaft stock and weeping timber-side drains',collection);gate(obj,1,102)
    # Fresh lagging repairs occur in selected bays only rather than obscuring
    # the photographic soil on every bay of the excavated wall.
    timber1=scanned_steel('iron-stained damp timber grain',(.076,.051,.036),(.256,.179,.097),.01,2.8)
    timber2=paint('dark end grain of temporary lagging',(.103,.075,.043),.89,0)
    pack=bpy.data.images.get('weathered_planks_diff_2k.jpg')
    if not pack:
        pack=next((d for d in bpy.data.images if 'weathered_planks' in d.name.lower() and 'diff' in d.name.lower()),None)
    if pack:
        t=timber1.node_tree;b=t.nodes.get('Principled BSDF');vec=mapping(timber1,3.7)
        src=t.nodes.new('ShaderNodeTexImage');src.image=pack;src.projection='BOX';src.projection_blend=.08
        t.links.new(vec,src.inputs['Vector']);t.links.new(ramp(t,src.outputs[0],(.041,.034,.024),(.266,.180,.093),.04,.39),b.inputs['Base Color'])
    q=Parts()
    for side,axis,bays in ((1,0,(1,2,7,8,13)),(1,1,(3,8,9,13)),(-1,0,(2,5,6,11)),(-1,1,(2,6,7,11))):
        for i in bays:
            x=-41+i*5.1;start=rng.choice((-2.9,-7.9,-12.9))
            for j in range(rng.randrange(5,10)):
                h=start-j*.27;offset=rng.uniform(-.015,.015);width=rng.uniform(.239,.258)
                if axis==0:q.box((x+2.54,side*(43.37+offset),h),(4.94,.19,width),timber1 if j%6 else timber2)
                else:q.box((side*(43.37+offset),x+2.54,h),(.19,4.94,width),timber1 if j%6 else timber2)
    obj=q.obj('Excavation | timber lagging repairs between soldier piles',collection);gate(obj,1,102)


def clothing(collection,m):
    from worker_wardrobe import Piece, Skin
    body=bpy.data.objects['107F fitter | continuous HM08 body and gauntlets']
    arm=bpy.data.objects['107F fitter | articulated skeleton']
    for label in ('cloth','pocket'):
        col=(.151,.163,.146) if label=='cloth' else (.131,.150,.141)
        scanned_finish(m[label],'denim_fabric_03',.167,(.055,.065,.060),col,(.032,.122),(.70,.93),.00065,.92)
    for name,low,high,scale in (
        ('sand knit glove backs',(.205,.168,.102),(.596,.522,.375),.083),
        ('weathered nitrile palm',(.110,.039,.020),(.319,.099,.052),.058)):
        mat=bpy.data.materials['107F fitter | '+name]
        scanned_finish(mat,'denim_fabric_03',scale,low,high,(.026,.130),(.63,.89),.00044,.81)
    skin=Skin(body);cloth=Piece()
    for label,sign in [('L',1),('R',-1)]:
        tris=[]
        for t in skin.me.loop_triangles:
            ids=tuple(t.vertices);p=sum((skin.coords[i] for i in ids),Vector())/3
            if .17<p.z<.93 and p.x*sign>.012:tris.append(ids)
        skin.tris=tris;skin.bvh=BVHTree.FromPolygons(skin.coords,tris,all_triangles=True)
        def surf(a,z,extra):
            cx=sign*(.120+.079*max(0,.88-z));cy=-.008
            r=Vector((sin(a),-cos(a),0));start=Vector((cx,cy,z))
            pos,n,w=skin.hit(start,r,start+r*.088)
            if n.dot(r)<0:n=-n
            return pos+n*extra,n,w
        # A bent knee sees heavier abrasion along its front and around the
        # double needle seam. The lower corner curves as the knee flexes.
        def knee(u,v):
            aa=-.98+1.96*u
            zz=.303+.266*v+.022*(1-(2*u-1)**2)*(1-v)
            return surf(aa,zz,.0044+.0019*sin(6.5*u+4.3*v)**2)
        cloth.grid(18,21,knee,m['cloth'],uv=lambda u,v:(u*.15,v*.26))
        for v in (.025,.965):
            cloth.ribbon([knee(j/24,v) for j in range(25)],.0025,m['thread'])
        # Pleated outer-thigh cargo pocket, flap and line of actual topstitching.
        def pocket(u,v):
            a=sign*(.98+1.34*u);z=.575+.18*v+.005*cos(pi*u)
            fullness=.014+.006*sin(pi*u)*sin(pi*v)-.005*exp(-((u-.49)/.045)**2)
            return surf(a,z,fullness)
        cloth.grid(18,12,pocket,m['pocket'],uv=lambda u,v:(u*.15,v*.18))
        def flap(u,v):
            a=sign*(.958+1.39*u);z=.734+.057*v-.012*sin(pi*u)*(1-v)
            return surf(a,z,.020+.0045*(1-v))
        cloth.grid(15,5,flap,m['cloth'],uv=lambda u,v:(u*.14,v*.06))
        cloth.ribbon([flap(j/18,.048) for j in range(19)],.0020,m['thread'])
        for u in (.03,.97):
            cloth.ribbon([pocket(u,j/18) for j in range(19)],.0019,m['thread'])
        for a in (sign*1.67,sign*1.70):
            edge=[surf(a,.192+.382*j/38,.007) for j in range(39)]
            cloth.ribbon(edge,.0015,m['thread'])
    obj=cloth.finish('Workwear | articulated reinforced knees, stitched side seams and cargo pockets',collection,body,arm,.0009)
    gate(obj,481,570)


def tie_surface(collection,m):
    # Bright rolling marks and intermittent mill scale register on the two
    # opposing shoulders of the longitudinal rib rather than floating over the wire.
    rng=Random(4421);decal=Mesh()
    dark=scanned_steel('rolled rebar maker mark',(.090,.067,.047),(.263,.195,.125),.65,.31,.00023)
    C=Vector((-18.,-20.,-11.125))
    for j in (-1,0,1):
        for k in range(7):
            x=-.83+k*.239;y=.39*j
            # A raised transverse combination of dots and short strokes is an
            # unbranded rolled mill identifier in the gap between deformations.
            for i in range(3+(k%3)):
                dx=.014*(i%2);dy=.008*(i//2)
                a=C+Vector((x+dx,y+dy,.0256))
                b=a+Vector((.0024,rng.uniform(.002,.0054),-.0018))
                decal.bar(a,b,.00125,dark,8)
    ob=decal.object(collection,'Foundation | interrupted rolled marks on top reinforcing bars');gate(ob,1153,1320)
    mat=bpy.data.materials['Tower | annealed tie wire']
    scanned_finish(mat,'rusty_metal_04',.19,(.086,.069,.050),(.375,.329,.254),(.020,.392),(.32,.65),.00021,.77)


def floor_protection(collection,m):
    """Reversible perimeter works on the two freshly struck floors, before the high enclosure."""
    for lvl in range(4,78,2):
        z=hlevel(lvl)
        start=max(201,stage(z));end=min(480,stage(hlevel(lvl+9)))
        mesh=Mesh();rng=Random(2060+lvl)
        for j in range(0,112,2):
            # Offset from the slab edge and leave the hoist gate opening clear.
            if j in (60,62):continue
            a=Vector(pt(z,j,-.43));b=Vector(pt(z,j+2,-.43))
            mesh.bar(a+Z*.62,b+Z*.62,.035,m['ochre'],5)
            mesh.bar(a+Z*1.18,b+Z*1.18,.042,m['ochre'],6)
            mesh.bar(a,a+Z*1.28,.049,m['steel'],6)
            if (j//2+lvl//2)%9<7:
                mesh.face((a+Z*.035,b+Z*.035,b+Z*.205,a+Z*.205),m['rust'] if (lvl+j)%11==0 else m['ochre'])
        # A small number of screen and deck trouble lights are restricted to occupied
        # work sections. Fabrication materials lie well inside the pedestrian guard.
        for n in range(5):
            side=(n+lvl//2)%4
            base=Vector(pt(z,16+side*28,-2.3))
            t=Vector((-base.y,base.x,0)).normalized();rad=Vector((base.x,base.y,0)).normalized()
            for q in range(3+(n%3)):
                pos=base+rad*(-.32*q)+Z*(.10 if q<3 else .24)
                half=rng.uniform(1.5,2.85)
                mesh.bar(pos-t*half,pos+t*half,.096,m['steel'],8)
        ob=mesh.object(collection,'Deck cycle | temporary edge rails, toe boards and landed bundles L%03d'%lvl)
        gate(ob,start,end)


def bench_and_placement(collection,m):
    from cinematic_pour import outlet, ORIGIN
    deck=bpy.data.objects['Deck datum | above the 107th floor']
    # A used inspection bench includes workholding, a short steel rule and a
    # few spent match-mark strokes outside the path of the moving wrist.
    q=Parts();rng=Random(613)
    for x in (-2.639,-2.584):
        q.box((x,1.174,.892),(.027,.089,.013),m['deep'])
        q.rod((x,1.157,.899),(x,1.157,.913),.011,m['weld'],6)
    q.box((-2.492,.906,.8866),(.171,.020,.0017),m['silver'])
    for j in range(31):
        x=-2.573+j*.005
        q.box((x,.898+.0016*(j%5==0),.88755),(.0005,.0036+.0028*(j%5==0),.0002),m['deep'])
    for j in range(41):
        cx=rng.uniform(-2.65,-2.371);cy=rng.uniform(1.02,1.198)
        if abs(cx+2.54)<.07 and abs(cy-1.14)<.07:continue
        dx=rng.uniform(.014,.051);dy=rng.uniform(-.009,.009)
        q.rod((cx,cy,.88435),(cx+dx,cy+dy,.8845),rng.uniform(.00025,.00055),m['silver'],4)
    ob=q.obj('Inspection bench | steel rule, clamping toes, rubbed witness and scribe marks',collection,deck)
    gate(ob,481,570)
    # Uneven paste splashes left on the top half of transverse steel as the
    # hose advances. Flattened spots wrap the cylinder profile and thicken the edges.
    paste=bpy.data.materials['Placement | wet cement paste']
    for group in range(4):
        pat=Mesh()
        for j in range(34):
            row=rng.choice((-2,-1,0,1,2))
            dx=rng.uniform(-.6,.91);dy=.05+row*.39
            if dx*dx+dy*dy<(.29+group*.04)**2:continue
            length=rng.uniform(.002,.016);width=rng.uniform(.0018,.0085)
            a=rng.uniform(-.97,.93);o=Vector(ORIGIN)+Vector((dx,dy,0))
            base=.025
            verts=[]
            for k in range(9):
                angle=tau*k/9
                lateral=a+(width/.026)*sin(angle)*rng.uniform(.8,1.15)
                verts.append(o+Vector((length*cos(angle),.0259*sin(lateral),base+.0264*cos(lateral))))
            pat.face(verts,paste,True)
        ob=pat.object(collection,'Placement | cement spatters transferred onto bar crowns %02d'%group)
        gate(ob,113+group*16,200)
    # Model an over-centre ferrule latch on the moving hose, with the locking
    # pivot pin, flank ears and retaining cable, adjacent to the existing ferrule.
    q=Parts();r=.114
    q.box((0,-r,-.009),(.063,.024,.077),m['steel'])
    for x in (-.031,.031):
        q.box((x,-r-.021,-.003),(.009,.031,.055),m['weld'])
    q.rod((-.042,-r-.030,.014),(.042,-r-.030,.014),.0065,m['silver'],12)
    q.rod((-.018,-r-.031,.010),(-.008,-r-.057,-.061),.0073,m['steel'],10)
    q.rod((.018,-r-.031,.010),(.008,-r-.057,-.061),.0073,m['steel'],10)
    q.rod((-.008,-r-.057,-.061),(.008,-r-.057,-.061),.008,m['silver'],12)
    clasp=q.obj('Delivery line | over-centre lever and ferrule locking pin',collection)
    for f in list(range(103,200,3))+[200]:
        x,y,z=outlet(f);h=.392;t=(f-103)/24.
        clasp.location=Vector(ORIGIN)+Vector((x-.20*h+.047*h*h+.017*sin(3*h+t*.68)*h,y-.10*h+.023*h*h,z+h))
        clasp.keyframe_insert('location',frame=f)
    gate(clasp,103,200)


def equipment_and_paste(collection,m):
    """Crusher-side skips on the apron; fine dragged aggregate on the footprint of the pour."""
    q=Parts();rub=m['deep'];painted=scanned_steel('worn olive skip enamel',(.067,.078,.033),(.239,.264,.084),.28,1.42)
    chips=scanned_steel('mixed concrete arisings',(.130,.129,.107),(.395,.360,.283),.01,.58,.0043)
    rng=Random(950)
    for j,(cx,cy) in enumerate(((-59.8,-14.1),(-59.7,-20.42))):
        low=[(-2.14,-1.12),(2.14,-1.12),(2.14,1.12),(-2.14,1.12)]
        lip=[(-2.60,-1.38),(2.60,-1.38),(2.60,1.38),(-2.60,1.38)]
        p=lambda x,y,z:Vector((cx+x,cy+y,z))
        floorz=.18;top=2.13;verts=[p(x,y,floorz) for x,y in low]+[p(x,y,top) for x,y in lip]
        q.add(verts,[(0,1,2,3),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],painted)
        for idx in range(4):
            q.rod(verts[4+idx],verts[4+(idx+1)%4],.088,painted,6)
            q.rod(verts[idx],verts[4+idx],.067,rub,5)
        for y in (-1,1):
            for x in (-1.79,-.68,.55,1.68):
                q.rod(p(x,y*1.12,.25),p(x,y*1.38,2.06),.064,painted,5)
        for n in range(35 if j==0 else 21):
            x=rng.uniform(-2.09,2.09);y=rng.uniform(-.97,.97)
            z=(1.53 if j==0 else .8)+rng.uniform(-.14,.18)
            r=rng.uniform(.15,.45)
            corners=[p(x+r*cos(k*tau/5),y+r*.80*sin(k*tau/5),z+rng.uniform(-.09,.08)) for k in range(5)]
            corners.extend([v+Z*rng.uniform(.12,.30) for v in corners])
            q.add(corners,[tuple(range(5,10))]+[(k,(k+1)%5,(k+1)%5+5,k+5) for k in range(5)],chips)
    ob=q.obj('Working apron | reinforced spoil skips and concrete arisings',collection);gate(ob,1,102)

    import numpy as np
    stream=bpy.data.objects['Pumped concrete | moving free-fall with granular broken surface']
    for key in stream.data.shape_keys.key_blocks:
        frame=int(key.name.rsplit(' ',1)[-1]) if key.name.rsplit(' ',1)[-1].isdigit() else 103
        t=(frame-103)/24.
        a=np.empty((len(key.data),3),dtype=np.float32);key.data.foreach_get('co',a.ravel())
        rings=a.reshape(-1,55,3);centre=rings[:,:,:2].mean(axis=1,keepdims=True)
        radial=rings[:,:,:2]-centre;angle=np.arctan2(radial[:,:,1],radial[:,:,0])
        u=np.linspace(0,1,len(rings))[:,None]
        # Flowing slugs of aggregate make short, non-repeating lobes. The mouth
        # size remains unchanged, the free stream breaks up as it descends.
        uneven=(.074*np.sin(39*u-10.0*t+5*angle+.55*np.cos(angle*3))
                +.049*np.cos(64*u-13.6*t-3*angle+.4*np.sin(4*angle)))
        rings[:,:,:2]+=radial*(uneven*(.17+.83*u))[:,:,None]
        key.data.foreach_set('co',a.ravel())
    for name,rough in [('Placement | wet cement paste',.43),('Placement | falling cement and sand',.47)]:
        mat=bpy.data.materials[name];tree=mat.node_tree;shader=tree.nodes.get('Principled BSDF')
        coord=mapping(mat,.013)
        noise=tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.8;noise.inputs['Detail'].default_value=3.3
        tree.links.new(coord,noise.inputs['Vector']);add_grain(tree,shader,noise.outputs['Fac'],.0016,.43)
        if shader.inputs['Roughness'].is_linked:
            rr=shader.inputs['Roughness'].links[0].from_socket;mix=tree.nodes.new('ShaderNodeMixRGB')
            mix.inputs[0].default_value=.21;mix.inputs[2].default_value=(rough,rough,rough,1)
            tree.links.new(rr,mix.inputs[1]);tree.links.new(mix.outputs[0],shader.inputs['Roughness'])


def apply(scene):
    if bpy.data.collections.get(NAME):return
    previous=scene.frame_current
    col=bpy.data.collections.new(NAME);scene.collection.children.link(col)
    m=materials()
    precast_surface();screens(m);hoist(col,m);floor_protection(col,m);bench_and_placement(col,m);stockyard(col,m);crown(col,m);clothing(col,m);tie_surface(col,m);equipment_and_paste(col,m)
    scene.frame_set(previous)
