"""Moving camera and erection crew on the +434.6 m work deck."""
import gzip
import json
from math import atan2, cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

from photography import lens
from tower import Mesh, hlevel, local_xy, mat, pt, radius, skin_time, stage


def rings(mesh, rows, material, steps=32, folds=0.0):
    vertices = []
    for j, (x,y,z,rx,ry) in enumerate(rows):
        for i in range(steps):
            a = tau*i/steps
            ripple = 1.0 + folds*(.6*sin(7*a+.48*j)+.4*cos(3*a-.73*j))
            vertices.append((x+rx*ripple*cos(a), y+ry*ripple*sin(a), z))
    faces = [(j*steps+i, j*steps+(i+1)%steps, (j+1)*steps+(i+1)%steps, (j+1)*steps+i)
             for j in range(len(rows)-1) for i in range(steps)]
    faces.extend((tuple(reversed(range(steps))),tuple(range(len(vertices)-steps,len(vertices)))))
    mesh.group(vertices,faces,material,True)


def limb(mesh, positions, radii, material, folds=.045):
    centers = [Vector(p) for p in positions]
    vertices = []
    n = 20
    for j,(v,r) in enumerate(zip(centers,radii)):
        axis = (centers[min(len(centers)-1,j+1)]-centers[max(0,j-1)]).normalized()
        ref = Vector((1,0,0)) if abs(axis.x)<.90 else Vector((0,1,0))
        u = (ref-axis*ref.dot(axis)).normalized()
        w = axis.cross(u)
        for i in range(n):
            a=tau*i/n
            rr=r*(1+folds*(sin(3*a+j*.64)+.45*cos(7*a-j*.77)))
            vertices.append(v+rr*(u*cos(a)+w*sin(a)))
    mesh.group(vertices,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
                         for j in range(len(centers)-1) for i in range(n)],material,True)


def equipment_materials():
    steel=bpy.data.materials['Tower | rolled steel']
    return dict(steel=steel, oxide=bpy.data.materials['Tower | primer'], 
                bright=bpy.data.materials['Tower | flange'], rail=bpy.data.materials['Tower | safety yellow'],
                jacket=mat('faded navy duck canvas',(.064,.12,.14),.90,0,(.025,.043,.055),85,.0008),
                trousers=mat('charcoal drill',(.066,.080,.09),.90,0,(.024,.03,.032),72,.001),
                vest=mat('woven amber hi-vis',(.84,.28,.026),.78,0,(.42,.105,.01),110,.0007),
                stripe=mat('weathered reflective webbing',(.65,.72,.66),.37,.34),
                shoe=mat('oil-darkened work leather',(.071,.046,.03),.64,.08,(.029,.023,.019),70,.0015),
                sole=mat('ribbed boot soles',(.028,.031,.03),.90,0),
                yellow=mat('ochre helmet shell',(.98,.52,.052),.32,.07),
                white=mat('ivory helmet shell',(.82,.85,.77),.35,.07),
                skin=mat('crew skin',(.44,.235,.148),.62,0),
                lip=mat('crew lip',(.32,.135,.089),.63,0),
                iris=mat('hair and lashes',(.022,.019,.016),.79,0),
                glove=mat('suede and knit gloves',(.30,.215,.124),.89,0,(.15,.13,.097),92,.0007),
                rope=mat('braided textile web',(.149,.182,.151),.86,0,(.061,.073,.064),122,.001),
                ink=mat('deck marking paint',(.70,.67,.43),.74,.05),
                ply=mat('timber infill board',(.32,.19,.086),.75,.04,(.14,.091,.043),4,.003))


def piece(mesh, name, collection, parent, start=481, end=571):
    ob=mesh.object(collection,name,start,end)
    ob.parent=parent
    return ob


