"""Fit real continents (as drawn on a Mercator world map) onto the HxH reference map.

Each continent gets a 2D similarity: mirror (north-south), rotation, scale, translation.
Usage: fit2d.py countries.geojson landmask.png [free]
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw

SRC, MASK = sys.argv[1:3]
FREE = len(sys.argv) > 3 and sys.argv[3] == "free"
W, H = 599, 415
ref = np.array(Image.open(MASK).resize((W, H))) > 127
# erase map labels/frame that touch the land (1x px rectangles: x0, y0, x1, y1)
for x0, y0, x1, y1 in [(10, 12, 112, 37), (238, 98, 340, 112), (400, 70, 448, 88), (278, 260, 368, 277),
                       (105, 198, 165, 214), (178, 372, 215, 392), (0, 0, W, 24), (0, 392, W, H), (0, 0, 24, H), (578, 0, W, H)]:
    ref[y0:y1, x0:x1] = False

BOX = {
    "padokia": (95, 28, 255, 138), "south": (45, 62, 138, 198), "japan": (135, 132, 183, 175),
    "yorbia": (25, 198, 260, 390), "azia": (320, 28, 570, 388), "begerosse": (315, 285, 400, 375),
}
# (mirror north-south, rotation CCW in degrees) identified by eye; refined by the search
GUESS = {"padokia": (False, 50), "south": (True, 0), "yorbia": (False, 180),
         "begerosse": (False, 180), "japan": (False, 0), "azia": (False, -90)}
DROP = {"GRL", "ATA", "ISL", "LKA", "MEX", "GTM", "BLZ", "HND", "SLV", "NIC", "CRI", "PAN",
        "CUB", "HTI", "DOM", "JAM", "BHS", "PRI", "TTO", "ATF", "NZL", "FJI", "VUT",
        "NCL", "SLB", "FLK", "TWN", "SGS", "BMU"}
GROUP = {"Africa": "padokia", "South America": "south", "North America": "yorbia",
         "Europe": "azia", "Asia": "azia", "Oceania": "begerosse"}

KEEP_CENTRAL = False
CENTRAL = {"MEX", "GTM", "BLZ", "HND", "SLV", "NIC", "CRI", "PAN"}
def group_key(p):
    iso, key = p.get("ADM0_A3"), GROUP.get(p.get("CONTINENT"))
    if iso == "JPN": return "japan"
    if KEEP_CENTRAL and iso in CENTRAL: return "yorbia"
    if not key or iso in DROP: return None
    if key == "begerosse" and iso not in ("AUS", "PNG"): return None
    return key

PROJ = {}
def merc(r, key):
    kind = PROJ.get(key, "merc")
    lon, lat = r[:, 0].copy(), np.clip(r[:, 1], -82, 82)
    if key == "yorbia": lat = np.minimum(lat, 76)   # the HxH map squashes the Arctic
    if key == "azia": lon = np.where(lon < -100, lon + 360, lon)
    if key == "yorbia": lon = np.where(lon > 100, lon - 360, lon)
    if kind == "merc": y = np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))
    elif kind == "miller": y = np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(lat))))
    else: y = lat
    return np.c_[lon, y]

def load(src):
    groups = {}
    for f in json.load(open(src))["features"]:
        key = group_key(f["properties"])
        if not key: continue
        g = f["geometry"]
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            r = np.array(poly[0], float)
            if key == "padokia" and r[:, 0].max() > 60: continue
            if key == "begerosse" and r[:, 1].max() < -42: continue  # keep Tasmania? drop far south bits
            groups.setdefault(key, []).append((r, merc(r, key)))
    return groups

def area_centroid(rings):
    A = cx = cy = 0.0
    for r in rings:
        x, y = r[:, 0], r[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1)
        c = x * y1 - x1 * y; a = c.sum() / 2
        if abs(a) < 1e-12: continue
        A += abs(a); cx += abs(a) * ((x + x1) * c).sum() / (6 * a); cy += abs(a) * ((y + y1) * c).sum() / (6 * a)
    return np.array([cx / A, cy / A])

def apply(rings, c0, tx, ty, ang, mir, sc):
    """Mercator rings -> map px. y grows downward in px."""
    a = math.radians(ang); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    out = []
    for r in rings:
        p = r - c0
        if mir: p[:, 1] *= -1
        p = p @ R.T * sc
        out.append(np.c_[tx + p[:, 0], ty - p[:, 1]])
    return out

def raster(rings):
    im = Image.new("1", (W, H)); d = ImageDraw.Draw(im)
    for r in rings:
        if len(r) > 2: d.polygon([tuple(v) for v in r], fill=1)
    return np.array(im)

def _shift_and(m, op):
    g = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        h = np.roll(np.roll(m, dy, 0), dx, 1)
        g = (g & h) if op == "and" else (g | h)
    return g

def opened(m, k=2):
    for _ in range(k): m = _shift_and(m, "and")
    for _ in range(k): m = _shift_and(m, "or")
    return m & ref

def component(seeds):
    base = OPENED
    m = np.zeros_like(ref)
    for x, y in seeds: m[y, x] = base[y, x]
    while True:
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        g &= base
        if (g == m).all(): return m
        m = g

def target_of(key):
    if key in SEEDS: return component(SEEDS[key])
    m = np.zeros_like(ref)
    for x0, y0, x1, y1 in ([BOX[key]] if key not in BOXES else BOXES[key]): m[y0:y1, x0:x1] = ref[y0:y1, x0:x1]
    for k in EXCLUDE.get(key, ()): m &= ~component(SEEDS[k])
    return m

OPENED = opened(ref)
SEEDS = {"padokia": [(150, 70), (238, 75)], "south": [(75, 150)]}
BOXES = {"azia": [(320, 90, 570, 388), (350, 28, 570, 90)]}
EXCLUDE = {"japan": ("south", "padokia")}

ANG0 = 0
def fit(key, rings_m, mirrors, angs):
    global ANG0
    angs = list(angs); ANG0 = angs[len(angs) // 2]
    target = target_of(key)
    ys, xs = np.nonzero(target); tcx, tcy = xs.mean(), ys.mean()
    c0 = area_centroid(rings_m)
    s0 = math.sqrt(target.sum() / max(1, raster(apply(rings_m, c0, tcx, tcy, 0, False, 1)).sum()))
    def score(tx, ty, ang, mir, sc):
        m = raster(apply(rings_m, c0, tx, ty, ang, mir, sc))
        return (m & target).sum() / max(1, (m | target).sum()), m
    def recentre(tx, ty, ang, mir, sc):
        for _ in range(2):
            _, m = score(tx, ty, ang, mir, sc)
            if not m.any(): break
            yy, xx = np.nonzero(m); tx += tcx - xx.mean(); ty += tcy - yy.mean()
        return tx, ty
    best = (-1, None)
    for mir in mirrors:
        for ang in angs:
            for sc in (s0 * .9, s0, s0 * 1.1):
                tx, ty = recentre(tcx, tcy, ang, mir, sc)
                v, _ = score(tx, ty, ang, mir, sc)
                if v > best[0]: best = (v, [tx, ty, ang, mir, sc])
    v, (tx, ty, ang, mir, sc) = best
    st = {"tx": 3.0, "ty": 3.0, "ang": 3.0, "sc": .04 * s0}
    while st["tx"] >= .25:
        improved = False
        for k in st:
            for sg in (1, -1):
                c = dict(tx=tx, ty=ty, ang=ang, sc=sc); c[k] += sg * st[k]
                if abs(((c["ang"] - ANG0 + 180) % 360) - 180) > 45: continue
                nv, _ = score(c["tx"], c["ty"], c["ang"], mir, c["sc"])
                if nv > v: v, tx, ty, ang, sc = nv, c["tx"], c["ty"], c["ang"], c["sc"]; improved = True
        if not improved: st = {k: s / 2 for k, s in st.items()}
    return dict(tx=float(tx), ty=float(ty), ang=float(ang % 360), mirror=mir, scale=float(sc), iou=float(v),
                c0=[float(c0[0]), float(c0[1])])

if __name__ == "__main__":
    res = {}
    for key in BOX:
      best = None
      for kind in ("merc", "miller", "eq"):
        PROJ[key] = kind
        groups = load(SRC)
        rings_m = [m for _, m in groups[key]]
        if FREE:
            r = fit(key, rings_m, (False, True), range(0, 360, 6))
        else:
            mir, a0 = GUESS[key]
            r = fit(key, rings_m, (mir,), range(a0 - 30, a0 + 31, 3))
        r["proj"] = kind
        print("  ", key, kind, round(r["iou"], 3), flush=True)
        if not best or r["iou"] > best["iou"]: best = r
      res[key] = r = best
      if True:
        print(key, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "c0"}, flush=True)
    json.dump(res, open("fit2d.json", "w"), indent=1)
