"""Replace the park's solid canopy hulls with instanced, branching early-spring trees."""
from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector


def surface(name, rgb, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*rgb, 1)
    shader.inputs['Roughness'].default_value = roughness
    return mat


class Crown:
    def __init__(self, materials):
        self.vertices, self.faces, self.slots = [], [], []
        self.materials = materials

    def ring_branch(self, points, radii, slot, sides):
        loops = []
        for i, (point, radius) in enumerate(zip(points, radii)):
            direction = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            side = direction.cross(Vector((0, 1, 0))).normalized()
            other = direction.cross(side).normalized()
            start = len(self.vertices)
            for j in range(sides):
                theta = tau*j/sides
                self.vertices.append(point + radius*(side*cos(theta) + other*sin(theta)))
            loops.append(start)
        for lo, hi in zip(loops, loops[1:]):
            for j in range(sides):
                k = (j+1) % sides
                self.faces.append((lo+j, lo+k, hi+k, hi+j))
                self.slots.append(slot)

    def leaf(self, base, size, yaw, slope, slot):
        long = Vector((cos(yaw), sin(yaw), slope)).normalized() * size
        cross = Vector((-sin(yaw), cos(yaw), .19)) * size * .28
        k = len(self.vertices)
        self.vertices.extend((base, base+long*.50+cross, base+long, base+long*.56-cross))
        self.faces.append((k, k+1, k+2, k+3))
        self.slots.append(slot)

    def mesh(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for mat in self.materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.slots)
        mesh.update()
        return mesh


def branching_tree(seed, mats, bloom):
    rng = Random(seed)
    crown = Crown(mats)
    height = rng.uniform(6.7, 8.1)
    lean = Vector((rng.uniform(-.65,.65),rng.uniform(-.65,.65),0))
    base = Vector((0,0,0))
    axis = [base + Vector((0,0,height*t)) + lean*t*t for t in (0,.16,.36,.57,.80,.98)]
    crown.ring_branch(axis,[.184,.145,.105,.075,.043,.009],0,9)
    def subdivide(start, direction, length, radius, level):
        off = Vector((rng.uniform(-.30,.30),rng.uniform(-.30,.30),rng.uniform(-.10,.20)))
        mid = start + direction*length*.53 + off*length*.19
        tip = start + direction*length + off*length*.38
        crown.ring_branch([start,mid,tip],[radius,.62*radius,.31*radius],0 if level>1 else 1,6 if level>1 else 4)
        if level > 0:
            forward = (tip-mid).normalized()
            for j in range(3 if level==2 else 2):
                origin = mid.lerp(tip,rng.uniform(.15,1.0))
                a = rng.uniform(0,tau)
                bend = Vector((cos(a),sin(a),rng.uniform(-.36,1.0)))
                new_dir = (forward*.80 + bend*rng.uniform(.42,.94)).normalized()
                subdivide(origin,new_dir,length*rng.uniform(.47,.76),radius*.46,level-1)
        else:
            for j in range(rng.randint(7,13)):
                origin=mid.lerp(tip,rng.uniform(-.40,1.12))
                a = rng.uniform(0,tau)
                twig=Vector((cos(a),sin(a),rng.uniform(-.3,1.15))).normalized()
                extremity=origin + twig*rng.uniform(.09,.26)
                crown.ring_branch([origin,extremity],[.007,.002],1,3)
                for n in range(4 if bloom else 5):
                    spot=origin.lerp(extremity,rng.uniform(.45,1.05))
                    crown.leaf(spot,rng.uniform(.030,.088) if bloom else rng.uniform(.064,.148),
                               a+rng.uniform(-1.6,1.6),rng.uniform(-.60,.52),
                               rng.choice((5,5,6,7)) if bloom and rng.random()<.83 else rng.choice((2,3,4)))
    for i in range(18):
        t=.25+(i+.4)/18*.66
        origin=Vector((0,0,height*t))+lean*t*t
        a=i*2.39996+rng.uniform(-.40,.40)
        length=(1.20+2.8*(1-t)**.60)*rng.uniform(.80,1.22)
        growth=Vector((cos(a),sin(a),rng.uniform(.24,.71)+.30*t)).normalized()
        subdivide(origin,growth,length,.069*(1-.63*t),2)
    return crown.mesh('Spring tree survey variant %d'%seed)


def apply(scene, collection):
    old=scene.objects.get('Seokchon Park | cherry and deciduous spring canopy')
    if old is None:
        return
    woods=[
        surface('Bark | dry lenticels',(.049,.036,.026),.86),
        surface('Bark | last-year shoots',(.106,.066,.038),.72),
        surface('Leaf | young olive',(.084,.135,.034),.58),
        surface('Leaf | sunlight through blade',(.187,.245,.067),.60),
        surface('Leaf | cold spring green',(.048,.091,.033),.66),
        surface('Petal | warm ivory',(.57,.476,.416),.70),
        surface('Petal | shaded shell',(.448,.321,.304),.72),
        surface('Petal | late bud',(.326,.195,.156),.72),
    ]
    # The park's survey generated each trunk as a box with one downward-facing foot.
    bark = old.data.materials.find('Seokchon | trunk bark')
    placements=[]
    for poly in old.data.polygons:
        if poly.material_index != bark or poly.normal.z > -.99:
            continue
        roof = old.data.polygons[poly.index+1]
        placements.append((poly.center.x,poly.center.y,roof.center.z/.66))
    if not placements:
        raise RuntimeError('Could not read the original park tree positions')
    rng=Random(3024)
    prototypes=[branching_tree(210+i,woods,i in (4,5,6)) for i in range(7)]
    for i,(x,y,h) in enumerate(placements):
        model=rng.randrange(len(prototypes))
        plant=bpy.data.objects.new('Park and street | %04d'%i, prototypes[model])
        collection.objects.link(plant)
        plant.location=(x,y,-.09)
        s=h/7.55
        plant.scale=(s*rng.uniform(.84,1.26),s*rng.uniform(.83,1.18),s)
        plant.rotation_euler.z=rng.uniform(0,tau)
    old.hide_render=True
    old.hide_viewport=True
    collection['Survey tree positions']=len(placements)
