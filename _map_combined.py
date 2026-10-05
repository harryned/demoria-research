#!/usr/bin/env python3
"""The map panel used on both subnational pages.

Labels printed in place -- full name wherever the shape is big enough to hold
one, the abbreviation where it is not, and a leader-line stack at the right for
the handful too small for either. Alongside it a sidebar that always lists every
area by its full name, with a detail card that fills in as you point at the map.

So the value is legible without any interaction, the full names are always on
the page, and the supporting detail is one hover away. The card content is
pre-rendered per area in Python and embedded as data, so there is no templating
at runtime.
"""
import json
import _tfr_palette as PAL

LABEL_FS = 13.0            # in-place name size, in projected units
VALUE_FS = 12.0
CHAR_W   = 0.60 * LABEL_FS # JetBrains Mono advance at the in-place label size
MIN_H    = 28.0            # a shape shorter than this cannot hold two lines
STACK_W  = 198.0           # leader-line label box

def plan_labels(areas, shapes, *, code, name, stack_codes, min_w=30.0):
    """Decide, per area, whether the full name fits, the abbreviation fits, or
    it has to go to the stack. Returns (in_place, stacked)."""
    in_place, stacked = [], []
    for a in areas:
        sh = shapes.get(a['_key'])
        if not sh or not sh['c']:
            continue
        bw, bh = sh['box']
        c, n = code(a), name(a)
        if c in stack_codes or bw < min_w:
            stacked.append((a, sh)); continue
        fits_full = len(n)*CHAR_W <= bw*0.92 and bh >= MIN_H
        in_place.append((a, sh, n if fits_full else c))
    return in_place, stacked


def panel(areas, shapes, *, pid, code, name, value, card_html, meta_line,
          viewbox, stack_codes, stack_x, default_card, note='', min_w=30.0):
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
    sy, dy = 24.0, 33.0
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

    rows = ''.join(
      f'<div class="mp-it" data-k="{code(a)}" tabindex="0" role="button" '
      f'aria-label="Show detail for {name(a)}">'
      f'<i style="background:{PAL.fill(value(a))}"></i>'
      f'<span class="n">{name(a)}<em>{meta_line(a)}</em></span>'
      f'<b style="color:{PAL.text(value(a))}">{value(a):.2f}</b></div>'
      for a in sorted(areas, key=lambda r: -value(r)))

    data = json.dumps({code(a): card_html(a) for a in areas},
                      separators=(',', ':'), ensure_ascii=False)

    return (f'<div class="mpanel" id="{pid}">'
            f'<div class="mp-map">'
            f'<svg class="map" viewBox="{viewbox}" xmlns="http://www.w3.org/2000/svg">'
            f'{"".join(shp)}{"".join(lines)}{"".join(lab)}{"".join(boxes)}</svg>'
            f'<div class="lgrow">{PAL.legend()}</div>'
            + (f'<div class="scalenote">{note}</div>' if note else '') +
            f'</div>'
            f'<aside class="mp-side" aria-label="Area detail">'
            f'<div class="mp-card" id="{pid}-card" aria-live="polite">{default_card}</div>'
            f'<div class="mp-lh">All areas, highest first</div>'
            f'<div class="mp-list" id="{pid}-list">{rows}</div>'
            f'</aside></div>'
            f'<script id="{pid}-data" type="application/json">{data}</script>')


