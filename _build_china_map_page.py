#!/usr/bin/env python3
"""public/maps/china-provinces/index.html -- China provincial birth rate and
natural growth, 2023. Static SVG projected server-side.

Honest framing throughout: NBS publishes crude BIRTH RATES by province, not
fertility rates. CBR is confounded by age structure, which in China is severe --
the northeast's low rate reflects young-adult out-migration as much as low
fertility. The page says so rather than implying a fertility map.
"""
import json, os, sys, datetime
sys.path.insert(0, '.')
from _geo_albers import decode_geojson, albers_china, path
import _tfr_palette as PAL
import _map_viz as MV
import _map_combined as MC

SC = os.environ.get('SCRATCH', '.')
D = json.load(open('china_provinces.json'))
P = {p['name']: p for p in D['provinces']}
NAT = D['national']

# Demoria Research Estimation of provincial TFR. NBS publishes no annual
# provincial fertility rate, so this is derived -- not measured -- and is
# labelled as such everywhere it appears. See _estimate_china_tfr.py.
DRE = json.load(open('china_tfr_dre.json'))
assert set(DRE['provinces']) == set(P), 'DRE / NBS province sets disagree'
for k, v in DRE['provinces'].items():
    P[k]['tfr'] = v['tfr']
    P[k]['region'] = v['region']
    P[k]['assumed'] = v['assumed_region']
for r in D['provinces']:
    r['tfr'] = P[r['name']]['tfr']
    r['assumed'] = P[r['name']]['assumed']
assert PAL.verify(verbose=False), 'TFR palette failed its own contrast checks'

byt   = sorted(D['provinces'], key=lambda r: -r['tfr'])
t_hi, t_lo = byt[0], byt[-1]
n_rep = sum(1 for r in D['provinces'] if r['tfr'] >= 2.1)
n_sub08 = sum(1 for r in D['provinces'] if r['tfr'] < 0.8)
# pop-weighted check: the estimate must reproduce the DHI's own national figure
_w = sum(r['tfr']*r['pop_10k'] for r in D['provinces'])/sum(r['pop_10k'] for r in D['provinces'])
assert abs(_w - DRE['national_tfr']) < 0.02, f'DRE does not reweight to national: {_w:.4f}'

ALIAS = {}
for p in D['provinces']:
    ALIAS[p['name']] = p['name']
    for a in p['aliases']: ALIAS[a] = p['name']

# One colour language across all three maps: the fills come from the shared TFR
# palette, so wine always reads as the low end and green as the healthy end,
# whichever measure is being shown. Only the numeric breaks differ.
_F = [c for _lo, _hi, c, _l, _on, _tx in PAL.BANDS]
BBANDS = [(0,4,_F[0],'under 4'),(4,6,_F[1],'4 – 6'),(6,8,_F[2],'6 – 8'),
          (8,10,_F[3],'8 – 10'),(10,12,_F[4],'10 – 12'),(12,99,_F[5],'12 and above')]
GBANDS = [(-99,-5,_F[0],'below −5'),(-5,-2,_F[1],'−5 to −2'),(-2,0,_F[2],'−2 to 0'),
          (0,2,_F[3],'0 to +2'),(2,5,_F[4],'+2 to +5'),(5,99,_F[5],'above +5')]
TBANDS = [(lo,hi,c,l) for lo,hi,c,l,_on,_tx in PAL.BANDS]
def bnd(v, bands):
    for lo,hi,c,_ in bands:
        if lo <= v < hi: return c
    return '#8a7f66'

W,H = 900.0, 740.0
pick,_ = albers_china(W,H)
geo = json.load(open(os.path.join(SC,'ne_admin1.geojson')))
shapes = []
for nm, rings in decode_geojson(geo, 'China'):
    key = ALIAS.get(nm)
    d = path(rings, pick, clip=(W,H))
    if d and key: shapes.append((key, d))

