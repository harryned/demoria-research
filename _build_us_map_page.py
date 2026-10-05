#!/usr/bin/env python3
"""public/maps/us-states/index.html -- choropleth of US state TFR.

Static SVG projected server-side (no d3, no topojson at runtime), matching the
no-library pattern the cliffs and charts pages already use.
Data: us_state_tfr.json (NCHS NVSR Table 8). Geometry: us-atlas states-10m.
"""
import json, os, sys, datetime
sys.path.insert(0, '.')
from _geo_albers import decode, albers_usa, path
import _tfr_palette as PAL

SC = os.environ.get('SCRATCH', '.')
TOPO = os.path.join(SC, 'us-states-10m.json')
D = json.load(open('us_state_tfr.json'))
AREAS, YEAR, NAT = D['areas'], D['year'], D['national_tfr']

# The scale is shared with the China map and checked there -- see _tfr_palette.
# It replaces the old US-only breaks, which put 1.80-2.10 in a green band and so
# let states that are a fifth short of replacement read as healthy. Green now
# means 2.1 and above, which no state reaches.
assert PAL.verify(verbose=False), 'TFR palette failed its own contrast checks'
band, band_text, BANDS = PAL.fill, PAL.text, PAL.BANDS

by_fips = {v['fips']: v for v in AREAS.values()}
W,H = 975.0, 610.0
pick,_,_,_ = albers_usa(W,H)
topo = json.load(open(TOPO))

paths, labels = [], []
for fid, props, rings in decode(topo,'states'):
    d = path(rings, pick, clip=(W,H))
    if not d: continue
    a = by_fips.get(fid)
    if not a:
        paths.append(f'<path d="{d}" fill="#d9cfb8" stroke="#efe6d3" stroke-width="0.8"/>')
        continue
    asf = a['asfr']
    tip = (f"{a['name']}|{a['tfr']:.3f}|{a['gfr']:.1f}|"
           f"{asf.get('20-24') or 0:.0f}|{asf.get('25-29') or 0:.0f}|"
           f"{asf.get('30-34') or 0:.0f}|{asf.get('35-39') or 0:.0f}")
    paths.append(f'<path class="st" d="{d}" fill="{band(a["tfr"])}" stroke="#efe6d3" '
                 f'stroke-width="0.8" data-t="{tip}" tabindex="0" role="img" '
                 f'aria-label="{a["name"]}: total fertility rate {a["tfr"]:.2f}"/>')

states = sorted((v for v in AREAS.values() if not v['territory']), key=lambda r:-r['tfr'])
terr   = sorted((v for v in AREAS.values() if v['territory']), key=lambda r:-r['tfr'])

rows = ''.join(
 f'<tr><td class="rk">{i}</td><td class="nm">{r["name"]}</td>'
 f'<td class="bar"><i style="width:{min(100,(r["tfr"]/2.1)*100):.1f}%;background:{band(r["tfr"])}"></i></td>'
 f'<td class="vv">{r["tfr"]:.2f}</td></tr>'
 for i,r in enumerate(states,1))

tiles = ''.join(
 f'<div class="tile" style="--c:{band(r["tfr"])};--t:{band_text(r["tfr"])}"><div class="tn">{r["name"]}</div>'
 f'<div class="tv">{r["tfr"]:.2f}</div></div>' for r in terr)

legend = PAL.legend()

lo, hi = states[-1], states[0]
below_nat = sum(1 for r in states if r['tfr'] < NAT)

