#!/usr/bin/env python3
"""The map panel used on both subnational pages.

The panel is one fixed composition: nothing inside it scrolls and nothing is
cut off. Every area's full name is printed either inside its own shape or in
the leader-line stack at the right -- an abbreviation is never the only name an
area gets -- so the map alone carries the whole list and the sidebar does not
need one. The sidebar is a single card: the national summary with the extremes
by default, the area's full detail while you point at it.

The card content is pre-rendered per area in Python and embedded as data, so
there is no templating at runtime and no layout shift when the card swaps.
"""
import json
import _tfr_palette as PAL

LABEL_FS = 13.0            # in-place name size, in projected units
VALUE_FS = 12.0
CHAR_W   = 0.60 * LABEL_FS # JetBrains Mono advance at the in-place label size
MIN_H    = 28.0            # a shape shorter than this cannot hold two lines
STACK_W  = 198.0           # leader-line label box

def plan_labels(areas, shapes, *, code, name, stack_codes, min_w=30.0):
    """Every area gets its FULL name somewhere: inside its own shape if the
    shape can hold it, otherwise in the stack. An abbreviation is never the
    only name an area is given, which is what lets the sidebar drop its list.
    Returns (in_place, stacked)."""
    in_place, stacked = [], []
    for a in areas:
        sh = shapes.get(a['_key'])
        if not sh or not sh['c']:
            continue
        bw, bh = sh['box']
        n = name(a)
        if code(a) in stack_codes or bw < min_w or \
           len(n)*CHAR_W > bw*0.92 or bh < MIN_H:
            stacked.append((a, sh))
        else:
            in_place.append((a, sh, n))
    return in_place, stacked


def panel(areas, shapes, *, pid, code, name, value, card_html,
          viewbox, stack_codes, stack_x, default_card, note='', min_w=30.0,
          stack_top=18.0, stack_step=28.0, stack_h=None, badge=''):
    """Build the whole panel: svg, legend, sidebar, and the data for the card."""
    in_place, stacked = plan_labels(areas, shapes, code=code, name=name,
                                    stack_codes=stack_codes, min_w=min_w)
    seen = {code(a) for a, *_ in in_place} | {code(a) for a, _ in stacked}
    missing = [name(a) for a in areas if code(a) not in seen]
    assert not missing, f'areas with no label at all: {missing}'

    shp, lab, lines, boxes = [], [], [], []
    for a in areas:
        sh = shapes.get(a['_key'])
        if not sh: continue
        shp.append(f'<path class="mp-sh" d="{sh["d"]}" fill="{PAL.fill(value(a))}" '
                   f'stroke="#efe6d3" stroke-width="0.8" data-k="{code(a)}" tabindex="0" '
                   f'role="img" aria-label="{name(a)}: {value(a):.2f} births per woman, '
                   f'{PAL.label(value(a))}"/>')
    for a, sh, txt in in_place:
        cx, cy = sh['c']; on = PAL.on(value(a))
        lab.append(
          f'<g class="mp-lb" data-k="{code(a)}" aria-hidden="true">'
          f'<text x="{cx:.1f}" y="{cy-1.5:.1f}" fill="{on}" font-size="{LABEL_FS}" '
          f'text-anchor="middle" font-family="JetBrains Mono,monospace" '
          f'font-weight="700">{txt}</text>'
          f'<text x="{cx:.1f}" y="{cy+12:.1f}" fill="{on}" font-size="{VALUE_FS}" '
          f'text-anchor="middle" font-family="JetBrains Mono,monospace">'
          f'{value(a):.2f}</text></g>')
    sy, dy = stack_top, stack_step
    for a, sh in sorted(stacked, key=lambda r: (r[1]['c'][1], r[1]['c'][0])):
        cx, cy = sh['c']; f = PAL.fill(value(a)); on = PAL.on(value(a))
        lines.append(f'<line class="mp-ld" data-k="{code(a)}" x1="{cx:.1f}" y1="{cy:.1f}" '
                     f'x2="{stack_x-6:.1f}" y2="{sy+10:.1f}" stroke="rgba(12,26,51,.45)" '
                     f'stroke-width="0.9"/>')
        boxes.append(
          f'<g class="mp-lb" data-k="{code(a)}" aria-hidden="true">'
          # District of Columbia is twice the length of Vermont, so the name
          # type shrinks to fit rather than running out of its own box
          f'<rect x="{stack_x:.1f}" y="{sy:.1f}" width="{STACK_W}" height="24" rx="5" fill="{f}"/>'
          f'<text x="{stack_x+8:.1f}" y="{sy+16.5:.1f}" fill="{on}" '
          f'font-size="{min(LABEL_FS, (STACK_W-62)/(len(name(a))*0.60)):.1f}" '
          f'font-family="JetBrains Mono,monospace" font-weight="700">{name(a)}</text>'
          f'<text x="{stack_x+STACK_W-8:.1f}" y="{sy+16.5:.1f}" fill="{on}" '
          f'font-size="{LABEL_FS}" text-anchor="end" '
          f'font-family="JetBrains Mono,monospace">{value(a):.2f}</text></g>')
        sy += dy

    # the stack has to fit the canvas, or a name would be drawn off the bottom
    if stack_h is not None:
        assert sy <= stack_h, (f'{len(stacked)} stacked labels run to y={sy:.0f}, '
                               f'past the {stack_h:.0f}-unit canvas')

    data = json.dumps({code(a): card_html(a) for a in areas},
                      separators=(',', ':'), ensure_ascii=False)

    return (f'<div class="mpanel" id="{pid}">'
            f'<div class="mp-map">'
            f'<svg class="map" viewBox="{viewbox}" xmlns="http://www.w3.org/2000/svg">'
            f'{"".join(shp)}{"".join(lines)}{"".join(lab)}{"".join(boxes)}</svg>'
            f'<div class="lgrow"><span class="lgcap">births per woman</span>'
            f'{PAL.legend_compact()}'
            + (f'<span class="lgbadge">{badge}</span>' if badge else '') +
            f'</div>'
            + (f'<div class="scalenote">{note}</div>' if note else '') +
            f'</div>'
            f'<aside class="mp-side" aria-label="Area detail">'
            f'<div class="mp-card" id="{pid}-card" aria-live="polite">{default_card}</div>'
            f'</aside></div>'
            f'<script id="{pid}-data" type="application/json">{data}</script>')


