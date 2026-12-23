"""10. 이음선. 두 장의 외피가 만나는 틈을 따라 솟으며 올려다본다. 5초."""
import numpy as np
from lwt import city, looks, site, skin, spec as T, world
from lwt.kit import Geo, members, rect

F = (1, 120)


class Shot:
    frames = F; grade = dict(exposure=.45, bloom_=.05, look="AgX - Medium High Contrast", vignette=.25); render = dict(bounces=(8, 2, 7, 4, 0, 24))


def build(A):
    looks.set_haze(15000, 1100, 1.0); world.hdri(A.get("hdri", "kloofendal_48d_partly_cloudy_puresky"), sun_az=A.get("sun", 168), strength=A.get("sky", .85)); e = site.root()
    near = lambda n, s, i: not (i < 16 if s == 1 else i >= T.MODULES - 16)          # 남동 이음선에 가까운 칸만 자세히
    O = [skin.facade((1, 60), detail=1, skip=near), skin.facade((1, 60), skip=lambda n, s, i: not near(n, s, i)), skin.facade((60, skin.ROWS + 1)), skin.seam((1, 128), sides=(1,), detail=1), skin.interior((1, 124))]
    for o in O: o.parent = e
    city.ground(); city.buildings(A.get("rmax", 2600)); city.landmarks(); ax = np.r_[T.true(-T.AX), 0]; lat = np.r_[T.true(T.LAT), 0]; Z = np.array([0, 0, 1.0]); k = A.get("k", {})
    def cam(t, f):
        u = world.ease(t, 1.4); z = 14 + 40 * u; eye = ax * (T.tip(z) + 5.2 - 2.6 * u) + lat * (-2.1 + 2.0 * u) + Z * z; d = np.radians(58 + 16 * u); at = eye - ax * np.cos(d) * 50 + Z * np.sin(d) * 50 + lat * (1.6 - 1.55 * u)
        return dict(eye=eye, at=at, roll=-9 + 10 * u, up=(0, 0, 1), lens=18)
    world.Cam(17, clip=(.05, 6e4)).move(range(F[0], F[1] + 1), cam, shake=.10); return Shot()