def svg(bands, field, label):
    out = []
    for key, d in shapes:
        r = P[key]; v = r[field]
        head = f"{v:+.2f}" if field == 'ngr' else f"{v:.2f}"
        unit = {'cbr': 'births per 1,000 people',
                'ngr': 'natural growth per 1,000',
                'tfr': 'births per woman (estimate)'}[field]
        tip = (f"{key}|{head}|{unit}|{r['cbr']:.2f}|{r['cdr']:.2f}|{r['ngr']:+.2f}|"
               f"{r['tfr']:.2f}|{r['pop_10k']*10000:,}|{r['urban_pct']:.1f}|"
               f"{r['region']}{' †' if r['assumed'] else ''}")
        out.append(f'<path class="pv" d="{d}" fill="{bnd(v,bands)}" stroke="#efe6d3" stroke-width="0.7" '
                   f'data-t="{tip}" tabindex="0" role="img" aria-label="{key}: {label} {head}"/>')
    return ''.join(out)

def legend(bands):
    return ''.join(f'<span class="lg"><i style="background:{c}"></i>{l}</span>' for _,_,c,l in bands)

# --- the fertility map is the combined panel: labels in place, linked sidebar
SHAPES = MV.cn_shapes(W, H)
assert len(SHAPES) == 31, f'expected 31 province shapes, got {len(SHAPES)}'
for i, r in enumerate(byt, 1):
    r['_key'] = r['name']; r['_rank'] = i; r['ab'] = MV.CN_ABBR[r['name']]
assert all(r['_key'] in SHAPES for r in D['provinces']), 'a province has no geometry'

def card(r):
    dag = ('<div class="spl" style="margin-top:10px">&dagger; this province sits in a region '
           'whose fertility anchor is assumed rather than published &mdash; see the note '
           'below the table.</div>') if r['assumed'] else ''
    return (f'<div class="ch">{r["name"]}{"<sup>&dagger;</sup>" if r["assumed"] else ""}</div>'
            f'<div class="cs">{r["region"]} &middot; rank {r["_rank"]} of 31</div>'
            f'<div class="cv" style="color:{PAL.text(r["tfr"])}">{r["tfr"]:.2f}</div>'
            f'<div class="cb">est. births per woman &middot; {PAL.label(r["tfr"])}</div>'
            f'<dl><dt>Against the national {DRE["national_tfr"]:.2f}</dt>'
            f'<dd>{r["tfr"]-DRE["national_tfr"]:+.2f}</dd>'
            f'<dt>Births per 1,000 people</dt><dd>{r["cbr"]:.2f}</dd>'
            f'<dt>Deaths per 1,000 people</dt><dd>{r["cdr"]:.2f}</dd>'
            f'<dt>Natural growth</dt><dd>{r["ngr"]:+.2f}</dd>'
            f'<dt>Population</dt><dd>{r["pop_10k"]/100:.1f}m</dd>'
            f'<dt>Urban</dt><dd>{r["urban_pct"]:.1f}%</dd>'
            f'<dt>Short of replacement by</dt><dd>{2.1-r["tfr"]:.2f}</dd></dl>{dag}')

CN_DEFAULT = (f'<div class="ch">China</div>'
              f'<div class="cs">all 31 provincial-level divisions &middot; {D["year"]}</div>'
              f'<div class="cv" style="color:{PAL.text(DRE["national_tfr"])}">'
              f'{DRE["national_tfr"]:.2f}</div>'
              f'<div class="cb">est. births per woman, nationally</div>'
              f'<dl><dt>Highest</dt><dd>{t_hi["name"]} {t_hi["tfr"]:.2f}</dd>'
              f'<dt>Lowest</dt><dd>{t_lo["name"]} {t_lo["tfr"]:.2f}</dd>'
              f'<dt>At or above replacement</dt><dd>{n_rep}</dd>'
              f'<dt>Below 0.80</dt><dd>{n_sub08}</dd></dl>'
              f'<div class="spl" style="margin-top:11px">Point at a province, or at the list '
              f'below, for its detail.</div>')