def fitted_vest(mesh, m):
    profile=[(.991,.185,.144,.005),(1.03,.182,.139,.008),(1.13,.177,.146,.012),
             (1.18,.186,.149,.015),(1.213,.190,.154,.014),(1.28,.207,.161,.017),
             (1.34,.221,.159,.018),(1.39,.232,.154,.020),(1.45,.226,.153,.025),
             (1.481,.168,.122,.029)]
    def surface(z,a,extra=0):
        j=next((i for i in range(len(profile)-1) if z<=profile[i+1][0]),len(profile)-2)
        p,q=profile[j:j+2]
        t=(z-p[0])/(q[0]-p[0])
        rx,ry,cy=(p[k]*(1-t)+q[k]*t for k in (1,2,3))
        fold=.0027*sin(7*a+5*(z-1))+.0016*cos(11*a-4*z)+extra
        return ((rx+fold)*cos(a),cy+(ry+fold)*sin(a),z+.004*sin(3*a+.3))
    for i in range(64):
        a,b=tau*i/64,tau*(i+1)/64;mid=(a+b)*.5
        if sin(mid)>.997:continue
        for (lo,*_),(hi,*_) in zip(profile,profile[1:]):
            if lo>=1.34 and abs(cos(mid))>(.93 if lo<1.39 else .81):continue
            if lo>=1.45 and abs(cos(mid))<.34:continue
            tape=(abs((hi+lo)/2-1.197)<.017 or (lo>=1.213 and .41<abs(cos(mid))<.60))
            cloth=m['stripe'] if tape else m['vest']
            mesh.face([surface(lo,a),surface(lo,b),surface(hi,b),surface(hi,a)],cloth,True)
    for lo,hi in ((1.017,1.026),(1.269,1.278)):
        for i in range(64):
            a,b=tau*i/64,tau*(i+1)/64
            if sin((a+b)/2)<.994:
                mesh.face([surface(lo,a,.0015),surface(lo,b,.0015),surface(hi,b,.0015),surface(hi,a,.0015)],m['rope'],True)
    for k in (-1,1):
        mesh.box((k*.118,.151,1.085),(.075,.016,.065),m['vest'])
        mesh.box((k*.118,.162,1.103),(.086,.011,.021),m['rope'])


