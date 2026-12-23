"""The 35th-floor deck: prefabricated lattice girders and concrete over the seated beam.

The office-floor truss deck is documented by the structural designers. The
panel section and its constituent wire dimensions are interpretive film geometry.
"""
from mathutils import Vector
import bpy

from realism_construction import camera_path
from rise_beam import D
from rise_floor import FIRST, LAST, POUR, tube
from site_works import Parts, gate


GROUP = 'Ascent | 35F lattice-girder deck'
SHEET_LEFT = -7.14
SHEET_CENTRE = Vector((3.255, -2.245, D + .04))
ROW_SPACING = .330
BOTTOM = D + .044
TOP = D + .147
ZINC_CREST = D + .018


def replace_flat_mat(panel):
    # The incoming and installed sheets use the same shallow stamped profile.
    # Preserve all the stud heads, edge pan and adjoining cured slab.
    field = bpy.data.objects['Floor pour | folded galvanized flutes, edge pan, stud heads and adjoining slab']
    for obj, offset in ((field, Vector((0, 0, 0))), (panel, SHEET_CENTRE)):
        for vert in obj.data.vertices:
            x, y, z = vert.co + offset
            if not (-4.617 <= y <= .123):
                continue
            if abs(z - D - .066) < .0003:
                vert.co.z -= .048
            elif abs(y + 4.610) < .003 or abs(y - .120) < .003:
                if .065 < z - D < .074:
                    vert.co.z -= .062
        obj.data.update()
    hardware = bpy.data.objects.get('35F | lapped deck stitching and galvanised fastener heads')
    if hardware:
        hardware.location.z -= .060
    # The original orthogonal mat and its chairs are superseded by the lattice
    # chords and installed distribution bars; both original meshes are exclusive
    # to this pour interval. Keep the editable stage source free of unused copies.
    for name in ('Floor pour | crossed rows of in-situ reinforcement',
                 'Floor pour | rolled ribs, annealed ties and bent mesh supports'):
        obj = bpy.data.objects[name]
        mesh = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def make_lattice_mesh(collection):
    # One longitudinal lattice row is shared by the stationary and suspended
    # sheets. It has a top chord, two lower chords, and inclined wires folded
    # back to the deck at each bottom node.
    q = Parts()
    chord = bpy.data.materials['Tower | oxidised bar']
    lattice = bpy.data.materials['Craft | cool rolled weld reinforcement']
    bright = bpy.data.materials['On site | Floor bay / bare']
    y0, y1 = -4.55, .063
    for side in (-1, 1):
        x = side * .060
        q.rod((x, y0, BOTTOM), (x, y1, BOTTOM), .0055, chord, 12)
    q.rod((0, y0, TOP), (0, y1, TOP), .0073, chord, 14)
    spans = 21
    step = (y1 - y0)/spans
    for side in (-1, 1):
        points = []
        for i in range(spans+1):
            y = y0+i*step
            points.append((side*.064, y, BOTTOM+.001))
            if i < spans:
                points.append((side*.008, y+.5*step, TOP-.002))
            # Flat feet couple the formed steel lattice to the zinc carrier.
            q.rod((side*.064, y, BOTTOM), (side*.069, y, ZINC_CREST+.002), .0036, lattice, 8)
            q.box((side*.071, y, ZINC_CREST+.0015), (.013, .027, .003), bright)
        tube(q, points, .0040, lattice, 8)
    return q.obj('35F deck | prefabricated lattice row', collection)


def set_rows(collection, root, panel):
    template = make_lattice_mesh(collection)
    mesh = template.data
    for i in range(43):
        x = SHEET_LEFT + ROW_SPACING*(i+.5)
        moving = 30 <= i <= 32
        if i == 0:
            row = template
        else:
            row = bpy.data.objects.new(f'35F deck | lattice row {i+1:02d}', mesh)
            collection.objects.link(row)
        row.parent = panel if moving else root
        row.location = Vector((x, 0, 0))
        if moving:
            row.location -= SHEET_CENTRE
        gate(row, FIRST, LAST)

    # Distribution bars have been installed on the neighbouring panels. They
    # rest on the upper chords and stop at the open sheet bay during the lift.
    transverse = Parts()
    steel = bpy.data.materials['Tower | rolled steel']
    ties = bpy.data.materials['Craft | cool rolled weld reinforcement']
    for j in range(20):
        y = -4.455 + .228*j
        z = TOP + .0123
        transverse.rod((-7.10, y, z), (2.637, y, z), .005, steel, 12)
        # The front of the pour exposes a few wire ties at full resolution.
        for k in range(j % 3, 30, 4):
            x = SHEET_LEFT + ROW_SPACING * (k + .5)
            path = [(x-.011, y-.009, TOP+.001), (x+.010, y-.009, TOP-.007),
                    (x+.012, y+.008, z+.003), (x+.004, y+.010, z+.007),
                    (x-.011, y+.006, z+.005), (x-.012, y-.009, TOP+.001)]
            tube(transverse, path, .00125, ties, 5)
    bars = transverse.obj('35F deck | cross bars wired on installed panels', collection, root)
    gate(bars, FIRST, LAST)


def apply(scene):
    existing = bpy.data.collections.get(GROUP)
    if existing:
        return existing
    previous, subframe = scene.frame_current, scene.frame_subframe
    scene.frame_set(FIRST)
    root = scene.objects['Floor 35 bay | structural datum']
    panel = scene.objects['Floor pour | one decking sheet arriving at the open bay']
    collection = bpy.data.collections.new(GROUP)
    scene.collection.children.link(collection)
    replace_flat_mat(panel)
    set_rows(collection, root, panel)
    # The approach leaves the flange in the foreground, then looks nearly
    # across the incoming panel as its lower chords meet the installed rows.
    camera_path(scene, collection, FIRST, (
        (2005, (5.12, 2.00, 2.29), (3.44, -1.68, 1.33), (3.37, -1.70, 1.43), 33, 8),
        (2027, (4.86, 1.37, 1.82), (3.24, -1.60, 1.17), (3.22, -1.56, 1.35), 36, 8),
        (2055, (4.42, .81, 1.47), (3.05, -1.43, .982), (3.13, -1.48, .971), 39, 9),
        (2074, (4.15, .70, 1.44), (2.78, -1.46, .965), (2.88, -1.48, .976), 40, 9),
    ), root)
    # A locked view registers the small advancing wet front against fixed
    # top chords. The nozzle and its outlet remain in the upper half.
    poses = (
        (POUR, (.34, .93, 1.83), (-.63, -1.92, 1.00), (-.72, -1.98, .99), 34, 10),
        (LAST, (.34, .93, 1.83), (-.63, -1.92, 1.00), (-.72, -1.98, .99), 34, 10),
    )
    camera_path(scene, collection, POUR, poses, root)
    collection['Film interval'] = [FIRST, LAST]
    collection['Construction reference'] = 'See, Robertson & Roberts, Structural Innovations of Lotte World Tower (2017).'
    scene.frame_set(previous, subframe=subframe)
    return collection