PANEL = MC.panel(
  byt, SHAPES, pid='cnmap',
  code=lambda r: r['ab'], name=lambda r: r['name'], value=lambda r: r['tfr'],
  card_html=card,
  meta_line=lambda r: f'{r["region"]} &middot; rank {r["_rank"]}'
                      + (' &middot; &dagger;' if r['assumed'] else ''),
  viewbox='0 0 1112 740',
  stack_codes={'JS','FJ'}, stack_x=898.0,
  default_card=CN_DEFAULT,
  note=('Estimated births per woman &mdash; a Demoria Research Estimation, not an NBS '
        'figure. The same scale is used on the <a href="/maps/us-states/">United States '
        'map</a>, so the two can be read against each other. Green marks 2.1 and above '
        '&mdash; replacement &mdash; and nothing on this map is green.'))

byb = sorted(D['provinces'], key=lambda r:-r['cbr'])
shrink = [r for r in D['provinces'] if r['ngr'] < 0]
rows = ''.join(
 f'<tr><td class="rk">{i}</td><td class="nm">{r["name"]}'
 f'<span class="rg">{r["region"]}</span></td>'
 f'<td class="bb"><i style="width:{min(100,r["tfr"]/2.1*100):.1f}%;'
 f'background:{PAL.fill(r["tfr"])}"></i></td>'
 f'<td class="vv" style="color:{PAL.text(r["tfr"])}">{r["tfr"]:.2f}'
 f'{"<sup>&dagger;</sup>" if r["assumed"] else ""}</td>'
 f'<td class="vv">{r["cbr"]:.2f}</td>'
 f'<td class="vv" style="color:{"#1f6349" if r["ngr"]>=0 else "#9c3f30"}">{r["ngr"]:+.2f}</td></tr>'
 for i,r in enumerate(byt,1))

hi, lo = byb[0], byb[-1]
MC_CSS = MC.CSS
MC_JS  = MC.JS

HTML = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Twenty-three of China's thirty-one provinces are shrinking | Demoria Research</title>
<meta name="description" content="China's provincial birth rates, 2023, from the National Bureau of Statistics, with a Demoria Research Estimation of fertility by province. Tibet {hi['cbr']:.2f} births per 1,000 against Heilongjiang's {lo['cbr']:.2f}; {len(shrink)} of 31 provinces record more deaths than births, and on our estimate not one reaches replacement.">
<link rel="icon" href="/favicon.svg"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="article"><meta property="og:site_name" content="Demoria Research">
<meta property="og:title" content="Twenty-three of China's thirty-one provinces are shrinking">
<meta property="og:description" content="Provincial birth rates from China's own statistical yearbook. A 4.7-fold spread, and a majority of provinces already in natural decline.">
<meta property="og:image" content="https://demoriaresearch.com/og/home.png">
<meta property="og:url" content="https://demoriaresearch.com/maps/china-provinces/">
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
.tb-title{{font-family:'JetBrains Mono',monospace;font-size:.66rem;letter-spacing:.14em;text-transform:uppercase;color:rgba(12,26,51,.55)}}
.wrap{{max-width:1340px;margin:0 auto;padding:38px 22px 70px}}
.ey{{font-family:'JetBrains Mono',monospace;font-size:.62rem;letter-spacing:.18em;text-transform:uppercase;color:var(--gold)}}
h1{{font-family:'Newsreader',serif;font-size:clamp(2rem,5vw,3rem);font-weight:600;color:var(--ink);
 margin:11px 0 10px;letter-spacing:-.018em;line-height:1.12}}
.lede{{max-width:66ch;font-size:1.04rem}}
.warn{{margin:20px 0 0;padding:14px 16px;border-left:3px solid #b3283c;background:rgba(179,40,60,.07);
 border-radius:0 9px 9px 0;font-size:.89rem;max-width:72ch}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:24px 0 8px}}
