#!/usr/bin/env python3
"""Shared pieces for the subnational map option previews.

Geometry, centroids, tile-grid layouts and region groupings -- everything the
five visual options need that is not specific to one country.
"""
import json, os, sys
sys.path.insert(0, '.')
from _geo_albers import decode, decode_geojson, albers_usa, albers_china, path
import _tfr_palette as PAL

SC = os.environ.get('SCRATCH', '.')

# ---------------------------------------------------------------- geometry
def ring_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
        a += x1*y2 - x2*y1
    return abs(a)/2.0

def largest_ring(rings, pick, clip=None):
    """The projected points of the biggest ring -- the one worth labelling."""
    best, barea = None, -1.0
    for r in rings:
        if len(r) < 3: continue
        clon = sum(p[0] for p in r)/len(r); clat = sum(p[1] for p in r)/len(r)
        proj = pick(clon, clat) or pick(r[0][0], r[0][1])
        if proj is None: continue
        pts = [proj(lon, lat) for lon, lat in r]
        if clip:
            w, h = clip
            cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
            if not (-8 <= cx <= w+8 and -8 <= cy <= h+8): continue
        a = ring_area(pts)
        if a > barea: barea, best = a, pts
    return best


def centroid(rings, pick, clip=None):
    """Projected centroid of the largest ring -- where a label belongs."""
    best = largest_ring(rings, pick, clip)
    if best is None: return None
    # area-weighted centroid of that ring
    cx = cy = a2 = 0.0
    for i in range(len(best)):
        x1, y1 = best[i]; x2, y2 = best[(i+1) % len(best)]
        cr = x1*y2 - x2*y1
        a2 += cr; cx += (x1+x2)*cr; cy += (y1+y2)*cr
    if abs(a2) < 1e-9:
        return (sum(p[0] for p in best)/len(best), sum(p[1] for p in best)/len(best))
    return (cx/(3*a2), cy/(3*a2))

def box(rings, pick, clip=None):
    """Width and height of the labelled ring, in projected units. A label is
    only drawn in place if it fits inside the shape it names."""
    best = largest_ring(rings, pick, clip)
    if best is None: return (0.0, 0.0)
    xs = [p[0] for p in best]; ys = [p[1] for p in best]
    return (max(xs)-min(xs), max(ys)-min(ys))


# ------------------------------------------------------------------ US geo
def us_shapes(W=975.0, H=610.0):
    pick, *_ = albers_usa(W, H)
    topo = json.load(open(os.path.join(SC, 'us-states-10m.json')))
    out = {}
    for fid, props, rings in decode(topo, 'states'):
        d = path(rings, pick, clip=(W, H))
        if not d: continue
        out[fid] = {'d': d, 'c': centroid(rings, pick, clip=(W, H)),
                    'box': box(rings, pick, clip=(W, H))}
    return out

# --------------------------------------------------------------- China geo
def cn_shapes(W=900.0, H=740.0):
    """Keyed by the NBS province name. Natural Earth uses its own spellings
    (Xizang, Inner Mongol), so the alias table in china_provinces.json resolves
    them -- the same table the live China map uses."""
    pick, _ = albers_china(W, H)
    geo = json.load(open(os.path.join(SC, 'ne_admin1.geojson')))
    alias = {}
    for pr in json.load(open('china_provinces.json'))['provinces']:
        alias[pr['name']] = pr['name']
        for a in pr['aliases']: alias[a] = pr['name']
    out = {}
    for nm, rings in decode_geojson(geo, 'China'):
        key = alias.get(nm)
        if not key: continue
        d = path(rings, pick, clip=(W, H))
        if not d: continue
        out[key] = {'d': d, 'c': centroid(rings, pick, clip=(W, H)),
                    'box': box(rings, pick, clip=(W, H))}
    return out

