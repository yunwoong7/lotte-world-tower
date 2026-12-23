"""A suspended façade unit settling into the last open bay below the roof."""
from math import atan2, pi, radians, tau

import bmesh
import bpy
from mathutils import Vector

from tower import AZ, N, Mesh, hlevel, mat, perimeter, skin_time, subcoll


LEVEL = 121
LEFT, RIGHT = 58, 62
SILL, HEAD = 494.94, 498.43

# Photographed from the south-west at a grazing angle, with room for the sling.
PANEL_CAMERA = [
    (691, (-20.417, -11.577, 497.15), (-9.152, -11.499, 498.78), 34, 8),
    (790, (-18.650, -11.590, 495.70), (-8.556, -11.178, 497.15), 37, 8),
]


def sector(x, y):
    return ((atan2(y, x) - AZ) % tau) * N / tau


def open_bay(obj):
    """Trim only the disconnected original surface polygons inside the opening."""
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    removed = []
    for face in list(mesh.faces):
        center = face.calc_center_median()
        if not LEFT + .075 < sector(center.x, center.y) < RIGHT - .075:
            continue
        vertices = [v.co.copy() for v in face.verts]
        if max(v.z for v in vertices) <= SILL:
            continue
        removed.append(face)
        if min(v.z for v in vertices) < SILL:
            clipped = []
            for a, b in zip(vertices, vertices[1:] + vertices[:1]):
                if a.z < SILL:
                    clipped.append(a)
                if (a.z < SILL) != (b.z < SILL):
                    clipped.append(a.lerp(b, (SILL - a.z) / (b.z - a.z)))
            lower = mesh.faces.new([mesh.verts.new(p) for p in clipped])
            lower.material_index = face.material_index
    bmesh.ops.delete(mesh, geom=removed, context='FACES')
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def neighboring_units(scene, collection):
    # These neighboring sectors are already glazed on cutting to the close shot.
    # Their brief lead-in ends on the frame that the tower's whole ring appears.
    for level in (LEVEL, LEVEL + 1):
        first_full_ring = skin_time(hlevel(level))
        for part in ('vision units and spandrels', 'profiled fins and transoms'):
            source = scene.objects[f'Curtain wall | L{level:03d} {part}']
            if level == LEVEL:
                open_bay(source)
            early = Mesh()
            for polygon in source.data.polygons:
                if 38 < sector(polygon.center.x, polygon.center.y) < 78:
                    points = [source.data.vertices[i].co for i in polygon.vertices]
                    early.face(points, source.data.materials[polygon.material_index])
            early.object(collection, f'Previously glazed neighbors | {level} {part}',
                         680 + (level - LEVEL) * 6, first_full_ring)


class Bay:
    def __init__(self):
        self.pivot = Vector(perimeter(HEAD, tau * (LEFT + RIGHT) / (2 * N)))
        width = self.surface(1, 0, HEAD) - self.surface(0, 0, HEAD)
        self.tangent = width.normalized()
        self.normal = self.tangent.cross(Vector((0, 0, 1))).normalized()

    def surface(self, u, depth, z):
        idx = LEFT + (RIGHT - LEFT) * u
        return Vector(perimeter(z, tau * idx / N, depth)) - self.pivot

    def p(self, u, depth, z):
        # Each of the two flat lites follows its own facet along the curved wall.
        ua, ub = (0, .5) if u < .5 else (.5, 1)
        a = self.surface(ua, depth, z)
        return a.lerp(self.surface(ub, depth, z), (u - ua) / (ub - ua))

    def box(self, mesh, u1, u2, y1, y2, z1, z2, material):
        ids = [(u1,z1), (u2,z1), (u2,z2), (u1,z2)]
        vertices = [self.p(u, y, z) for y in (y2, y1) for u,z in ids]
        mesh.group(vertices, [(0,1,2,3),(7,6,5,4),(4,5,1,0),
                              (5,6,2,1),(6,7,3,2),(7,4,0,3)], material)