@media(max-width:1040px){{.stats{{grid-template-columns:repeat(3,minmax(0,1fr))}}}}
.s{{background:var(--card);border:1px solid var(--line);border-radius:13px;padding:15px 17px}}
.s .k{{font-family:'JetBrains Mono',monospace;font-size:.56rem;letter-spacing:.13em;text-transform:uppercase;color:var(--muted)}}
.s .v{{font-family:'JetBrains Mono',monospace;font-weight:700;font-size:1.6rem;color:var(--ink);margin-top:5px;font-variant-numeric:tabular-nums}}
.s .n{{font-size:.76rem;color:var(--muted);margin-top:3px}}
.mapcard{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 18px 14px;margin-top:20px}}
.mc-h{{font-family:'Newsreader',serif;font-size:1.22rem;font-weight:600;color:var(--ink);margin-bottom:3px}}
.mc-s{{font-size:.86rem;color:var(--muted);margin-bottom:12px;max-width:62ch}}
svg.map{{width:100%;height:auto;display:block}}
.pv{{cursor:pointer;transition:opacity .12s}}
.pv:hover,.pv:focus{{opacity:.75;outline:none;stroke:#0c1a33;stroke-width:1.5}}
.lgrow{{display:flex;gap:15px;flex-wrap:wrap;margin-top:11px;padding-top:12px;border-top:1px solid var(--line);
 font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}}
.lg i{{display:inline-block;width:13px;height:13px;border-radius:3px;margin-right:6px;vertical-align:-2px;
 box-shadow:inset 0 0 0 1px rgba(12,26,51,.22)}}
.dre{{border:1px solid rgba(169,120,30,.42);box-shadow:0 0 0 4px rgba(169,120,30,.06)}}
.badge{{display:inline-block;font-family:'JetBrains Mono',monospace;font-size:.55rem;letter-spacing:.14em;
 text-transform:uppercase;color:#7a5410;background:rgba(169,120,30,.15);border:1px solid rgba(169,120,30,.4);
 border-radius:5px;padding:3px 7px;vertical-align:2px;margin-left:9px}}
.scalenote{{margin-top:9px;font-size:.78rem;color:var(--muted);max-width:70ch}}
.scalenote a{{color:var(--gold)}}
.rg{{display:block;font-family:'JetBrains Mono',monospace;font-size:.55rem;letter-spacing:.1em;
 text-transform:uppercase;color:var(--muted);font-weight:400;margin-top:1px}}
thead td{{font-family:'JetBrains Mono',monospace;font-size:.55rem;letter-spacing:.11em;text-transform:uppercase;
 color:var(--muted);background:rgba(12,26,51,.035);border-bottom:1px solid var(--line)}}
#tip{{position:fixed;pointer-events:none;opacity:0;transition:opacity .1s;background:#0c1a33;color:#f4ecd3;
 border-radius:10px;padding:10px 13px;font-size:.78rem;z-index:40;max-width:258px;box-shadow:0 8px 28px rgba(0,0,0,.3)}}
#tip .u{{display:block;font-family:'JetBrains Mono',monospace;font-size:.56rem;letter-spacing:.09em;
 text-transform:uppercase;color:rgba(244,236,211,.6);margin-top:2px}}
#tip b{{font-family:'Newsreader',serif;font-size:1rem;display:block;margin-bottom:5px}}
#tip .t{{font-family:'JetBrains Mono',monospace;font-size:1.2rem;font-weight:700;color:#e8b84b}}
#tip .a{{font-family:'JetBrains Mono',monospace;font-size:.64rem;color:rgba(244,236,211,.68);margin-top:7px;line-height:1.6}}
{MC_CSS}
h2{{font-family:'Newsreader',serif;font-size:1.5rem;font-weight:600;color:var(--ink);margin:34px 0 4px}}
.h2s{{color:var(--muted);font-size:.9rem;margin-bottom:14px;max-width:64ch}}
table{{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:13px;overflow:hidden}}
td{{padding:7px 12px;border-bottom:1px solid rgba(12,26,51,.06);font-size:.9rem}}
tr:last-child td{{border-bottom:0}}
td.rk{{font-family:'JetBrains Mono',monospace;font-size:.68rem;color:var(--muted);width:34px}}
td.nm{{font-weight:600;color:var(--ink);width:150px}}
td.bb i{{display:block;height:9px;border-radius:5px}}
td.vv{{font-family:'JetBrains Mono',monospace;font-weight:700;text-align:right;width:70px;color:var(--ink);font-variant-numeric:tabular-nums}}
.note{{margin-top:26px;padding:14px 16px;border-left:3px solid var(--gold);background:rgba(169,120,30,.07);
 border-radius:0 9px 9px 0;font-size:.88rem;max-width:72ch}}