# ------------------------------------------------------- tile grid: the US
# The standard US state tile grid: geographically arranged, every state the
# same size, so Rhode Island and DC are as visible as Texas.
US_TILES = {
 'AK':(0,0), 'ME':(0,10),
 'VT':(1,8), 'NH':(1,9),
 'WA':(2,1),'ID':(2,2),'MT':(2,3),'ND':(2,4),'MN':(2,5),'IL':(2,6),'WI':(2,7),'MI':(2,8),'NY':(2,9),'MA':(2,10),
 'OR':(3,1),'NV':(3,2),'WY':(3,3),'SD':(3,4),'IA':(3,5),'IN':(3,6),'OH':(3,7),'PA':(3,8),'NJ':(3,9),'CT':(3,10),
 'CA':(4,1),'UT':(4,2),'CO':(4,3),'NE':(4,4),'MO':(4,5),'KY':(4,6),'WV':(4,7),'VA':(4,8),'MD':(4,9),'RI':(4,10),
 'AZ':(5,2),'NM':(5,3),'KS':(5,4),'AR':(5,5),'TN':(5,6),'NC':(5,7),'SC':(5,8),'DE':(5,9),'DC':(5,10),
 'OK':(6,4),'LA':(6,5),'MS':(6,6),'AL':(6,7),'GA':(6,8),
 'HI':(7,1),'TX':(7,4),'FL':(7,8),
}
# Census region for each state -- the grouping the NCHS itself reports by
US_REGION = {}
for _r, _ss in {
 'Northeast': 'CT ME MA NH RI VT NJ NY PA',
 'Midwest':   'IL IN MI OH WI IA KS MN MO NE ND SD',
 'South':     'DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX',
 'West':      'AZ CO ID MT NV NM UT WY AK CA HI OR WA',
}.items():
    for _s in _ss.split(): US_REGION[_s] = _r
US_REGION_ORDER = ['Northeast', 'Midwest', 'South', 'West']

# -------------------------------------------------- tile grid: the provinces
CN_ABBR = {
 'Beijing':'BJ','Tianjin':'TJ','Hebei':'HEB','Shanxi':'SX','Inner Mongolia':'NM',
 'Liaoning':'LN','Jilin':'JL','Heilongjiang':'HL','Shanghai':'SH','Jiangsu':'JS',
 'Zhejiang':'ZJ','Anhui':'AH','Fujian':'FJ','Jiangxi':'JX','Shandong':'SD',
 'Henan':'HEN','Hubei':'HB','Hunan':'HN','Guangdong':'GD','Guangxi':'GX',
 'Hainan':'HI','Chongqing':'CQ','Sichuan':'SC','Guizhou':'GZ','Yunnan':'YN',
 'Tibet':'XZ','Shaanxi':'SN','Gansu':'GS','Qinghai':'QH','Ningxia':'NX','Xinjiang':'XJ',
}
CN_TILES = {
 'Heilongjiang':(0,4),
 'Jilin':(1,3),
 'Inner Mongolia':(2,2),'Liaoning':(2,3),
 'Xinjiang':(3,0),'Gansu':(3,1),'Hebei':(3,3),'Beijing':(3,4),'Tianjin':(3,5),
 'Qinghai':(4,0),'Ningxia':(4,1),'Shanxi':(4,2),'Shandong':(4,4),
 'Tibet':(5,0),'Shaanxi':(5,1),'Henan':(5,2),'Jiangsu':(5,3),'Shanghai':(5,4),
 'Sichuan':(6,1),'Hubei':(6,2),'Anhui':(6,3),'Zhejiang':(6,4),
 'Chongqing':(7,0),'Guizhou':(7,1),'Hunan':(7,2),'Jiangxi':(7,3),'Fujian':(7,4),
 'Yunnan':(8,1),'Guangxi':(8,2),'Guangdong':(8,3),
 'Hainan':(9,3),
}
CN_REGION_ORDER = ['Northeast','North','East','Central','South','Southwest','Northwest']