HTML = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>No American state reaches replacement — US fertility by state | Demoria Research</title>
<meta name="description" content="Total fertility rate for all 50 states, DC and the territories, {YEAR}. Not one state reaches the 2.1 replacement level; the range runs from {lo['tfr']:.2f} in {lo['name']} to {hi['tfr']:.2f} in {hi['name']}.">
<link rel="icon" href="/favicon.svg"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="article"><meta property="og:site_name" content="Demoria Research">
<meta property="og:title" content="No American state reaches replacement">
<meta property="og:description" content="Total fertility rate for every US state, {YEAR}. The range runs {lo['tfr']:.2f} to {hi['tfr']:.2f} — and the top of it is still short of 2.1.">
<meta property="og:image" content="https://demoriaresearch.com/og/home.png">
<meta property="og:url" content="https://demoriaresearch.com/maps/us-states/">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&family=Manrope:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{--page:#efe6d3;--card:#fffdf8;--ink:#0c1a33;--body:#33405a;--muted:#8a7f66;
 --line:rgba(12,26,51,.13);--gold:#a9781e}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--page);color:var(--body);font-family:'Manrope',system-ui,sans-serif;font-size:15px;line-height:1.55}}
.topbar{{background:var(--card);height:50px;display:flex;align-items:center;padding:0 22px;gap:13px;
 border-bottom:2px solid rgba(12,26,51,.12);position:sticky;top:0;z-index:20}}
.tb-back{{display:inline-flex;align-items:center;gap:7px;color:#0c1a33;text-decoration:none;font-weight:700;font-size:.82rem}}
.tb-back svg{{width:16px;height:16px}}
.tb-title{{font-family:'JetBrains Mono',monospace;font-size:.66rem;letter-spacing:.14em;
 text-transform:uppercase;color:rgba(12,26,51,.55)}}
.wrap{{max-width:1120px;margin:0 auto;padding:38px 22px 70px}}
.ey{{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.18em;text-transform:uppercase;color:var(--gold)}}
h1{{font-family:'Newsreader',serif;font-size:clamp(2rem,5vw,3rem);font-weight:600;color:var(--ink);
 margin:11px 0 10px;letter-spacing:-.018em;line-height:1.12}}
.lede{{max-width:66ch;font-size:1.04rem}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:26px 0 8px}}
.s{{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:15px 17px}}
.s .k{{font-family:'JetBrains Mono',monospace;font-size:.56rem;letter-spacing:.13em;text-transform:uppercase;color:var(--muted)}}
.s .v{{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:1.6rem;color:var(--ink);margin-top:5px;font-variant-numeric:tabular-nums}}
.s .n{{font-size:.76rem;color:var(--muted);margin-top:3px}}
.mapcard{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 18px 14px;margin-top:22px;position:relative}}
svg.map{{width:100%;height:auto;display:block}}
.st{{cursor:pointer;transition:opacity .12s}}
.st:hover,.st:focus{{opacity:.78;outline:none;stroke:#0c1a33;stroke-width:1.6}}
.lgrow{{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px;padding-top:13px;border-top:1px solid var(--line);
 font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
.lg i{{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px;vertical-align:-2px;
 box-shadow:inset 0 0 0 1px rgba(12,26,51,.22)}}
#tip{{position:fixed;pointer-events:none;opacity:0;transition:opacity .1s;background:#0c1a33;color:#f4ecd3;
 border-radius:10px;padding:10px 13px;font-size:.78rem;z-index:40;max-width:250px;box-shadow:0 8px 28px rgba(0,0,0,.3)}}
#tip b{{font-family:'Newsreader',serif;font-size:1rem;display:block;margin-bottom:5px}}
#tip .t{{font-family:'JetBrains Mono',monospace;font-size:1.25rem;font-weight:700;color:#e8b84b}}
#tip .a{{font-family:'JetBrains Mono',monospace;font-size:.64rem;color:rgba(244,236,211,.68);margin-top:7px;line-height:1.6}}
h2{{font-family:'Newsreader',serif;font-size:1.5rem;font-weight:600;color:var(--ink);margin:34px 0 4px}}
.h2s{{color:var(--muted);font-size:.9rem;margin-bottom:14px;max-width:62ch}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:13px;overflow:hidden}}
td{{padding:7px 12px;border-bottom:1px solid rgba(12,26,51,.06);font-size:.9rem}}
tr:last-child td{{border-bottom:0}}
td.rk{{font-family:'JetBrains Mono',monospace;font-size:.68rem;color:var(--muted);width:34px}}
td.nm{{font-weight:600;color:var(--ink);width:180px}}
td.bar{{width:auto}} td.bar i{{display:block;height:9px;border-radius:5px}}
td.vv{{font-family:'JetBrains Mono',monospace;font-weight:700;text-align:right;width:62px;color:var(--ink);font-variant-numeric:tabular-nums}}
.tiles{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}}
.tile{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--c);border-radius:11px;padding:13px 15px}}
.tile .tn{{font-family:'Newsreader',serif;font-size:1.02rem;font-weight:600;color:var(--ink)}}
.tile .tv{{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:1.3rem;color:var(--t);margin-top:3px}}
.scalenote{{margin-top:9px;font-size:.78rem;color:var(--muted);max-width:70ch}}
.scalenote a{{color:var(--gold)}}
.note{{margin-top:26px;padding:14px 16px;border-left:3px solid var(--gold);background:rgba(169,120,30,.07);
 border-radius:0 9px 9px 0;font-size:.88rem;max-width:72ch}}
.foot{{margin-top:30px;padding-top:16px;border-top:1px solid var(--line);font-size:.8rem;color:var(--muted)}}
.foot a{{color:var(--gold)}}
@media(max-width:860px){{.stats{{grid-template-columns:repeat(2,minmax(0,1fr))}}.tiles{{grid-template-columns:1fr}}
 td.nm{{width:auto}} td.bar{{display:none}}}}

/* embedded as an Insights sub-view: the SPA supplies the chrome */
body.embed .topbar{{display:none!important}}
body.embed .wrap{{padding-top:22px!important}}
body.embed{{background:transparent}}
</style>
<script>(function(){{
 if(/[?&]embed=1/.test(location.search)){{document.documentElement.classList.add('embedded');
  var f=function(){{document.body.classList.add('embed')}};
  if(document.body)f(); else document.addEventListener('DOMContentLoaded',f);}}
}})();</script></head><body>
<div class="topbar">
  <a class="tb-back" href="/"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2"><polyline points="13 4 7 10 13 16"/></svg>Demoria Research</a>
  <span class="tb-title">Maps &middot; United States</span>