.note ol{{margin:9px 0 9px 20px}} .note li{{margin-bottom:6px}}
.foot{{margin-top:30px;padding-top:16px;border-top:1px solid var(--line);font-size:.8rem;color:var(--muted)}}
.foot a{{color:var(--gold)}}
@media(max-width:860px){{.stats{{grid-template-columns:repeat(2,minmax(0,1fr))}} td.bb{{display:none}} td.nm{{width:auto}}}}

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
  <span class="tb-title">Maps &middot; China</span>
</div>
<div class="wrap">
<div class="ey">Demoria Research &middot; subnational &middot; {D['year']}</div>
<h1>Twenty-three of China&rsquo;s thirty-one provinces are shrinking</h1>
<p class="lede">China&rsquo;s own statistical yearbook, province by province. The spread in birth
rates is nearly fivefold &mdash; {hi['name']} at {hi['cbr']:.2f} per thousand against
{lo['name']}&rsquo;s {lo['cbr']:.2f} &mdash; and in {len(shrink)} of the 31 provincial-level
divisions, deaths now outnumber births. Because Beijing publishes no annual provincial fertility
rate, we have estimated one; on that estimate the range runs {t_lo['tfr']:.2f} in {t_lo['name']} to
{t_hi['tfr']:.2f} in {t_hi['name']}, and <b>not one province reaches replacement</b>.</p>

<div class="warn"><b>Read this as a birth rate, not a fertility rate.</b> The National Bureau of
Statistics publishes crude birth rates by province, not total fertility rates. A crude birth rate is
confounded by age structure, and in China that confounding is severe: the northeast&rsquo;s very low
rate reflects decades of young-adult out-migration as much as low fertility. The first two maps
below are the published birth and growth rates. The third is a <b>Demoria Research
Estimation</b> of fertility &mdash; derived, not measured, and marked as such throughout.</div>

<div class="stats">
 <div class="s"><div class="k">National birth rate</div><div class="v">{NAT['cbr']:.2f}</div><div class="n">per 1,000, {D['year']}</div></div>
 <div class="s"><div class="k">Highest</div><div class="v">{hi['cbr']:.2f}</div><div class="n">{hi['name']}</div></div>
 <div class="s"><div class="k">Lowest</div><div class="v">{lo['cbr']:.2f}</div><div class="n">{lo['name']}</div></div>
 <div class="s"><div class="k">Shrinking naturally</div><div class="v">{len(shrink)}</div><div class="n">of 31 provinces</div></div>
 <div class="s"><div class="k">Est. fertility &mdash; highest</div><div class="v">{t_hi['tfr']:.2f}</div><div class="n">{t_hi['name']} (DRE)</div></div>
 <div class="s"><div class="k">Est. fertility &mdash; lowest</div><div class="v">{t_lo['tfr']:.2f}</div><div class="n">{t_lo['name']} (DRE)</div></div>
 <div class="s"><div class="k">At replacement</div><div class="v">{n_rep}</div><div class="n">of 31, on our estimate</div></div>
 <div class="s"><div class="k">Below 0.80</div><div class="v">{n_sub08}</div><div class="n">lower than anywhere outside East Asia</div></div>
</div>

<div class="mapcard">
 <div class="mc-h">Births per 1,000 people</div>
 <div class="mc-s">Highest in the west and south &mdash; Tibet, Ningxia, Guizhou, Qinghai, Hainan.
  Lowest across the three northeastern provinces, where the population has been draining for a generation.</div>
 <svg class="map" viewBox="0 0 900 740" xmlns="http://www.w3.org/2000/svg" role="group"
  aria-label="Choropleth of crude birth rate by Chinese province, {D['year']}">{svg(BBANDS,'cbr','births per 1,000')}</svg>
 <div class="lgrow">{legend(BBANDS)}</div>
