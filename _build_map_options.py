#!/usr/bin/env python3
"""public/preview-map-us/ and public/preview-map-cn/ -- five visual options each.

Same five approaches on both maps, so they can be judged against each other and
whichever wins can be applied to both. Every option carries per-area detail;
none of them needs a hover to be readable.
All static: geometry projected server-side, no d3, no topojson at runtime.
"""
import json, os, sys, datetime
sys.path.insert(0, '.')
import _map_viz as M
import _tfr_palette as PAL

fill, tcol = PAL.fill, PAL.text
ONSW = {c: on for _lo, _hi, c, _l, on, _tx in PAL.BANDS}   # label colour on a fill

# ======================================================================= CSS
CSS = """
:root{--page:#efe6d3;--card:#fffdf8;--ink:#0c1a33;--body:#33405a;--muted:#8a7f66;
 --line:rgba(12,26,51,.13);--gold:#a9781e}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--page);color:var(--body);font-family:'Manrope',system-ui,sans-serif;
 font-size:15px;line-height:1.55}
.wrap{max-width:1180px;margin:0 auto;padding:34px 22px 80px}
.ey{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.18em;
 text-transform:uppercase;color:var(--gold)}
h1{font-family:'Newsreader',serif;font-size:clamp(1.9rem,4.4vw,2.7rem);font-weight:600;
 color:var(--ink);margin:10px 0 9px;letter-spacing:-.018em;line-height:1.14}
.lede{max-width:68ch;font-size:1.02rem}
.opt{background:var(--card);border:1px solid var(--line);border-radius:16px;
 padding:22px 22px 20px;margin-top:30px}
.onum{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.16em;
 text-transform:uppercase;color:var(--gold);font-weight:700}
.oh{font-family:'Newsreader',serif;font-size:1.5rem;font-weight:600;color:var(--ink);margin:5px 0 5px}
.os{font-size:.9rem;color:var(--body);max-width:74ch;margin-bottom:5px}
.ow{font-size:.82rem;color:var(--muted);max-width:74ch;margin-bottom:16px}
.ow b{color:var(--body)}
svg.map{width:100%;height:auto;display:block}
.lgrow{display:flex;gap:15px;flex-wrap:wrap;margin-top:13px;padding-top:12px;
 border-top:1px solid var(--line);font-family:'JetBrains Mono',monospace;font-size:.6rem;
 letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.lg i{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px;
 vertical-align:-2px;box-shadow:inset 0 0 0 1px rgba(12,26,51,.22)}
/* 02 tile grid */
.tg{display:grid;gap:5px;grid-auto-rows:1fr}
.tgc{border-radius:7px;padding:7px 6px 6px;min-height:62px;display:flex;flex-direction:column;
 justify-content:space-between;position:relative;overflow:hidden}
.tgc .ab{font-family:'JetBrains Mono',monospace;font-size:.62rem;font-weight:700;letter-spacing:.05em;opacity:.92}
.tgc .vl{font-family:'JetBrains Mono',monospace;font-size:1.02rem;font-weight:700;
 font-variant-numeric:tabular-nums;line-height:1}
.tgc .mb{height:3px;border-radius:2px;background:rgba(255,255,255,.34);margin-top:4px}
.tgc .mb i{display:block;height:3px;border-radius:2px;background:currentColor;opacity:.85}
.tgc .dg{position:absolute;top:5px;right:6px;font-size:.6rem;opacity:.8}
/* 03 distribution rows */
.dist{position:relative;padding:4px 0 2px}
.drow{display:grid;grid-template-columns:118px 1fr;gap:10px;align-items:center;
 border-top:1px solid rgba(12,26,51,.07);padding:9px 0}
.drow:first-child{border-top:0}
.dlab{font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.1em;
 text-transform:uppercase;color:var(--muted);text-align:right}
.dlab b{display:block;font-size:.78rem;letter-spacing:0;text-transform:none;color:var(--ink)}
.axis{font-family:'JetBrains Mono',monospace;font-size:.58rem;color:var(--muted)}
/* 04 small multiples */
.sm{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.smc{border:1px solid var(--line);border-radius:12px;padding:11px 12px 8px;background:#fffefb}
.smc .st{font-family:'JetBrains Mono',monospace;font-size:.58rem;letter-spacing:.1em;
 text-transform:uppercase;color:var(--muted)}
.smc .sv{font-family:'Newsreader',serif;font-size:1.12rem;font-weight:600;color:var(--ink);margin:1px 0 2px}
.smc .sn{font-size:.76rem;color:var(--muted);min-height:2.4em}
.smc svg{margin-top:5px}
/* 05 map + rail */
.split{display:grid;grid-template-columns:1fr 330px;gap:18px;align-items:start}
.rail{max-height:620px;overflow-y:auto;border:1px solid var(--line);border-radius:12px;background:#fffefb}
.ri{display:grid;grid-template-columns:30px 1fr auto;gap:9px;align-items:center;padding:8px 11px;
 border-bottom:1px solid rgba(12,26,51,.06);cursor:default}
.ri:last-child{border-bottom:0}
.ri.on{background:rgba(169,120,30,.1)}
.ri .sw{width:12px;height:26px;border-radius:3px}
.ri .nm{font-weight:600;color:var(--ink);font-size:.85rem;line-height:1.2}
.ri .mt{font-family:'JetBrains Mono',monospace;font-size:.58rem;color:var(--muted);letter-spacing:.04em}
.ri .vv{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:.98rem;
 font-variant-numeric:tabular-nums}
.pv,.stx{transition:opacity .1s}
.dim{opacity:.26}
.hl{stroke:#0c1a33!important;stroke-width:1.8!important}
.foot{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);font-size:.8rem;color:var(--muted)}
.foot a{color:var(--gold)}
.nav{display:flex;gap:9px;flex-wrap:wrap;margin:20px 0 4px}
.nav a{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.1em;text-transform:uppercase;
 color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;
 padding:7px 11px;text-decoration:none;font-weight:700}
.nav a:hover{border-color:var(--gold);color:var(--gold)}
@media(max-width:900px){.split{grid-template-columns:1fr}.rail{max-height:420px}
 .sm{grid-template-columns:1fr}}
"""

HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%(title)s</title>
<meta name="robots" content="noindex,nofollow">
<meta name="description" content="%(desc)s">
<link rel="icon" href="/favicon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&family=Manrope:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>%(css)s</style></head><body><div class="wrap">
"""

# =========================================================== option builders
def opt01(areas, shapes, keyf, abbrf, stack, vb, dims, note):
    """Labelled in place: no hover needed, every value printed on the map."""
    W, H = dims
    body, lines, boxes = [], [], []
    sx, sy, dy = W + 24, 34, 31
    for a in areas:
        sh = shapes.get(keyf(a))
        if not sh: continue
        f = fill(a['tfr'])
        body.append(f'<path d="{sh["d"]}" fill="{f}" stroke="#efe6d3" stroke-width="0.8"/>')
    for a in areas:
        sh = shapes.get(keyf(a)); 
        if not sh or not sh['c']: continue
        cx, cy = sh['c']; f = fill(a['tfr']); on = ONSW[f]; ab = abbrf(a)
        if ab in stack:
            lines.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{sx-5:.1f}" y2="{sy+9:.1f}" '
                         f'stroke="rgba(12,26,51,.4)" stroke-width="0.9"/>')
            boxes.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="118" height="22" rx="5" fill="{f}"/>'
                         f'<text x="{sx+7:.1f}" y="{sy+15:.1f}" fill="{on}" font-size="12.5" '
                         f'font-family="JetBrains Mono,monospace" font-weight="700">{ab}</text>'
                         f'<text x="{sx+111:.1f}" y="{sy+15:.1f}" fill="{on}" font-size="12.5" '
                         f'text-anchor="end" font-family="JetBrains Mono,monospace" '
                         f'font-weight="700">{a["tfr"]:.2f}</text>')
            sy += dy
        else:
            body.append(
             f'<text x="{cx:.1f}" y="{cy-1:.1f}" fill="{on}" font-size="11.5" text-anchor="middle" '
             f'font-family="JetBrains Mono,monospace" font-weight="700">{ab}</text>'
             f'<text x="{cx:.1f}" y="{cy+11:.1f}" fill="{on}" font-size="11" text-anchor="middle" '
             f'font-family="JetBrains Mono,monospace">{a["tfr"]:.2f}</text>')
    return (f'<div class="opt"><div class="onum">Option 01</div>'
            f'<div class="oh">Labelled in place</div>'
            f'<div class="os">Every value printed on the map itself. Nothing is hidden behind a '
            f'hover, so it works on paper, in a screenshot and for a reader who never moves '
            f'the mouse.</div><div class="ow">{note}</div>'
            f'<svg class="map" viewBox="{vb}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="Choropleth with every area labelled with its fertility rate">'
            f'{"".join(body)}{"".join(lines)}{"".join(boxes)}</svg>'
            f'<div class="lgrow">{PAL.legend()}</div></div>')


def opt02(areas, tiles, abbrf, keyf, metaf, cols, note):
    """Tile grid: one equal square per area, geographically arranged."""
    cells = []
    for a in areas:
        pos = tiles.get(keyf(a))
        if not pos: continue
        r, c = pos; f = fill(a['tfr']); on = ONSW[f]
        cells.append(
         f'<div class="tgc" style="grid-row:{r+1};grid-column:{c+1};background:{f};color:{on}" '
         f'title="{a["name"]}: {a["tfr"]:.2f}">'
         f'<div class="ab">{abbrf(a)}</div>'
         f'<div><div class="vl">{a["tfr"]:.2f}</div>'
         f'<div class="mb"><i style="width:{min(100, a["tfr"]/2.1*100):.0f}%"></i></div></div>'
         f'{metaf(a, on)}</div>')
    return (f'<div class="opt"><div class="onum">Option 02</div>'
            f'<div class="oh">Tile grid</div>'
            f'<div class="os">One equal square per area, laid out geographically. The real map '
            f'gives the most ink to the emptiest places; this gives every jurisdiction the same '
            f'space, so the small dense ones are as visible as the big empty ones.</div>'
            f'<div class="ow">{note}</div>'
            f'<div class="tg" style="grid-template-columns:repeat({cols},minmax(0,1fr))">'
            f'{"".join(cells)}</div>'
            f'<div class="lgrow">{PAL.legend()}</div></div>')


# a dot plus its two lines of label needs this much room before the next one
LANE_GAP = 62.0
LANE_H   = 30.0
N_LANES  = 7

def opt03(areas, groups, order, abbrf, groupf, note, lo=None, hi=None):
    """Distribution rows: a shared axis per region, every area a labelled dot.

    The axis is fitted to the data rather than to a round 0-2.5, because on a
    fixed wide axis every area in either country lands in the right-hand third
    and the labels pile up. Replacement stays on the axis either way."""
    vals = [a['tfr'] for a in areas]
    if lo is None: lo = max(0.0, min(vals) - 0.08)
    if hi is None: hi = max(2.16, max(vals) + 0.08)
    W = 1000.0
    def X(t): return (t - lo) / (hi - lo) * W
    rows = []
    for g in order:
        mem = sorted([a for a in areas if groupf(a) == g], key=lambda r: r['tfr'])
        if not mem: continue
        # greedy lane packing: a dot drops into the first lane whose last dot is
        # far enough left that the two labels cannot touch
        lanes = [[] for _ in range(N_LANES)]
        last = [-1e9]*N_LANES
        for a in mem:
            x = X(a['tfr'])
            for i in range(N_LANES):
                if x - last[i] > LANE_GAP:
                    lanes[i].append((x, a)); last[i] = x; break
            else:
                j = min(range(N_LANES), key=lambda i: last[i])
                lanes[j].append((x, a)); last[j] = x
        lanes = [L for L in lanes if L]
        nl = len(lanes)
        h = 20 + nl*LANE_H
        marks = [f'<line x1="{X(2.1):.1f}" y1="0" x2="{X(2.1):.1f}" y2="{h}" '
                 f'stroke="#2f7d5e" stroke-width="1.4" stroke-dasharray="4 3"/>']
        for li, L in enumerate(lanes):
            y = 16 + li*LANE_H
            for x, a in L:
                f = fill(a['tfr'])
                marks.append(
                 f'<circle cx="{x:.1f}" cy="{y}" r="6.5" fill="{f}" stroke="#fffdf8" stroke-width="1.4"/>'
                 f'<text x="{x:.1f}" y="{y-10}" font-size="10.5" text-anchor="middle" '
                 f'font-family="JetBrains Mono,monospace">'
                 f'<tspan fill="#0c1a33" font-weight="700">{abbrf(a)}</tspan>'
                 f'<tspan fill="#8a7f66"> {a["tfr"]:.2f}</tspan></text>')
        rows.append(
         f'<div class="drow"><div class="dlab"><b>{g}</b>{len(mem)} areas &middot; '
         f'{min(r["tfr"] for r in mem):.2f}&ndash;{max(r["tfr"] for r in mem):.2f}</div>'
         f'<svg viewBox="0 -10 {W:.0f} {h+24}" xmlns="http://www.w3.org/2000/svg" '
         f'style="width:100%;height:auto;overflow:visible" role="img" '
         f'aria-label="{g}: fertility rates from {min(r["tfr"] for r in mem):.2f} to '
         f'{max(r["tfr"] for r in mem):.2f}">{"".join(marks)}</svg></div>')
    tvals = [t for t in (0.5, 0.6, 0.8, 1.0, 1.1, 1.2, 1.4, 1.6, 1.7, 1.8, 2.0, 2.1)
             if lo <= t <= hi]
    ticks = ''.join(
     f'<span style="position:absolute;left:{X(t)/W*100:.2f}%;transform:translateX(-50%);'
     f'{"color:#2f7d5e;font-weight:700" if abs(t-2.1)<1e-9 else ""}">{t:.1f}</span>'
     for t in tvals)
    return (f'<div class="opt"><div class="onum">Option 03</div>'
            f'<div class="oh">Distribution by region</div>'
            f'<div class="os">The thing a choropleth cannot show: how tightly the values cluster, '
            f'and how far apart the regions really are. One shared axis, one dot per area, the '
            f'dashed green line at replacement.</div><div class="ow">{note}</div>'
            f'{"".join(rows)}'
            f'<div class="drow" style="border-top:1px solid var(--line)"><div class="dlab">Births per woman</div>'
            f'<div class="axis" style="position:relative;height:1.2em">{ticks}</div></div></div>')


def opt04(areas, shapes, keyf, vb, note):
    """Band small multiples: the geography of each fertility level, separately."""
    cards = []
    for lo, hi, c, lbl, _on, _tx in PAL.BANDS:
        mem = [a for a in areas if lo <= a['tfr'] < hi]
        base = ''.join(f'<path d="{shapes[keyf(a)]["d"]}" fill="#e6dcc6" stroke="#fffdf8" '
                       f'stroke-width="0.7"/>' for a in areas if keyf(a) in shapes)
        on = ''.join(f'<path d="{shapes[keyf(a)]["d"]}" fill="{c}" stroke="#fffdf8" '
                     f'stroke-width="0.7"/>' for a in mem if keyf(a) in shapes)
        names = ', '.join(a['name'] for a in sorted(mem, key=lambda r: -r['tfr'])[:6])
        if len(mem) > 6: names += f', +{len(mem)-6} more'
        cards.append(
         f'<div class="smc"><div class="st">{lbl}</div>'
         f'<div class="sv">{len(mem)} <span style="font-size:.8rem;color:#8a7f66">'
         f'{"area" if len(mem)==1 else "areas"}</span></div>'
         f'<div class="sn">{names or "&mdash; none &mdash;"}</div>'
         f'<svg viewBox="{vb}" xmlns="http://www.w3.org/2000/svg" style="width:100%;height:auto" '
         f'role="img" aria-label="{len(mem)} areas in the band {lbl}">{base}{on}</svg></div>')
    return (f'<div class="opt"><div class="onum">Option 04</div>'
            f'<div class="oh">One map per band</div>'
            f'<div class="os">Six small maps instead of one busy one. Each shows only the areas at '
            f'that level, which turns the question from &ldquo;what colour is this place&rdquo; into '
            f'&ldquo;where is this level&rdquo; &mdash; and an empty panel is itself the finding.</div>'
            f'<div class="ow">{note}</div><div class="sm">{"".join(cards)}</div></div>')


def opt05(areas, shapes, keyf, abbrf, railf, vb, note):
    """Map plus a synced rail carrying the full detail for every area."""
    paths = []
    for a in areas:
        sh = shapes.get(keyf(a))
        if not sh: continue
        paths.append(f'<path class="pv" id="sh-{abbrf(a)}" d="{sh["d"]}" fill="{fill(a["tfr"])}" '
                     f'stroke="#efe6d3" stroke-width="0.8" data-k="{abbrf(a)}" tabindex="0" '
                     f'role="img" aria-label="{a["name"]}: {a["tfr"]:.2f} births per woman"/>')
    items = ''.join(railf(a) for a in sorted(areas, key=lambda r: -r['tfr']))
    return (f'<div class="opt"><div class="onum">Option 05</div>'
            f'<div class="oh">Map and detail rail, linked</div>'
            f'<div class="os">The map answers &ldquo;where&rdquo;; the rail answers &ldquo;what '
            f'exactly&rdquo;. Every area is listed with its full detail, and pointing at either '
            f'side highlights the other &mdash; so the detail is always reachable without a '
            f'tooltip you have to chase.</div><div class="ow">{note}</div>'
            f'<div class="split"><div><svg class="map" viewBox="{vb}" '
            f'xmlns="http://www.w3.org/2000/svg">{"".join(paths)}</svg>'
            f'<div class="lgrow">{PAL.legend()}</div></div>'
            f'<div class="rail" id="rail">{items}</div></div></div>')


SYNC_JS = """<script>
(function(){
 var rail=document.getElementById('rail'); if(!rail) return;
 var items={}, shapes={};
 rail.querySelectorAll('.ri').forEach(function(n){ items[n.dataset.k]=n; });
 document.querySelectorAll('.pv[data-k]').forEach(function(n){ shapes[n.dataset.k]=n; });
 function set(k){
  Object.keys(shapes).forEach(function(j){
   shapes[j].classList.toggle('dim', !!k && j!==k);
   shapes[j].classList.toggle('hl', j===k);
  });
  Object.keys(items).forEach(function(j){ items[j].classList.toggle('on', j===k); });
  if(k && items[k]) items[k].scrollIntoView({block:'nearest'});
 }
 Object.keys(shapes).forEach(function(k){
  shapes[k].addEventListener('mouseenter',function(){set(k)});
  shapes[k].addEventListener('focus',function(){set(k)});
  shapes[k].addEventListener('blur',function(){set(null)});
 });
 Object.keys(items).forEach(function(k){
  items[k].addEventListener('mouseenter',function(){set(k)});
 });
 document.querySelector('.split').addEventListener('mouseleave',function(){set(null)});
})();
</script>"""


# ============================================================== US assembly
def build_us():
    D = json.load(open('us_state_tfr.json'))
    YEAR, NAT = D['year'], D['national_tfr']
    areas = [v for v in D['areas'].values() if not v['territory']]
    terr  = sorted((v for v in D['areas'].values() if v['territory']), key=lambda r: -r['tfr'])
    W, H = 975.0, 610.0
    shapes = M.us_shapes(W, H)
    assert len(shapes) == 51, f'expected 51 US shapes, got {len(shapes)}'
    rank = {a['usps']: i for i, a in enumerate(sorted(areas, key=lambda r: -r['tfr']), 1)}
    AG = ['15-19', '20-24', '25-29', '30-34', '35-39', '40-44']

    keyf   = lambda a: a['fips']
    abbrf  = lambda a: a['usps']
    def metaf(a, on):
        return f'<div class="dg" style="color:{on}">{rank[a["usps"]]}</div>'
    def railf(a):
        asf = a['asfr']
        pk = max(AG, key=lambda g: asf.get(g) or 0)
        mx = max((asf.get(g) or 0) for g in AG) or 1
        spark = ''.join(
          f'<i style="display:inline-block;width:7px;height:{3+(asf.get(g) or 0)/mx*17:.0f}px;'
          f'background:{fill(a["tfr"])};opacity:{.45 if g!=pk else 1};margin-right:2px;'
          f'vertical-align:bottom;border-radius:1px"></i>' for g in AG)
        return (f'<div class="ri" data-k="{a["usps"]}">'
                f'<div class="sw" style="background:{fill(a["tfr"])}"></div>'
                f'<div><div class="nm">{a["name"]}</div>'
                f'<div class="mt">#{rank[a["usps"]]} &middot; peak {pk.replace("-","&ndash;")} '
                f'&middot; GFR {a["gfr"]:.1f}</div>'
                f'<div style="margin-top:3px;line-height:0">{spark}</div></div>'
                f'<div class="vv" style="color:{tcol(a["tfr"])}">{a["tfr"]:.2f}</div></div>')

    n01 = ('<b>Reads well</b> because US postal codes are two letters and universally known. '
           'The nine small northeastern and mid-Atlantic jurisdictions cannot hold a label, so '
           'they are stacked at the right on leader lines &mdash; which has the side benefit of '
           'putting the District of Columbia, the lowest in the country, where it cannot be missed.')
    n02 = ('<b>The honest layout for this data.</b> On the real map the eye is pulled to Montana '
           'and Wyoming, which between them hold fewer people than Brooklyn. Here the corner '
           'number is the national rank, so the ordering is readable without a separate table. '
           'Loses the coastlines, which some readers will miss.')
    n03 = ('<b>Shows what the choropleth hides.</b> The South spans almost the whole national '
           'range on its own, while the Northeast sits in a tight block near the bottom &mdash; '
           'two facts that no map of colours can convey. Dots drop into up to six lanes '
           'so labels never overlap.')
    n04 = ('<b>Three of the six panels are empty, and that is the point.</b> Nothing in the United '
           'States is above replacement and nothing is below 0.80 &mdash; the entire country fits '
           'in three bands. An empty panel states that more plainly than a legend can.')
    n05 = ('<b>Richest per-area detail of the five.</b> The small bars are the age profile of '
           'fertility &mdash; 15&ndash;19 through 40&ndash;44 &mdash; with the peak group solid, '
           'so you can see at a glance that Utah&rsquo;s births come earlier than '
           'Massachusetts&rsquo;. Needs a pointer, so it is the weakest of the five on a phone.')

    opts = [
      opt01(areas, shapes, keyf, abbrf,
            {'VT','NH','MA','RI','CT','NJ','DE','MD','DC'}, '-6 -22 1140 640', (W, H), n01),
      opt02(areas, M.US_TILES, abbrf, abbrf, metaf, 11, n02),
      opt03(areas, None, M.US_REGION_ORDER, abbrf, lambda a: M.US_REGION[a['usps']], n03),
      opt04(areas, shapes, keyf, '-6 -22 988 640', n04),
      opt05(areas, shapes, keyf, abbrf, railf, '-6 -22 988 640', n05),
    ]
    tz = ', '.join(f'{t["name"]} {t["tfr"]:.2f}' for t in terr)
    head = HEAD % {'title': f'Five ways to draw the US fertility map | Demoria Research',
                   'desc': 'Five visual options for the US state fertility map.',
                   'css': CSS}
    html = (head +
      f'<div class="ey">Demoria Research &middot; preview &middot; not published</div>'
      f'<h1>Five ways to draw the US map</h1>'
      f'<p class="lede">The same data &mdash; total fertility rate for all fifty states and the '
      f'District of Columbia, {YEAR}, national average {NAT:.2f} &mdash; drawn five different ways. '
      f'Same colour scale throughout, the one now shared with the China map. Each option says '
      f'underneath what it is good at and what it costs.</p>'
      f'<div class="ow" style="max-width:68ch;margin-top:12px"><b>Decided:</b> 01 and 05 '
      f'were combined &mdash; labels printed in place, plus the linked sidebar &mdash; and '
      f'that is what is now on the <a href="/maps/us-states/">live page</a>. The colour '
      f'scale was also rebuilt finer; these previews use the new one.</div>'
      f'<div class="nav"><a href="/preview-map-cn/">China options &rarr;</a>'
      f'<a href="/maps/us-states/">Current live page</a></div>'
      + ''.join(opts) +
      f'<div class="foot">Territories sit outside the Albers projection and outside the tile grid, '
      f'so they are not in any of the five: {tz}. Puerto Rico would be the only area in the '
      f'0.80&ndash;1.10 band and the two Pacific territories the only ones above replacement. '
      f'Source: NCHS NVSR Vol. 74 No. 1, Table 8. Built {datetime.date.today().isoformat()}. '
      f'<a href="/maps/us-states/">Live US map</a> &middot; <a href="/#view=insights">Insights</a>'
      f'</div></div>' + SYNC_JS + '</body></html>')
    os.makedirs('public/preview-map-us', exist_ok=True)
    open('public/preview-map-us/index.html', 'w', encoding='utf-8').write(html)
    return html, len(areas)


# =========================================================== China assembly
def build_cn():
    D   = json.load(open('china_provinces.json'))
    DRE = json.load(open('china_tfr_dre.json'))
    base = {p['name']: p for p in D['provinces']}
    areas = []
    for nm, v in DRE['provinces'].items():
        b = base[nm]
        areas.append({'name': nm, 'ab': M.CN_ABBR[nm], 'tfr': v['tfr'], 'cbr': b['cbr'],
                      'cdr': b['cdr'], 'ngr': b['ngr'], 'pop_10k': b['pop_10k'],
                      'urban_pct': b['urban_pct'], 'region': v['region'],
                      'assumed': v['assumed_region']})
    W, H = 900.0, 740.0
    shapes = M.cn_shapes(W, H)
    assert len(shapes) == 31, f'expected 31 province shapes, got {len(shapes)}'
    rank = {a['ab']: i for i, a in enumerate(sorted(areas, key=lambda r: -r['tfr']), 1)}

    keyf  = lambda a: a['name']
    abbrf = lambda a: a['ab']
    def metaf(a, on):
        return (f'<div class="dg" style="color:{on}">{rank[a["ab"]]}'
                f'{"&dagger;" if a["assumed"] else ""}</div>')
    def railf(a):
        return (f'<div class="ri" data-k="{a["ab"]}">'
                f'<div class="sw" style="background:{fill(a["tfr"])}"></div>'
                f'<div><div class="nm">{a["name"]}'
                f'{"<sup>&dagger;</sup>" if a["assumed"] else ""}</div>'
                f'<div class="mt">{a["region"]} &middot; #{rank[a["ab"]]} &middot; '
                f'births {a["cbr"]:.1f} &middot; growth {a["ngr"]:+.1f}</div>'
                f'<div class="mt">{a["pop_10k"]/100:.1f}m &middot; {a["urban_pct"]:.0f}% urban</div></div>'
                f'<div class="vv" style="color:{tcol(a["tfr"])}">{a["tfr"]:.2f}</div></div>')

    DAG = ('<b>&dagger;</b> marks a province whose regional anchor is assumed rather than '
           'published &mdash; 12 of 31, across the North and East.')
    n01 = ('<b>Hardest of the five to label</b>, because Chinese province names have no settled '
           'two-letter code, so the abbreviations have to be invented and then explained. The five '
           'small eastern ones are stacked at the right. ' + DAG)
    n02 = ('<b>Best for the eastern seaboard.</b> On the real map Shanghai and Beijing are '
           'specks while Xinjiang and Tibet dominate &mdash; and the specks are where a sixth of '
           'the population lives. Equal tiles fix that. Corner number is the national rank. ' + DAG)
    n03 = ('<b>Makes the regional story the subject.</b> The Northeast sits alone at the bottom '
           'with no overlap at all against the Southwest, which is the single most important fact '
           'in Chinese demography and is invisible on a choropleth. It also exposes the estimate&rsquo;s '
           'structure honestly: provinces cluster by region because the age-structure correction is '
           'applied per region.')
    n04 = ('<b>Shows the floor.</b> Four provinces sit below 0.80 &mdash; a level no country on '
           'earth records nationally &mdash; and the replacement panel is empty, as it is for the '
           'United States. Two findings, no legend needed.')
    n05 = ('<b>Carries the most context per province</b>, which this map needs more than the US '
           'one: the estimate is only interpretable next to the published birth rate, the natural '
           'growth rate and the urban share it was derived alongside. ' + DAG)

    opts = [
      opt01(areas, shapes, keyf, abbrf, {'BJ','TJ','SH','HI','NX'}, '0 0 1060 740', (W, H), n01),
      opt02(areas, M.CN_TILES, abbrf, keyf, metaf, 6, n02),
      opt03(areas, None, M.CN_REGION_ORDER, abbrf, lambda a: a['region'], n03),
      opt04(areas, shapes, keyf, '0 0 900 740', n04),
      opt05(areas, shapes, keyf, abbrf, railf, '0 0 900 740', n05),
    ]
    ab = ' &middot; '.join(f'{v}&nbsp;{k}' for k, v in sorted(M.CN_ABBR.items(), key=lambda x: x[1]))
    head = HEAD % {'title': 'Five ways to draw the China fertility map | Demoria Research',
                   'desc': 'Five visual options for the China provincial fertility map.',
                   'css': CSS}
    html = (head +
      f'<div class="ey">Demoria Research &middot; preview &middot; not published</div>'
      f'<h1>Five ways to draw the China map</h1>'
      f'<p class="lede">The same data &mdash; the Demoria Research Estimation of total fertility '
      f'rate for all 31 provincial-level divisions, {D["year"]}, population-weighted national '
      f'{DRE["national_tfr"]:.2f} &mdash; drawn five different ways. Same colour scale as the US '
      f'map, so the two are directly comparable. Each option says underneath what it is good at '
      f'and what it costs.</p>'
      f'<div class="ow" style="max-width:68ch;margin-top:12px"><b>Decided:</b> 01 and 05 '
      f'were combined &mdash; labels printed in place, plus the linked sidebar &mdash; and '
      f'that is what is now on the <a href="/maps/china-provinces/">live page</a>. The colour '
      f'scale was also rebuilt finer; these previews use the new one.</div>'
      f'<div class="nav"><a href="/preview-map-us/">US options &rarr;</a>'
      f'<a href="/maps/china-provinces/">Current live page</a></div>'
      + ''.join(opts) +
      f'<div class="foot"><b>Abbreviations.</b> {ab}.<br><br>'
      f'Fertility here is a Demoria Research Estimation, not an NBS figure; the method and its '
      f'weaknesses are set out on the <a href="/maps/china-provinces/">live China page</a>. '
      f'Hong Kong, Macau and Taiwan are not in the NBS table and are not shown. '
      f'Source: NBS China Statistical Yearbook 2024 table 2-7. '
      f'Built {datetime.date.today().isoformat()}. '
      f'<a href="/#view=insights">Insights</a></div></div>' + SYNC_JS + '</body></html>')
    os.makedirs('public/preview-map-cn', exist_ok=True)
    open('public/preview-map-cn/index.html', 'w', encoding='utf-8').write(html)
    return html, len(areas)


if __name__ == '__main__':
    assert PAL.verify(verbose=False), 'palette failed its own checks'
    hu, nu = build_us()
    print(f'wrote public/preview-map-us/index.html ({len(hu):,} chars, {nu} areas)')
    hc, nc = build_cn()
    print(f'wrote public/preview-map-cn/index.html ({len(hc):,} chars, {nc} areas)')