def softened(obj, width):
    bevel = obj.modifiers.new('Machined edge radius', 'BEVEL')
    bevel.width = width
    bevel.segments = 3
    bevel.limit_method = 'ANGLE'
    normals = obj.modifiers.new('Planar faces and rolled edges', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True


def build_panel(scene):
    """Install one permanent unit beneath Lee's 498.8 m lantern transition."""
    root = scene.collection.children['Lotte World Tower | 2010–2017']
    c = subcoll(root, '06 | Unitised glazing below the lantern')
    neighboring_units(scene, c)
    bay = Bay()
    slab = bay.box
    p = bay.p
    steel = bpy.data.materials['Tower | rolled steel']
    aluminium = bpy.data.materials['Tower | powder-coated aluminium']
    silver = bpy.data.materials['Tower | fritted silver edge']
    seal = mat('EPDM and structural silicone', (.019,.026,.030), .66, .03)
    spacer = mat('Insulating glass edge spacer', (.177,.207,.204), .38, .72)
    inside = mat('Interior laminated lite', (.20,.34,.37), .14, .10)
    inside.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .62
    vision = mat('Reflective coated exterior lite', (.16,.27,.32), .12, .40)
    shader = vision.node_tree.nodes['Principled BSDF']
    shader.inputs['IOR'].default_value = 1.5
    shader.inputs['Coat Weight'].default_value = .57
    shader.inputs['Coat Roughness'].default_value = .11
    shader.inputs['Transmission Weight'].default_value = .25
    frit = mat('Dark ceramic spandrel backpan', (.066,.115,.137), .39, .43)
    wire = mat('Cable and shackle pin', (.21,.228,.219), .34, .79)
    enamel = mat('Ochre hoist cheek', (.72,.286,.044), .43, .38)
    machined = mat('Exposed alloy cut edge', (.58,.60,.58), .35, .68)

    carrier = bpy.data.objects.new('Suspended unit | top-center pivot', None)
    c.objects.link(carrier)
    carrier.empty_display_type = 'PLAIN_AXES'
    carrier.empty_display_size = .17
    carrier['Study'] = 'Interpreted unit below the 498.8 m roof in Lee, slide 28.'
    c['Installed sill and head, m'] = (SILL, HEAD)

    def part(mesh, name, *, fixed=False, hide=None, radius=0):
        obj = mesh.object(c, name, 680 if fixed else 690, hide)
        if fixed:
            obj.location = bay.pivot
        else:
            obj.parent = carrier
        if radius:
            softened(obj, radius)
        return obj

    # There is open air between the posts. Short keeper plates and the receiver
    # angles are attached to a secondary rail behind the curtain wall plane.
    fixed = Mesh()
    for u in (0, 1):
        slab(fixed,u-.012,u+.012,-.35,-.12,SILL-.07,HEAD+.08,steel)
        slab(fixed,u-.026,u+.026,-.375,-.335,SILL-.07,HEAD+.08,aluminium)
    for ua, ub in ((-.04,.5),(.5,1.04)):
        slab(fixed,ua,ub,-.60,-.36,SILL-.23,SILL-.055,steel)
        slab(fixed,ua,ub,-.54,-.25,HEAD+.035,HEAD+.14,steel)
    for u in (.15, .85):
        slab(fixed,u-.046,u+.046,-.56,-.20,SILL-.057,SILL+.018,machined)
        slab(fixed,u-.046,u+.046,-.55,-.49,SILL+.015,SILL+.24,aluminium)
        slab(fixed,u-.032,u+.032,-.27,-.20,SILL+.014,SILL+.085,steel)
        for v in (u-.023,u+.023):
            fixed.bar(p(v,-.49,SILL+.16),p(v,-.468,SILL+.16),.026,wire,6,smooth=False)
    part(fixed, 'Open bay | recessed jambs, paired sill receivers and head rail', fixed=True, radius=.004)

    extrusions = Mesh()
    for u in (.019,.50,.981):
        # Web, back flange and the glazing pressure face form an actual I-section.
        slab(extrusions,u-.007,u+.007,-.194,-.064,SILL+.06,HEAD-.048,aluminium)
        slab(extrusions,u-.019,u+.019,-.203,-.182,SILL+.058,HEAD-.047,aluminium)
        slab(extrusions,u-.018,u+.018,-.067,-.055,SILL+.061,HEAD-.050,aluminium)
    for ua,ub in ((.014,.5),(.5,.986)):
        slab(extrusions,ua,ub,-.192,-.043,SILL+.018,SILL+.083,aluminium)
        slab(extrusions,ua,ub,-.190,-.044,HEAD-.077,HEAD-.021,aluminium)
        slab(extrusions,ua,ub,-.170,-.060,SILL+.52,SILL+.569,aluminium)
    part(extrusions, 'Unit | deep split mullions and head, sill and transom sections', radius=.003)

    gaskets, lites, trims = Mesh(), Mesh(), Mesh()
    for ua,ub in ((.020,.494),(.506,.980)):
        for low,high,coat in ((SILL+.071,SILL+.530,frit),(SILL+.557,HEAD-.057,vision)):
            # Two individually bevelled leaves, a sealed cavity and a spacer
            # visible through the edge. Sealant sits behind the front surface.
            slab(lites,ua+.003,ub-.003,-.026,-.014,low+.012,high-.012,coat)
            slab(lites,ua+.003,ub-.003,-.052,-.043,low+.012,high-.012,inside)
            for u in (ua+.006, ub-.006):
                slab(gaskets,u-.005,u+.005,-.044,-.025,low+.015,high-.015,spacer)
            for z in (low+.024,high-.024):
                slab(gaskets,ua+.005,ub-.005,-.044,-.025,z-.009,z+.009,spacer)
            for u in (ua,ub):
                slab(gaskets,u-.003,u+.003,-.065,-.032,low+.002,high-.002,seal)
            for z in (low+.005,high-.005):
                slab(gaskets,ua,ub,-.062,-.033,z-.006,z+.006,seal)
    for u in (.011,.989):
        slab(trims,u-.006,u+.006,-.105,-.004,SILL+.034,HEAD-.035,aluminium)
    for ua,ub in ((.014,.5),(.5,.986)):
        slab(trims,ua,ub,-.043,-.004,HEAD-.049,HEAD-.023,machined)
        slab(trims,ua,ub,-.083,.002,SILL+.024,SILL+.062,machined)
        # Return the adjacent horizontal silver profiles across the moving unit.
        for n in (3,4,5):
            z = hlevel(LEVEL-1) + (hlevel(LEVEL)-hlevel(LEVEL-1))*n/6
            slab(trims,ua,ub,-.034,.103,z,z+.100,silver)
    part(gaskets, 'Unit | glazing beads, metallic spacers and recessed black gaskets', radius=.0015)
    part(lites, 'Unit | edge-bevelled spandrel and double glazing', radius=.0022)
    part(trims, 'Unit | anodised return caps and three horizontal profiles', radius=.003)

    fittings = Mesh()
    for u in (.15,.85):
        slab(fittings,u-.040,u+.040,-.22,-.145,HEAD-.265,HEAD-.047,steel)
        for v in (u-.025,u+.025):
            fittings.bar(p(v,-.221,HEAD-.206),p(v,-.242,HEAD-.206),.021,machined,6,smooth=False)
        slab(fittings,u-.026,u+.026,-.251,-.200,SILL+.040,SILL+.136,steel)
    part(fittings, 'Unit | back-mounted anchor shoes and bolted lifting plates', radius=.004)

    rig = Mesh()
    bridle_peak = p(.5,-.01,HEAD+1.26)
    for u in (.15,.85):
        at = p(u,-.151,HEAD+.06)
        # Round lifting eyes, distinct shackle pins and visible short swaged ends.
        for dx in (-.018,.018):
            a = p(u+dx,-.155,HEAD-.102)
            b = p(u+dx,-.155,HEAD+.061)
            rig.bar(a,b,.016,wire,10)
        rig.bar(p(u-.023,-.153,HEAD+.055),p(u+.023,-.153,HEAD+.055),.020,machined,12)
        rig.bar(at,bridle_peak,.012,wire,10)
        rig.bar(at.lerp(bridle_peak,.052),at.lerp(bridle_peak,.130),.020,aluminium,12)
        rig.bar(at.lerp(bridle_peak,.90),at.lerp(bridle_peak,.96),.018,aluminium,12)
    axle_height = HEAD+1.48
    for depth in (-.10,.045):
        slab(rig,.468,.532,depth,depth+.027,axle_height-.117,axle_height+.103,enamel)
    rig.bar(p(.5,-.102,axle_height),p(.5,.076,axle_height),.065,wire,20)
    rig.bar(p(.5,-.116,axle_height),p(.5,-.102,axle_height),.026,machined,6,smooth=False)
    rig.bar(bridle_peak,p(.5,-.014,axle_height-.056),.028,wire,12)
    for u in (.478,.522):
        rig.bar(p(u,-.010,axle_height+.05),p(u,-.010,axle_height+11),.014,wire,10)
    rope = part(rig, 'Hoist | twin falls, sheave, bridle and removable eyes', hide=790, radius=.001)

    for frame, travel, stand_off, drop, tilt_x, yaw in (
        (690,.44,1.29,2.27,.7,-5.2), (704,.39,1.11,1.97,.50,-2.6),
        (725,.24,.78,1.25,-.37,1.45), (744,.079,.345,.54,.24,-.62),
        (756,.018,.075,.16,-.09,.18), (767,0,0,.015,0,0), (773,0,0,0,0,0)):
        carrier.location = bay.pivot + bay.tangent*travel + bay.normal*stand_off + Vector((0,0,drop))
        carrier.rotation_euler = (radians(tilt_x), 0, radians(yaw))
        carrier.keyframe_insert('location', frame=frame)
        carrier.keyframe_insert('rotation_euler', frame=frame)
    for frame, stand_off, rise in ((773,0,0),(777,.027,.045),(782,.16,.41),(789,.28,2.6)):
        rope.location = bay.normal*stand_off + Vector((0,0,rise))
        rope.keyframe_insert('location', frame=frame)
    return carrier