CSS = """
/* One locked composition: the map and its card sit side by side at a fixed
   height, nothing inside scrolls, nothing is clipped. */
.mpanel{display:grid;grid-template-columns:1fr minmax(300px,344px);gap:22px;
 align-items:stretch;margin-top:16px}
.mp-map{display:flex;flex-direction:column;min-width:0}
.mp-map svg.map{width:100%;height:auto;display:block;flex:0 0 auto;
 max-height:clamp(280px,calc(100vh - 450px),560px)}
 /* the cap tracks the viewport so the whole panel clears the fold on a laptop;
    the svg letterboxes rather than scrolling or clipping */
.mp-map .lgrow{display:flex;gap:11px;flex-wrap:wrap;align-items:center;margin-top:10px;
 padding-top:9px;border-top:1px solid var(--line);font-family:'JetBrains Mono',monospace;
 font-size:.6rem;letter-spacing:.04em;color:var(--muted)}
.mp-map .lgcap{letter-spacing:.11em;text-transform:uppercase;font-size:.55rem}
.mp-map .lg i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;
 vertical-align:-2px;box-shadow:inset 0 0 0 1px rgba(12,26,51,.22)}
.mp-map .lgbadge{margin-left:auto;font-size:.55rem;letter-spacing:.13em;text-transform:uppercase;
 color:#7a5410;background:rgba(169,120,30,.15);border:1px solid rgba(169,120,30,.4);
 border-radius:5px;padding:3px 8px;font-weight:700}
.mp-map .scalenote{margin-top:6px;font-size:.72rem;color:var(--muted);line-height:1.45}
.mp-map .scalenote a{color:var(--gold)}
.mp-sh{cursor:pointer;transition:opacity .11s}
.mp-sh:focus{outline:none}
.mpanel.act .mp-sh{opacity:.36}
.mpanel.act .mp-sh.on{opacity:1;stroke:#0c1a33;stroke-width:1.9}
.mp-lb{pointer-events:none;transition:opacity .11s}
.mpanel.act .mp-lb{opacity:.32}
.mpanel.act .mp-lb.on{opacity:1}
.mp-ld{pointer-events:none;transition:opacity .11s}
.mpanel.act .mp-ld{opacity:.3}
.mpanel.act .mp-ld.on{opacity:1}
.mp-side{display:flex;flex-direction:column;min-width:0}
.mp-card{flex:1 1 auto;display:flex;flex-direction:column;border:1px solid var(--line);
 border-radius:13px;background:#fffefb;padding:18px 19px}
.mp-card .ch{font-family:'Newsreader',serif;font-size:1.5rem;font-weight:600;color:var(--ink);
 line-height:1.14;letter-spacing:-.012em}
.mp-card .cs{font-family:'JetBrains Mono',monospace;font-size:.58rem;letter-spacing:.12em;
 text-transform:uppercase;color:var(--muted);margin-top:5px}
.mp-card .cv{font-family:'JetBrains Mono',monospace;font-size:2.5rem;font-weight:700;
 line-height:1;margin:12px 0 3px;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.mp-card .cb{font-family:'JetBrains Mono',monospace;font-size:.6rem;letter-spacing:.1em;
 text-transform:uppercase;color:var(--muted)}
.mp-card dl{display:grid;grid-template-columns:1fr auto;gap:0 12px;margin-top:9px;
 padding-top:9px;border-top:1px solid var(--line)}
.mp-card dt{font-size:.8rem;color:var(--body);padding:2.5px 0;border-bottom:1px solid rgba(12,26,51,.055)}
.mp-card dd{font-family:'JetBrains Mono',monospace;font-size:.8rem;font-weight:700;
 color:var(--ink);text-align:right;font-variant-numeric:tabular-nums;padding:2.5px 0;
 border-bottom:1px solid rgba(12,26,51,.055)}
.mp-card dt:last-of-type,.mp-card dd:last-of-type{border-bottom:0}
.mp-card .sp{margin-top:auto;padding-top:14px;line-height:0}
.mp-card .sp i{display:inline-block;width:11px;margin-right:4px;vertical-align:bottom;border-radius:1px}
.mp-card .spl{font-family:'JetBrains Mono',monospace;font-size:.56rem;color:var(--muted);
 letter-spacing:.06em;margin-top:6px;line-height:1.5}
.mp-card .foot-hint{margin-top:auto;padding-top:14px;font-family:'JetBrains Mono',monospace;
 font-size:.56rem;letter-spacing:.06em;color:var(--muted);line-height:1.6}
/* On a short viewport the card, not the map, is what pushes the panel below
   the fold -- so the secondary block folds away rather than the panel gaining
   a scrollbar. The map and the card's own figure are never dropped. */
@media(max-height:880px){.mp-card .cblock.lo,.mp-card .foot-hint{display:none}}
@media(max-height:760px){.mp-card .cv{font-size:2.1rem;margin-top:9px}
 .mp-card .sp{display:none}}
@media(max-width:980px){.mpanel{grid-template-columns:1fr;gap:14px}
 .mp-card{min-height:0}
 .mp-card .cblock.lo,.mp-card .foot-hint{display:revert}}
"""