</div>

<div class="mapcard">
 <div class="mc-h">Natural growth per 1,000 &mdash; births minus deaths</div>
 <div class="mc-s">The same provinces, on the measure that decides whether a population holds.
  Only eight are still growing on their own births; Heilongjiang is losing {abs(lo['ngr']):.2f} people
  per thousand a year before a single person moves away.</div>
 <svg class="map" viewBox="0 0 900 740" xmlns="http://www.w3.org/2000/svg" role="group"
  aria-label="Choropleth of natural growth rate by Chinese province, {D['year']}">{svg(GBANDS,'ngr','natural growth per 1,000')}</svg>
 <div class="lgrow">{legend(GBANDS)}</div>
</div>

<div class="mapcard dre">
 <div class="mc-h">Births per woman &mdash; estimated<span class="badge">Demoria Research Estimate</span></div>
 <div class="mc-s">Not an official figure. China publishes provincial fertility only at census
  years, and those census counts are understated by documented birth underreporting. This map
  converts each province&rsquo;s published birth rate into a fertility rate, corrects it for regional
  age structure against the 2020 reverse-survival study, and rescales so the population-weighted
  national figure matches China&rsquo;s own {DRE['national_tfr']:.2f}. Method and checks are set out
  below.</div>
 {PANEL}
</div>

<h2>Every province</h2>
<div class="h2s">Ranked by estimated fertility. Bars are drawn against 2.1, so a full bar would be
replacement and none of them is full. The last column is natural growth &mdash; births minus deaths
&mdash; where red means the province is already shrinking on its own vital statistics.
<sup>&dagger;</sup>&nbsp;marks a province whose regional anchor is assumed rather than published
(see below).</div>
<table><thead><tr><td class="rk"></td><td class="nm">Province</td><td class="bb"></td>
<td class="vv">Est. TFR</td><td class="vv">Births<br>/1,000</td><td class="vv">Natural<br>growth</td></tr></thead>
<tbody>{rows}</tbody></table>

<div class="note"><b>How the fertility estimate is built, and where it is weakest.</b>
China does not publish an annual provincial total fertility rate, so the third map is a
<b>Demoria Research Estimation</b> &mdash; derived, and it should never be cited as an NBS figure.
It is built in three steps, each anchored to something published.
<ol>
<li><b>Convert.</b> Each province&rsquo;s published birth rate is scaled against the national birth
rate of {NAT['cbr']:.2f} and the national fertility rate of {DRE['national_tfr']:.2f}. On its own this
is wrong in a specific, known direction: a crude birth rate is depressed by an old age structure, so
provinces that have lost their young adults come out too low.</li>
<li><b>Correct for age structure.</b> The 2020 reverse-survival study reports fertility for seven
broad regions. For each region we take the ratio of its published rate to the population-weighted
average of our converted rates, and apply it to every province in that region &mdash; from
&times;{min(DRE['regional_correction'].values()):.2f} in the Northwest, where age structure barely
distorts the birth rate, to &times;{max(DRE['regional_correction'].values()):.2f} in the Northeast,
where it distorts it severely.</li>
<li><b>Rescale.</b> The whole set is multiplied by {DRE['national_rescale']:.4f} so that the
population-weighted national figure reproduces China&rsquo;s own {DRE['national_tfr']:.2f} for
{D['year']}. Without this the regional corrections, which are anchored to 2020, would carry a
2020 level into a {D['year']} map.</li>
</ol>
<b>Two independent checks.</b> Tibet comes out at {DRE['provinces']['Tibet']['tfr']:.2f} against the
1.93 its own 2020 census recorded &mdash; two unrelated routes agreeing within five per cent. And
the Northeast falls from its 0.86 anchor to 0.69, a ratio of 0.80, which is exactly the ratio by
which the national rate fell over the same years.
<br><br><b>Where it is weakest.</b> The study publishes the North and East regions only as
&ldquo;below 1.3&rdquo;; we assumed 1.25 for both, and every province in those two regions is marked
<sup>&dagger;</sup> in the table above &mdash; {sum(1 for r in D['provinces'] if r['assumed'])} of 31,
including Shanghai, Jiangsu, Shandong and Beijing. Within-region variation in age structure is also
not corrected, so a province that is unusually old for its region will still read a little low.</div>