def worker(collection, deck, m, x, y, angle, foreman):
    root=bpy.data.objects.new('Erection crew | spotter' if foreman else 'Erection crew | fitter',None)
    collection.objects.link(root);root.parent=deck;root.location=(x,y,.035);root.rotation_euler.z=angle
    body=Mesh()
    for k in (-1,1):
        footx=k*(.139 if foreman else .176)
        footy=(.055 if k<0 else -.095) if foreman else (.22 if k>0 else -.15)
        rings(body,[(footx,footy+.031,.015,.073,.142),(footx,footy+.040,.052,.076,.15),
                    (footx,footy+.033,.067,.074,.142)],m['sole'])
        rings(body,[(footx,footy+.036,.061,.074,.14),(footx,footy+.035,.10,.075,.135),
                    (footx,footy+.015,.146,.068,.104),(footx,footy-.017,.22,.061,.069)],m['shoe'])
        for i in range(4):
            body.bar((footx-.038,footy+.074-i*.008,.12+.013*i),
                     (footx+.040,footy+.044-i*.008,.129+.013*i),.0037,m['sole'],6)
        limb(body,[(footx,footy-.014,.17),(footx,footy,.20),(footx-.016*k,footy,.26),
                   (footx-.018*k,footy+.025,.43),(k*.126,.044,.52),(k*.119,.016,.57),
                   (k*.112,-.023,.69),(k*.101,-.015,.85),(k*.088,-.008,.97)],
             [.068,.082,.067,.082,.084,.096,.098,.112,.102],m['trousers'])
    rings(body,[(0,-.008,.806,.148,.107),(0,-.014,.875,.174,.131),
                (0,-.011,.946,.18,.132),(0,-.009,.988,.166,.12)],m['trousers'],32,.03)
    piece(body,'Erection crew | pressed trouser knees and safety boots',collection,root)
    body=Mesh()
    rings(body,[(0,-.008,.92,.172,.130),(0,0,.97,.18,.136),(0,.007,1.06,.16,.115),
                (0,.017,1.19,.173,.122),(0,.019,1.32,.205,.135),(0,.022,1.43,.225,.128),
                (0,.027,1.48,.155,.104),(0,.032,1.51,.078,.073)],m['jacket'],32,.025)
    fitted_vest(body,m)
    for k in (-1,1):
        # Soft harness back straps, sewn shoulder bridge and buckles.
        body.bar((k*.088,-.102,1.454),(-k*.020,-.126,1.105),.016,m['rope'],8)
        body.box((k*.129,.128,1.268),(.040,.013,.047),m['bright'])
    rings(body,[(0,0,.978,.176,.139),(0,0,1.018,.174,.14)],m['sole'])
    body.box((.06,.139,1.00),(.067,.013,.045),m['bright'])
    body.box((-.138,.124,1.31),(.064,.035,.101),m['sole'])
    body.bar((-.156,.133,1.355),(-.166,.132,1.435),.004,m['sole'])
    body.bar((0,.027,1.464),(0,.035,1.56),.067,m['skin'],22)
    upper_parts=[piece(body,'Erection crew | workwear, harness and radio',collection,root)]
    # The CC0 head is one continuous surface. Individual material polygons keep
    # the nose, lips and eyelids legible at the closest part of the lens travel.
    data=json.loads(gzip.decompress((Path(__file__).resolve().parents[1]/'assets/crew_head.json.gz').read_bytes()))
    head=Mesh()
    verts=[(a*.103,(b-.54)*.108,(h-5.89)*.112) for a,h,b in data['v']]
    head.v.extend(verts);head.f.extend(data['f'])
    face_mats=[m['skin'],m['iris'],m['skin'],m['lip']]
    for f,mi in zip(data['f'],data['m']):
        if mi==1 and sum(data['v'][j][2] for j in f)/len(f)<1.34:mi=0
        head.mi.append(face_mats[mi]);head.soft.append(True)
    for k in (-1,1):
        rings(head,[(k*.032,.076,.147,.011,.008),(k*.032,.078,.158,.013,.012),
                    (k*.032,.077,.166,.010,.007)],m['iris'],18)
    helmet=m['yellow'] if foreman else m['white']
    rings(head,[(0,.005,.212,.101,.125),(0,.008,.218,.115,.144),(0,.007,.226,.115,.146),
                (0,-.002,.229,.102,.115),(0,-.002,.249,.102,.115),(0,-.004,.28,.094,.105),
                (0,-.006,.309,.072,.086),(0,-.006,.327,.04,.056),(0,-.008,.336,.008,.013)],helmet,44)
    for k in (-1,1):
        head.bar((k*.095,.014,.233),(k*.066,.030,.11),.0048,m['rope'],8)
        head.bar((k*.066,.030,.11),(k*.025,.047,.077),.0048,m['rope'],8)
        for j in range(3):
            head.box((k*.093,-.034+j*.025,.254),(.008,.014,.005),m['sole'])
    h=piece(head,'Erection crew | face and moulded helmet',collection,root);h.location=(0,.026,1.475)
    upper_parts.append(h)
    for f,tilt,yaw in [(481,.08,-.30),(506,.085,-.26),(529,.23,.02),(550,.21,.22),(570,.12,.18)]:
        h.rotation_euler=(tilt if foreman else -.08,0,yaw if foreman else -.7-yaw*.4)
        h.keyframe_insert('rotation_euler',frame=f)
    for k in (-1,1):
        arm=Mesh()
        if k>0 and foreman:
            elbow=(.106,.11,-.21);wrist=(.119,.272,-.06);tip=(.124,.315,-.018)
        else:
            elbow=(k*.08,.081,-.255);wrist=(k*.092,.221,-.368);tip=(k*.090,.273,-.390)
        E,W,T=map(Vector,(elbow,wrist,tip));S=Vector((0,0,0))
        limb(arm,[S,S.lerp(E,.25),S.lerp(E,.69),E,E.lerp(W,.2),E.lerp(W,.65),W],
             [.064,.083,.067,.069,.062,.060,.045],m['jacket'])
        limb(arm,[W.lerp(E,.12),W,W.lerp(T,.48),T],[.048,.046,.041,.034],m['glove'])
        for j in range(4):
            p=T+Vector(((j-1.5)*.014,0,0));q=p+Vector((0,.036,-.014))
            arm.bar(p,q,.0082,m['glove'],9,.0064)
            arm.bar(q,q+Vector((0,.015,-.022)),.0065,m['glove'],9,.0044)
        ob=piece(arm,'Erection crew | stitched sleeve and signalling glove',collection,root)
        upper_parts.append(ob)
        ob.location=(k*.184,.022,1.414)
        values=[(481,-.25),(500,-.19),(522,.43),(539,.70),(558,.55),(570,.34)] if k==1 and foreman else [(481,-.04),(530,.08),(570,-.03)]
        for f,v in values:
            ob.rotation_euler.x=v;ob.keyframe_insert('rotation_euler',frame=f)
    pivot=bpy.data.objects.new('Erection crew | weight over the work',None)
    collection.objects.link(pivot);pivot.parent=root;pivot.location=(0,0,.915)
    for ob in upper_parts:
        ob.parent=pivot
        ob.location.z-=.915
    for f,rotation in ((481,-.065 if foreman else -.89),(514,-.11 if foreman else -1.03),
                       (543,-.06 if foreman else -.88),(570,-.035 if foreman else -.96)):
        pivot.rotation_euler.x=rotation;pivot.keyframe_insert('rotation_euler',frame=f)
    return root