JS = """<script>
(function(){
 document.querySelectorAll('.mpanel').forEach(function(panel){
  var pid=panel.id;
  var card=document.getElementById(pid+'-card');
  var src=document.getElementById(pid+'-data');
  if(!card||!src) return;
  var DATA={}; try{ DATA=JSON.parse(src.textContent); }catch(e){ return; }
  var base=card.innerHTML;
  var shapes={}, marks={};
  panel.querySelectorAll('.mp-sh[data-k]').forEach(function(n){ shapes[n.dataset.k]=n; });
  panel.querySelectorAll('.mp-lb[data-k],.mp-ld[data-k]').forEach(function(n){
    (marks[n.dataset.k]=marks[n.dataset.k]||[]).push(n); });
  var cur=null;
  function set(k){
   if(k===cur) return; cur=k;
   panel.classList.toggle('act', !!k);
   Object.keys(shapes).forEach(function(j){ shapes[j].classList.toggle('on', j===k); });
   Object.keys(marks).forEach(function(j){
    marks[j].forEach(function(n){ n.classList.toggle('on', j===k); }); });
   card.innerHTML = (k && DATA[k]) ? DATA[k] : base;
  }
  Object.keys(shapes).forEach(function(k){
   shapes[k].addEventListener('mouseenter',function(){set(k)});
   shapes[k].addEventListener('focus',function(){set(k)});
  });
  panel.addEventListener('mouseleave',function(){set(null)});
 });
})();
</script>"""