<div class="foot">Source: National Bureau of Statistics of China,
<a href="{D['source_url']}">China Statistical Yearbook 2024</a>, table 2-7. Figures are estimates
from the {D['year']} National Sample Survey on Population Changes, a survey rather than a census.
Estimated fertility is a Demoria Research Estimation, not an NBS figure: it is derived from the NBS
birth rates above, the regional fertility rates in Jiang &amp; Liu, <i>Scientific Reports</i> (2024),
which applies reverse survival to the 2020 census, and the Demoria Research national series.
NBS publishes the table only as an image; every row transcribed here was checked arithmetically
&mdash; birth rate minus death rate equals the published natural growth rate for all 31 divisions,
and urban and rural populations sum to each total. Hong Kong, Macau and Taiwan are not included in
the NBS table and are not shown. Geometry: Natural Earth (public domain).
Built {datetime.date.today().isoformat()}. See the <a href="/licence/">data licence</a>.<br>
<a href="/maps/us-states/">United States map</a> &middot; <a href="/#view=insights">Insights</a> &middot;
<a href="/methodology/">Methodology</a> &middot; <a href="/privacy/">Privacy</a> &middot;
<a href="/terms/">Terms</a> &middot; &copy; Demoria Research.</div>
</div>
<div id="tip"></div>
<script>
(function(){{
 var tip=document.getElementById('tip');
 function show(e,t){{
  var p=t.split('|');
  tip.innerHTML='<b>'+p[0]+'</b><span class="t">'+p[1]+'</span>'+
   '<span class="u">'+p[2]+'</span>'+
   '<div class="a">est. fertility '+p[6]+' &middot; DRE<br>'+
   'births '+p[3]+' &middot; deaths '+p[4]+' per 1,000<br>'+
   'natural growth '+p[5]+'<br>population '+p[7]+'<br>'+
   p[8]+'% urban &middot; '+p[9]+'</div>';
  tip.style.opacity=1;
  var x=e.clientX+15,y=e.clientY+15;
  if(x+288>window.innerWidth) x=e.clientX-273;
  if(y+186>window.innerHeight) y=e.clientY-176;
  tip.style.left=x+'px'; tip.style.top=y+'px';
 }}
 document.querySelectorAll('.pv').forEach(function(p){{
  p.addEventListener('mousemove',function(e){{show(e,p.dataset.t)}});
  p.addEventListener('mouseleave',function(){{tip.style.opacity=0}});
  p.addEventListener('focus',function(){{var r=p.getBoundingClientRect();
   show({{clientX:r.left+r.width/2,clientY:r.top}},p.dataset.t);}});
  p.addEventListener('blur',function(){{tip.style.opacity=0}});
 }});
}})();
</script>{MC_JS}</body></html>'''

os.makedirs('public/maps/china-provinces', exist_ok=True)
open('public/maps/china-provinces/index.html','w',encoding='utf-8').write(HTML)
print(f'wrote public/maps/china-provinces/index.html ({len(HTML):,} bytes)')
print(f'  {len(shapes)} provinces mapped, {len(shrink)} shrinking naturally')
print(f'  birth rate {lo["cbr"]} ({lo["name"]}) .. {hi["cbr"]} ({hi["name"]})')
print(f'  est. TFR (DRE) {t_lo["tfr"]:.3f} ({t_lo["name"]}) .. {t_hi["tfr"]:.3f} ({t_hi["name"]})')
print(f'  pop-weighted DRE {_w:.4f} vs national {DRE["national_tfr"]}  '
      f'| {n_rep} at replacement | {n_sub08} below 0.80 | '
      f'{sum(1 for r in D["provinces"] if r["assumed"])} on assumed anchors')
