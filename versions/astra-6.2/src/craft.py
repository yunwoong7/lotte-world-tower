"""Integrate the location, worksite and exterior revisions into the native shots."""
import bpy
from site_craft import apply as fit_site
from location_craft import apply as fit_location
from glazing_craft import apply as fit_glazing
from observatory_views import apply as fit_observatory


def apply(scene):
    previous = scene.frame_current
    fit_site(scene)
    fit_location(scene)
    fit_glazing(scene)
    fit_observatory(scene)
    scene.frame_set(previous)
    scene['Release'] = 'Seoul location and material revision. Full programme, 15 camera takes.'
    scene['Elevated daylight views'] = 'Reprojected observatory photographs and 3D foreground. Photographic views postdate the construction. See packed credits.'
