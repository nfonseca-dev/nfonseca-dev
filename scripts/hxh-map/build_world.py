"""Build docs/world.json for the globe from the fitted continent transforms.

Pipeline per continent: real lon/lat -> world-map projection (Mercator/Miller)
-> 2D similarity fitted on the HxH reference (fit2d.json) -> reference map px
-> HxH globe lon/lat via inverse Mercator (the reference is read as a Mercator map).

Usage: build_world.py countries50.geojson fit2d.json landmask.png out.json
"""
import json, math, sys
import numpy as np
sys.argv, ARGS = sys.argv[:1] + [sys.argv[1], sys.argv[3]], sys.argv[1:]
import fit2d as F

SRC, FIT, MASK, OUT = ARGS
fit = json.load(open(FIT))
MX, MY, K = 300, 207, 0.33          # map px -> Mercator degrees on the HxH globe

def px2ll(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    lon = (x - MX) * K
    lat = np.degrees(2 * np.arctan(np.exp(np.radians((MY - y) * K))) - np.pi / 2)
    return lon, lat

def simplify(r, tol=0.15):
    out = [r[0]]
    for p in r[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= tol: out.append(p)
    return np.array(out)

regions, transforms = {}, {}
for key, f in fit.items():
    F.PROJ[key] = f["proj"]
    groups = F.load(SRC)
    c0 = np.array(f["c0"])
    # c0 came from the 110m fit; recompute on 50m data would shift slightly, so keep the fitted one
    def T(rings_m, f=f, c0=c0):
        return F.apply(rings_m, c0, f["tx"], f["ty"], f["ang"], f["mirror"], f["scale"])
    transforms[key] = (T, key)
    out = []
    for _, m in groups[key]:
        (px,) = T([m])
        lon, lat = px2ll(px[:, 0], px[:, 1])
        r = simplify(np.c_[lon, lat])
        if len(r) >= 4: out.append([[round(a, 2), round(b, 2)] for a, b in r])
    regions[key] = out

# extra islands drawn on the reference that no real continent covers (e.g. the round volcano island)
covered = np.zeros_like(F.ref)
for key, f in fit.items():
    F.PROJ[key] = f["proj"]
    g = F.load(SRC)
    covered |= F.raster(transforms[key][0]([m for _, m in g[key]]))
extra = F.OPENED & ~covered
near = covered.copy()
for _ in range(5):
    n2 = near.copy(); n2[1:] |= near[:-1]; n2[:-1] |= near[1:]; n2[:, 1:] |= near[:, :-1]; n2[:, :-1] |= near[:, 1:]; near = n2
seen = np.zeros_like(extra)
islands = []
ys, xs = np.nonzero(extra)
for y, x in zip(ys, xs):
    if seen[y, x]: continue
    # region grow within `extra`
    m = np.zeros_like(extra); m[y, x] = True
    while True:
        g2 = m.copy(); g2[1:] |= m[:-1]; g2[:-1] |= m[1:]; g2[:, 1:] |= m[:, :-1]; g2[:, :-1] |= m[:, 1:]
        g2 &= extra
        if (g2 == m).all(): break
        m = g2
    seen |= m
    if m.sum() < 60 or (m & near).any(): continue
    # star-shaped outline: farthest pixel per angle around the centroid
    py, pxs = np.nonzero(m); cx, cy = pxs.mean(), py.mean()
    ang = np.arctan2(py - cy, pxs - cx); dist = np.hypot(py - cy, pxs - cx)
    bins = np.linspace(-np.pi, np.pi, 49)
    pts = []
    for a0, a1 in zip(bins[:-1], bins[1:]):
        sel = (ang >= a0) & (ang < a1)
        if sel.any():
            i = np.argmax(np.where(sel, dist, -1)); pts.append((pxs[i] + .5, py[i] + .5))
    lon, lat = px2ll([p[0] for p in pts], [p[1] for p in pts])
    islands.append([[round(a, 2), round(b, 2)] for a, b in zip(lon, lat)])
    print("extra island at px", round(cx), round(cy), "area", int(m.sum()))
regions["islands"] = islands

def place_px(name, x, y, kind="city"):
    lon, lat = px2ll(x, y)
    return {"name": name, "lon": round(float(lon), 2), "lat": round(float(lat), 2), "kind": kind}

places = [place_px(*p) for p in [
    ("Republic of Padokia", 124, 70), ("Heavens Arena", 213, 107), ("Kakin", 463, 165),
    ("Yorknew", 66, 270), ("Greed Island", 278, 268), ("NGL", 163, 368),
]]
# home: Pau dos Ferros moves with South America
HOME = np.array([[-38.2, -6.18]])
F.PROJ["south"] = fit["south"]["proj"]
(hpx,) = transforms["south"][0]([F.merc(HOME, "south")])
# nudge slightly inland so the marker sits on land at pixel-art resolution
g = F.load(SRC); sa = F.raster(transforms["south"][0]([m for _, m in g["south"]]))
yy, xx = np.nonzero(sa); hx, hy = hpx[0]
hx, hy = hx + (xx.mean() - hx) * .12, hy + (yy.mean() - hy) * .12
home = place_px("Pau dos Ferros", hx, hy, "home"); home["real"] = [-6.18, -38.2]
places.append(home)
labels = [place_px("YORBIAN CONTINENT", 167, 271), place_px("AZIAN CONTINENT", 455, 185)]
for l in labels: l.pop("kind")

json.dump({"regions": regions, "places": places, "labels": labels,
           "dark": {"lon": 180, "lat": 0, "radius": 52}}, open(OUT, "w"), separators=(",", ":"))
print("home", home, "points", sum(len(r) for v in regions.values() for r in v))