CSS = """
.mpanel{display:grid;grid-template-columns:1fr 326px;gap:18px;align-items:start;margin-top:14px}
.mp-map svg.map{width:100%;height:auto;display:block}
.mp-sh{cursor:pointer;transition:opacity .11s}
.mp-sh:focus{outline:none}
.mpanel.act .mp-sh{opacity:.34}
.mpanel.act .mp-sh.on{opacity:1;stroke:#0c1a33;stroke-width:1.9}
.mp-lb{pointer-events:none;transition:opacity .11s}
.mpanel.act .mp-lb{opacity:.3}
.mpanel.act .mp-lb.on{opacity:1}
.mp-ld{pointer-events:none}
.mp-side{position:sticky;top:62px}
.mp-card{border:1px solid var(--line);border-radius:12px;background:#fffefb;padding:13px 15px;min-height:188px}
.mp-card .ch{font-family:'Newsreader',serif;font-size:1.24rem;font-weight:600;color:var(--ink);line-height:1.2}
.mp-card .cs{font-family:'JetBrains Mono',monospace;font-size:.57rem;letter-spacing:.11em;
 text-transform:uppercase;color:var(--muted);margin-top:3px}
.mp-card .cv{font-family:'JetBrains Mono',monospace;font-size:2.1rem;font-weight:700;
 line-height:1;margin:9px 0 2px;font-variant-numeric:tabular-nums}
.mp-card .cb{font-family:'JetBrains Mono',monospace;font-size:.58rem;letter-spacing:.09em;
 text-transform:uppercase;color:var(--muted)}
.mp-card dl{display:grid;grid-template-columns:1fr auto;gap:3px 10px;margin-top:11px;
 padding-top:10px;border-top:1px solid var(--line)}
.mp-card dt{font-size:.78rem;color:var(--body)}
.mp-card dd{font-family:'JetBrains Mono',monospace;font-size:.78rem;font-weight:700;
 color:var(--ink);text-align:right;font-variant-numeric:tabular-nums}
.mp-card .sp{margin-top:10px;line-height:0}
.mp-card .sp i{display:inline-block;width:9px;margin-right:3px;vertical-align:bottom;border-radius:1px}
.mp-card .spl{font-family:'JetBrains Mono',monospace;font-size:.54rem;color:var(--muted);
 letter-spacing:.06em;margin-top:4px}
.mp-lh{font-family:'JetBrains Mono',monospace;font-size:.56rem;letter-spacing:.12em;
 text-transform:uppercase;color:var(--muted);margin:14px 0 6px}
.mp-list{max-height:420px;overflow-y:auto;border:1px solid var(--line);border-radius:12px;background:#fffefb}
.mp-it{display:grid;grid-template-columns:11px 1fr auto;gap:9px;align-items:center;
 padding:7px 11px;border-bottom:1px solid rgba(12,26,51,.06);cursor:pointer}
.mp-it:last-child{border-bottom:0}
.mp-it:hover,.mp-it.on,.mp-it:focus{background:rgba(169,120,30,.11);outline:none}
.mp-it i{width:11px;height:23px;border-radius:3px;display:block}
.mp-it .n{font-weight:600;color:var(--ink);font-size:.85rem;line-height:1.2}
.mp-it .n em{display:block;font-style:normal;font-family:'JetBrains Mono',monospace;
 font-size:.55rem;letter-spacing:.05em;color:var(--muted);font-weight:400;margin-top:1px}
.mp-it b{font-family:'JetBrains Mono',monospace;font-size:.95rem;font-variant-numeric:tabular-nums}
@media(max-width:900px){.mpanel{grid-template-columns:1fr}.mp-side{position:static}
 .mp-list{max-height:320px}}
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
  var shapes={}, labels={}, items={};
  panel.querySelectorAll('.mp-sh[data-k]').forEach(function(n){ shapes[n.dataset.k]=n; });
  panel.querySelectorAll('.mp-it[data-k]').forEach(function(n){ items[n.dataset.k]=n; });
  panel.querySelectorAll('.mp-lb[data-k]').forEach(function(n){
    (labels[n.dataset.k]=labels[n.dataset.k]||[]).push(n); });
  var cur=null;
  function set(k,scroll){
   if(k===cur) return; cur=k;
   panel.classList.toggle('act', !!k);
   Object.keys(shapes).forEach(function(j){ shapes[j].classList.toggle('on', j===k); });
   Object.keys(labels).forEach(function(j){
    labels[j].forEach(function(n){ n.classList.toggle('on', j===k); }); });
   Object.keys(items).forEach(function(j){ items[j].classList.toggle('on', j===k); });
   card.innerHTML = (k && DATA[k]) ? DATA[k] : base;
   if(k && scroll && items[k]) items[k].scrollIntoView({block:'nearest'});
  }
  Object.keys(shapes).forEach(function(k){
   shapes[k].addEventListener('mouseenter',function(){set(k,true)});
   shapes[k].addEventListener('focus',function(){set(k,true)});
  });
  Object.keys(items).forEach(function(k){
   items[k].addEventListener('mouseenter',function(){set(k,false)});
   items[k].addEventListener('focus',function(){set(k,false)});
   items[k].addEventListener('click',function(){set(k,false)});
  });
  panel.addEventListener('mouseleave',function(){set(null)});
 });
})();
</script>"""
