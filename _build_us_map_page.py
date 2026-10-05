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
import _map_viz as MV
import _map_combined as MC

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

W,H = 975.0, 610.0
SHAPES = MV.us_shapes(W,H)
assert len(SHAPES) == 51, f'expected 51 state shapes, got {len(SHAPES)}'

states = sorted((v for v in AREAS.values() if not v['territory']), key=lambda r:-r['tfr'])
for i,a in enumerate(states,1):
    a['_key'] = a['fips']; a['_rank'] = i
assert all(a['_key'] in SHAPES for a in states), 'a state has no geometry'

AG = ['15-19','20-24','25-29','30-34','35-39','40-44']
def card(a):
    asf = a['asfr']
    pk  = max(AG, key=lambda g: asf.get(g) or 0)
    mx  = max((asf.get(g) or 0) for g in AG) or 1
    bars = ''.join(
      f'<i style="height:{4+(asf.get(g) or 0)/mx*26:.0f}px;background:{band(a["tfr"])};'
      f'opacity:{1 if g==pk else .42}"></i>' for g in AG)
    d = a['tfr'] - NAT
    return (f'<div class="ch">{a["name"]}</div>'
            f'<div class="cs">{a["usps"]} &middot; rank {a["_rank"]} of 51</div>'
            f'<div class="cv" style="color:{band_text(a["tfr"])}">{a["tfr"]:.2f}</div>'
            f'<div class="cb">births per woman &middot; {PAL.label(a["tfr"])}</div>'
            f'<dl><dt>Against the national {NAT:.2f}</dt>'
            f'<dd>{d:+.2f}</dd>'
            f'<dt>General fertility rate</dt><dd>{a["gfr"]:.1f}</dd>'
            f'<dt>Births per 1,000 people</dt><dd>{a["birth_rate"]:.1f}</dd>'
            f'<dt>Short of replacement by</dt><dd>{2.1-a["tfr"]:.2f}</dd></dl>'
            f'<div class="sp">{bars}</div>'
            f'<div class="spl">births by age of mother &middot; 15&ndash;19 to 40&ndash;44 '
            f'&middot; peak {pk.replace("-","&ndash;")}</div>')

_top = ''.join(f'<dt>{r["name"]}</dt><dd style="color:{band_text(r["tfr"])}">'
               f'{r["tfr"]:.2f}</dd>' for r in states[:3])
_bot = ''.join(f'<dt>{r["name"]}</dt><dd style="color:{band_text(r["tfr"])}">'
               f'{r["tfr"]:.2f}</dd>' for r in states[-3:])
DEFAULT = (f'<div class="ch">United States</div>'
           f'<div class="cs">all 50 states and DC &middot; {YEAR}</div>'
           f'<div class="cv" style="color:{band_text(NAT)}">{NAT:.2f}</div>'
           f'<div class="cb">births per woman, nationally</div>'
           f'<div class="cblock hi"><div class="cs" style="margin-top:14px">Highest three'
           f'</div><dl>{_top}</dl></div>'
           f'<div class="cblock lo"><div class="cs" style="margin-top:13px">Lowest three'
           f'</div><dl>{_bot}</dl></div>'
           f'<div class="foot-hint">Not one of the 51 reaches the 2.10 a population needs '
           f'to replace itself.<br>Point at any state for its detail.</div>')

PANEL = MC.panel(
  states, SHAPES, pid='usmap',
  code=lambda a: a['usps'], name=lambda a: a['name'], value=lambda a: a['tfr'],
  card_html=card,
  viewbox='3 -24 1175 627',
  stack_h=600.0,
  stack_codes={'VT','NH','MA','RI','CT','NJ','DE','MD','DC','WV'},
  stack_x=970.0,
  default_card=DEFAULT,
  note=('Same scale as the <a href="/maps/china-provinces/">China map</a>; nothing here '
        'reaches 2.10.'))
terr   = sorted((v for v in AREAS.values() if v['territory']), key=lambda r:-r['tfr'])

rows = ''.join(
 f'<tr><td class="rk">{i}</td><td class="nm">{r["name"]}</td>'
 f'<td class="bar"><i style="width:{min(100,(r["tfr"]/2.1)*100):.1f}%;background:{band(r["tfr"])}"></i></td>'
 f'<td class="vv">{r["tfr"]:.2f}</td></tr>'
 for i,r in enumerate(states,1))

tiles = ''.join(
 f'<div class="tile" style="--c:{band(r["tfr"])};--t:{band_text(r["tfr"])}"><div class="tn">{r["name"]}</div>'
 f'<div class="tv">{r["tfr"]:.2f}</div></div>' for r in terr)


lo, hi = states[-1], states[0]
below_nat = sum(1 for r in states if r['tfr'] < NAT)

MC_CSS = MC.CSS
MC_JS  = MC.JS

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
.wrap{{max-width:1340px;margin:0 auto;padding:22px 22px 70px}}
.ey{{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.18em;text-transform:uppercase;color:var(--gold)}}
h1{{font-family:'Newsreader',serif;font-size:clamp(1.9rem,4.2vw,2.6rem);font-weight:600;
 color:var(--ink);margin:7px 0 7px;letter-spacing:-.018em;line-height:1.1}}
.lede{{max-width:92ch;font-size:1rem}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 8px}}
.s{{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:15px 17px}}
.s .k{{font-family:'JetBrains Mono',monospace;font-size:.56rem;letter-spacing:.13em;text-transform:uppercase;color:var(--muted)}}
.s .v{{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:1.6rem;color:var(--ink);margin-top:5px;font-variant-numeric:tabular-nums}}
.s .n{{font-size:.76rem;color:var(--muted);margin-top:3px}}
.mapcard{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px 16px 12px;margin-top:14px;position:relative}}
svg.map{{width:100%;height:auto;display:block}}

.lgrow{{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px;padding-top:13px;border-top:1px solid var(--line);
 font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
.lg i{{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px;vertical-align:-2px;
 box-shadow:inset 0 0 0 1px rgba(12,26,51,.22)}}
{MC_CSS}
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
<p class="lede">Every state and the District of Columbia on the measure that matters: how many
children a woman would have at today&rsquo;s rates. {lo['name']} to {hi['name']} is a gap of
{hi['tfr']-lo['tfr']:.2f} children &mdash; and the top of that range is still short of replacement.</p>

<div class="mapcard">{PANEL}</div>

<div class="stats">
 <div class="s"><div class="k">National</div><div class="v">{NAT:.2f}</div><div class="n">births per woman, {YEAR}</div></div>
 <div class="s"><div class="k">Highest state</div><div class="v">{hi['tfr']:.2f}</div><div class="n">{hi['name']}</div></div>
 <div class="s"><div class="k">Lowest state</div><div class="v">{lo['tfr']:.2f}</div><div class="n">{lo['name']}</div></div>
 <div class="s"><div class="k">At replacement</div><div class="v">0</div><div class="n">of 51 jurisdictions</div></div>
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
{MC_JS}
</body></html>'''

os.makedirs('public/maps/us-states', exist_ok=True)
open('public/maps/us-states/index.html','w',encoding='utf-8').write(HTML)
print(f'wrote public/maps/us-states/index.html ({len(HTML):,} bytes)')
print(f'  {len(states)} states+DC mapped, {len(terr)} territories as tiles')
print(f'  national {NAT}  range {lo["tfr"]} ({lo["name"]}) .. {hi["tfr"]} ({hi["name"]})')