def add_deck(scene):
    coll=bpy.data.collections.new('Erection crew | upper work deck')
    scene.collection.children.link(coll)
    base=Vector(pt(434.6,84,-.82))
    radial=Vector((base.x,base.y,0)).normalized()
    tangent=Vector((radial.y,-radial.x,0))
    frame=bpy.data.objects.new('Deck datum | above the 107th floor',None);coll.objects.link(frame)
    frame.location=base;frame.rotation_euler.z=atan2(tangent.y,tangent.x)
    m=equipment_materials();mesh=Mesh()
    for x in (-4.04,-2.02,0,2.02,4.04):
        mesh.box((x,2.00,-.19),(.095,4.2,.21),m['steel'])
        mesh.bar((x,.08,-2.00),(x,3.78,-.21),.087,m['oxide'],4,smooth=False)
        mesh.bar((x,2,-.19),(x,.14,-1.50),.045,m['bright'],6)
    for y in (.18,1.75,3.98):
        mesh.box((0,y,-.12),(8.35,.11,.19),m['steel'])
    for i in range(109):
        x=-4.09+i*.0755
        mesh.box((x,2.03,-.043),(.024,3.82,.086),m['bright'])
    for j in range(28):
        mesh.box((0,.20+j*.136,-.013),(8.23,.012,.022),m['steel'])
    for j in range(5):mesh.box((-2.52,1.35+j*.31,.013),(2.22,.295,.037),m['ply'])
    for y in (.13,4.0):
        for x in (-4.07,-2.03,0,2.03,4.07):
            mesh.box((x,y,.051),(.16,.14,.060),m['steel'])
            mesh.bar((x,y,.03),(x,y,1.125),.031,m['rail'],10)
        for z in (.61,1.095):mesh.bar((-4.08,y,z),(4.08,y,z),.036,m['rail'],12)
    for x in (-4.09,4.09):
        for z in (.61,1.095):mesh.bar((x,.13,z),(x,4.0,z),.032,m['rail'],10)
    mesh.box((0,3.987,.092),(8.23,.055,.17),m['oxide'])
    for j in range(7):
        x=-3.74+j*1.11
        mesh.box((x,3.96,.173),(.29,.012,.025),m['ink'])
    # A loose insulated lead sags between the two inner upright clips.
    for i in range(30):
        def lead(j):
            t=j/30
            return (-4.05+4.05*t,.095+.037*sin(2*pi*t),.80-.43*sin(pi*t))
        mesh.bar(lead(i),lead(i+1),.013,m['sole'],8)
    # A bench-mounted splice coupon and a shallow parts tray sit within the fitter's reach.
    for x in (-2.79,-1.91):
        for y in (.78,1.28):
            mesh.box((x,y,.391),(.055,.055,.77),m['steel'])
    mesh.box((-2.35,1.03,.795),(1.06,.68,.075),m['oxide'])
    mesh.box((-2.35,1.03,.848),(.59,.32,.036),m['bright'])
    for x in (-2.54,-2.17):
        for y in (.94,1.14):mesh.bar((x,y,.854),(x,y,.904),.030,m['steel'],6,smooth=False)
    piece(mesh,'Temporary inspection landing | grate, toe board and braces',coll,frame)
    worker(coll,frame,m,.35,2.15,.56,True)
    worker(coll,frame,m,-2.06,1.86,2.76,False)
    for marker in list(scene.timeline_markers):
        if marker.frame==481:scene.timeline_markers.remove(marker)
    def at(x,y,z):
        return base+tangent*x+radial*y+Vector((0,0,z))
    lens(scene,coll,'06 · A signal from the erection deck',[
        (481,at(5.6,5.7,2.32),at(.26,2.0,1.39),39,4.0),
        (517,at(4.80,5.84,2.37),at(.22,1.91,1.50),37,4.5),
        (544,at(4.19,6.12,2.53),at(.01,1.48,1.77),35,5.2),
        (570,at(3.55,6.45,2.78),at(-.24,1.14,1.91),34,5.6)
    ],clip=.055)
    return coll


