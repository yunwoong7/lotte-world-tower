"""Hold the static steel rings through close-ups and move the skyline between exposures.

Native 481–483 starts the worker shot with ring 00 already installed.
Native 571–588 starts the crown shot with its lower support ring 05 installed.
Native 621–628 keeps ring 06 out of the fit-up until the next camera cut.
The projection crosses the camera cuts outside the centered shutter window.
The incoming chord, sling, cameras and worker have independent animation.
"""

RING_00 = 'Diagrid | paired diagonals and collar ring 00'
RING_05 = 'Diagrid | paired diagonals and collar ring 05'
RING_06 = 'Diagrid | paired diagonals and collar ring 06'
RETURNS_05 = 'Lantern | collar connection returns on ring 05'
RETURNS_06 = 'Lantern | collar connection returns on ring 06'
SKYLINE = 'Observatory | Han River basin and mountain skyline'
# The paired cuts interpolate between two moving cameras. The pickup cuts
# inherit a stepped construction snapshot. All existing integer poses remain.
_SKYLINE_CUTS = (570, 628, 690)
_SKYLINE_SNAPSHOTS = (2641,)
RING_FRAMES = (*range(481, 484), *range(571, 589), *range(621, 629))
SKYLINE_FRAMES = tuple(sorted((*_SKYLINE_CUTS, *(f + 1 for f in _SKYLINE_CUTS),
                               *_SKYLINE_SNAPSHOTS)))
AFFECTED_FRAMES = tuple(sorted(set(RING_FRAMES) | set(SKYLINE_FRAMES)))


def _skyline_edits(scene):
    """Place the camera relocation in the unexposed middle of each cut."""
    skyline = scene.objects[SKYLINE]
    animation = skyline.animation_data
    if animation.action.users != 1:
        raise ValueError('The observatory projection requires its own animation')
    bag, = [bag for layer in animation.action.layers for strip in layer.strips
            for bag in strip.channelbags if bag.slot_handle == animation.action_slot_handle]
    edits = []
    for axis in range(3):
        curve = bag.fcurves.find('location', index=axis)
        keys = {pt.co.x: pt for pt in curve.keyframe_points}
        planned = []
        for end in _SKYLINE_CUTS:
            if any(f not in keys or keys[f].interpolation != 'LINEAR' for f in (end, end + 1)):
                raise ValueError(f'Unexpected observatory travel at frame {end}')
            # Keep the outgoing and incoming camera velocities over their own
            # exposures. Half-shutters in these shots are at most .22 frames.
            a, b = curve.evaluate(end), curve.evaluate(end + 1)
            left_velocity = a - curve.evaluate(end - 1)
            right_velocity = curve.evaluate(end + 2) - b
            planned.extend(((end + .25, a + .25 * left_velocity, 'LINEAR'),
                            (end + .75, b - .25 * right_velocity, 'LINEAR')))
        for first in _SKYLINE_SNAPSHOTS:
            if first not in keys or keys[first].interpolation != 'CONSTANT':
                raise ValueError(f'Unexpected observatory snapshot at frame {first}')
            planned.append((first - .5, keys[first].co.y, 'CONSTANT'))
        missing = []
        for frame, value, interpolation in planned:
            if frame not in keys:
                missing.append((frame, value, interpolation))
            elif (abs(keys[frame].co.y - value) > .0001
                  or keys[frame].interpolation != interpolation):
                raise ValueError(f'Unexpected observatory subframe key at {frame}')
        if missing:
            edits.append((curve, missing))
    return edits


def _switch_keys(keys, first):
    """Find the explicit hidden hold and the following visible key."""
    return all(frame in keys and keys[frame].co.y == value
               for frame, value in ((first - 1, 1.0), (first, 0.0)))


def apply(scene):
    """Apply in memory and return the number of animation curves edited."""
    sky_edits = _skyline_edits(scene)
    edits = []
    for ring, owners, old_first, new_first in (
        (RING_00, {RING_00}, 484, 481),
        (RING_05, {RING_05, RETURNS_05}, 589, 571),
        (RING_06, {RING_06, RETURNS_06}, 621, 629),
    ):
        animation = scene.objects[ring].animation_data
        action = animation.action
        slot = animation.action_slot_handle
        users = {ob.name for ob in scene.objects if ob.animation_data
                 and ob.animation_data.action == action
                 and ob.animation_data.action_slot_handle == slot}
        if users != owners or action.users != len(owners):
            raise ValueError(f'Unexpected animation users for {ring}: {users}')
        curves = [fc for layer in action.layers for strip in layer.strips
                  for bag in strip.channelbags if bag.slot_handle == slot
                  for fc in bag.fcurves if fc.data_path in ('hide_render', 'hide_viewport')]
        if sorted(fc.data_path for fc in curves) != ['hide_render', 'hide_viewport']:
            raise ValueError(f'Unexpected visibility curves for {ring}')
        for fc in curves:
            if any(pt.interpolation != 'CONSTANT' for pt in fc.keyframe_points):
                raise ValueError(f'Expected stepped visibility on {ring} {fc.data_path}')
            keys = {pt.co.x: pt for pt in fc.keyframe_points}
            if _switch_keys(keys, new_first) and old_first - 1 not in keys and old_first not in keys:
                continue
            if not _switch_keys(keys, old_first) or new_first - 1 in keys or new_first in keys:
                raise ValueError(f'Unexpected switch keys for {ring} {fc.data_path}')
            edits.append((fc, keys[old_first - 1], keys[old_first], new_first))
    for fc, hidden, visible, first in edits:
        hidden.co.x = first - 1
        visible.co.x = first
        fc.update()
    for curve, keys in sky_edits:
        for frame, value, interpolation in keys:
            key = curve.keyframe_points.insert(frame, value, options={'FAST'})
            key.interpolation = interpolation
        curve.update()
    if edits or sky_edits:
        scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return len(edits) + len(sky_edits)