</div>
<div class="wrap">
<div class="ey">Demoria Research &middot; subnational &middot; {YEAR}</div>
<h1>No American state reaches replacement</h1>
<p class="lede">Every one of the fifty states, the District of Columbia and the territories, on the
measure that matters: how many children a woman would have at today&rsquo;s rates. The spread is
wide &mdash; {lo['name']} to {hi['name']} is a gap of {hi['tfr']-lo['tfr']:.2f} children &mdash; but
the top of the range is still short of the 2.1 a population needs to replace itself.</p>

<div class="stats">
 <div class="s"><div class="k">National</div><div class="v">{NAT:.2f}</div><div class="n">births per woman, {YEAR}</div></div>
 <div class="s"><div class="k">Highest state</div><div class="v">{hi['tfr']:.2f}</div><div class="n">{hi['name']}</div></div>
 <div class="s"><div class="k">Lowest state</div><div class="v">{lo['tfr']:.2f}</div><div class="n">{lo['name']}</div></div>
 <div class="s"><div class="k">At replacement</div><div class="v">0</div><div class="n">of 51 jurisdictions</div></div>
</div>

<div class="mapcard">
 <svg class="map" viewBox="-6 -22 988 640" xmlns="http://www.w3.org/2000/svg" role="group"
  aria-label="Choropleth map of total fertility rate by US state, {YEAR}">{''.join(paths)}</svg>
 <div class="lgrow">{legend}</div>
 <div class="scalenote">Births per woman. The same scale is used on the
  <a href="/maps/china-provinces/">China map</a>, so the two can be read against each other.
  Green marks 2.1 and above &mdash; replacement &mdash; and nothing on this map is green.</div>
</div>

<h2>Territories</h2>
<div class="h2s">Outside the projection, and easy to miss. Puerto Rico&rsquo;s rate is lower than any
US state and lower than most of Europe.</div>
<div class="tiles">{tiles}</div>

<h2>Every state, ranked</h2>
<div class="h2s">Bars are drawn against 2.1 &mdash; a full bar would be replacement. {below_nat} of 51
sit below the national average of {NAT:.2f}.</div>
<table><tbody>{rows}</tbody></table>

<div class="note"><b>What this is.</b> The total fertility rate is the sum of age-specific birth
rates across a woman&rsquo;s reproductive span &mdash; the number of children she would bear if
today&rsquo;s rates held for her whole life. It is not the birth rate, which is confounded by a
population&rsquo;s age structure. These are registered births, not survey estimates: US birth
registration is effectively complete, which makes this among the most reliable subnational fertility
data anywhere in the world.</div>

<div class="foot">Source: National Center for Health Statistics,
<a href="{D['source_url']}">National Vital Statistics Reports Vol. 74 No. 1</a>, Table 8
({YEAR} final data). Geometry: US Census via us-atlas. Each state&rsquo;s TFR was independently
recomputed from its age-specific rates as a check; all 54 jurisdictions reconcile.
Built {datetime.date.today().isoformat()}. Free to reuse with attribution for journalism, research
and education &mdash; see the <a href="/licence/">data licence</a>.<br>
<a href="/maps/china-provinces/">China map</a> &middot; <a href="/#view=insights">Insights</a> &middot; <a href="/methodology/">Methodology</a> &middot;
<a href="/privacy/">Privacy</a> &middot; <a href="/terms/">Terms</a> &middot; &copy; Demoria Research.</div>
</div>
<div id="tip"></div>
<script>
(function(){{
 var tip=document.getElementById('tip');
 function show(e,t){{
  var p=t.split('|');
  tip.innerHTML='<b>'+p[0]+'</b><span class="t">'+p[1]+'</span>'+
   '<div class="a">general fertility '+p[2]+' per 1,000 women 15&ndash;44<br>'+
   'ages 20&ndash;24: '+p[3]+' &middot; 25&ndash;29: '+p[4]+'<br>'+
   'ages 30&ndash;34: '+p[5]+' &middot; 35&ndash;39: '+p[6]+'</div>';
  tip.style.opacity=1;
  var x=e.clientX+15, y=e.clientY+15;
  if(x+260>window.innerWidth) x=e.clientX-245;
  if(y+140>window.innerHeight) y=e.clientY-130;
  tip.style.left=x+'px'; tip.style.top=y+'px';
 }}
 document.querySelectorAll('.st').forEach(function(p){{
  p.addEventListener('mousemove',function(e){{show(e,p.dataset.t)}});
  p.addEventListener('mouseleave',function(){{tip.style.opacity=0}});
  p.addEventListener('focus',function(){{
   var r=p.getBoundingClientRect();
   show({{clientX:r.left+r.width/2,clientY:r.top}},p.dataset.t);
  }});
  p.addEventListener('blur',function(){{tip.style.opacity=0}});
 }});
}})();
</script></body></html>'''

os.makedirs('public/maps/us-states', exist_ok=True)
open('public/maps/us-states/index.html','w',encoding='utf-8').write(HTML)
print(f'wrote public/maps/us-states/index.html ({len(HTML):,} bytes)')
print(f'  {len(states)} states+DC mapped, {len(terr)} territories as tiles')
print(f'  national {NAT}  range {lo["tfr"]} ({lo["name"]}) .. {hi["tfr"]} ({hi["name"]})')