def add_construction_steel(scene):
    coll=bpy.data.collections.new('Structure | exposed temporary and permanent steel')
    scene.collection.children.link(coll)
    steel=bpy.data.materials['Tower | rolled steel']
    bright=bpy.data.materials['Tower | flange']
    bar=bpy.data.materials['Tower | oxidised bar']
    primer=bpy.data.materials['Tower | primer']
    def girder(mesh,a,b,width,depth):
        a,b=Vector(a),Vector(b)
        d=(b-a).normalized();flat=Vector((-d.y,d.x,0)).normalized()
        up=d.cross(flat)
        def plate(offset,s,z):
            verts=[tuple(end+flat*(i*s/2)+up*(offset+j*z/2)) for end in (a,b) for j in (-1,1) for i in (-1,1)]
            mesh.group(verts,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),
                              (0,4,6,2),(1,3,7,5)],steel if offset else primer)
        plate(0,.025,depth)
        plate(-depth*.50,width,.034);plate(depth*.50,width,.034)
    for level in range(107,124):
        z=hlevel(level)
        m=Mesh()
        for j in range(0,112,7):
            a=Vector(pt(z-.56,j,-.87));b=Vector(pt(z-.56,j+7,-.87))
            girder(m,a,b,.30,.55)
            inner=Vector((a.x*.39,a.y*.39,a.z))
            girder(m,inner,a,.28,.48)
            # Paired connection plates and bolt heads below the slab return.
            tangent=(b-a).normalized();out=Vector((a.x,a.y,0)).normalized()
            for k in (-1,1):
                c=a+tangent*(.16*k)+out*.16
                for dz in (-.14,.13):
                    p=c+Vector((0,0,dz))
                    m.bar(p,p+out*.033,.045,bright,6,smooth=False)
        m.object(coll,'Diagrid floors | radial beams and flange connections L%03d'%level,
                 max(201,stage(z)),skin_time(z)+12)
    for level in range(15,105,3):
        original=bpy.data.objects.get('Climbing screens | ACS and edge platforms L%03d'%level)
        if not original:continue
        z=hlevel(level);ch=min(16.45,radius(z)*.458)
        m=Mesh()
        for side in (-1,1):
            for axis in (0,1):
                def at(v,inset,h):
                    return local_xy(v,side*(ch+inset),h) if axis==0 else local_xy(side*(ch+inset),v,h)
                n=int(2*ch/.62)
                for j in range(n+1):
                    u=-ch+2*ch*j/n
                    length=2.0+.31*((j+level+axis)%4)
                    m.bar(at(u,-.34,z+3.06),at(u,-.32,z+3.06+length),.031,bar,7)
                    if j%3==0:m.bar(at(u,.46,z-1.9),at(u,.93,z+2.61),.058,bright,7)
                for dz in (3.8,4.57):
                    m.bar(at(-ch,-.32,z+dz),at(ch,-.32,z+dz),.025,bar,7)
                for j in range(4):
                    u=-ch+(j+.45)*ch*.47
                    m.bar(at(u,.44,z-2.2),at(u,1.32,z-.40),.045,primer,7)
        ob=m.object(coll,'Climbing rig | starter cage and exposed braces L%03d'%level)
        anim=ob.animation_data_create()
        anim.action=original.animation_data.action
        anim.action_slot=original.animation_data.action_slot
