#!/usr/bin/env python3
"""Add the Human Capital Adjusted Demographic Health toggle to the SPA.

v3 is not a re-scoring. The four v2 pillars keep their relative weights and are
rescaled to 85%, so the composite collapses to an identity:

    v3 = 0.85 * v2 + 0.15 * HCQ

which _build_hcq_series.py asserts against dhi_v3_preview.json. That means the
toggle needs no second score blob -- only the HCQ series -- and the two indices
can never drift apart, because one is computed from the other at render time.

Also replaces the HCQ blob already embedded in the page, which was built before
the Ukraine and Cuba restatements and which back-filled 2020 education levels to
1965 for the fifteen countries that have no earlier observation.

Patches dhi_globe.html in place and mirrors to the four public copies.
"""
import io, json, re, shutil, sys

SRC = 'dhi_globe.html'
MIRRORS = ['public/index.html', 'public/dhi/index.html', 'public/insights/index.html']
s = io.open(SRC, encoding='utf-8').read()
orig_len = len(s)

def rep(a, b, n=1):
    global s
    assert s.count(a) == n, f'expected {n} of {a[:70]!r}, found {s.count(a)}'
    s = s.replace(a, b)

def replace_const(name, newblob):
    """Swap a `const NAME={...};` blob by brace matching, not regex."""
    global s
    key = f'const {name}='
    i = s.index(key) + len(key)
    depth = 0; j = i; instr = False; esc = False
    while j < len(s):
        c = s[j]
        if instr:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == '"': instr = False
        else:
            if c == '"': instr = True
            elif c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0: break
        j += 1
    old = s[i:j+1]
    s = s[:i] + newblob + s[j+1:]
    return len(old), len(newblob)

# ---------------------------------------------------------------- 1. data
blob = io.open('_hcq_blob.json', encoding='utf-8').read().strip()
prof = io.open('_hcq_profile.json', encoding='utf-8').read().strip()
print('HCQ_DATA    %d -> %d bytes' % replace_const('HCQ_DATA', blob))
print('HCQ_PROFILE %d -> %d bytes' % replace_const('HCQ_PROFILE', prof))

# ---------------------------------------------------------------- 2. state
rep("let scoreMode='dhi';",
    "let scoreMode='dhi';\n"
    "/* Human Capital Adjusted Demographic Health (DHI v3): the four v2 pillars\n"
    "   rescaled to 85% plus HCQ at 15%, which reduces exactly to\n"
    "   0.85*v2 + 0.15*HCQ. Computed at render time so the two indices cannot\n"
    "   drift apart. */\n"
    "let hcAdj=false;\n"
    "const HC_W=0.15;\n"
    "function hcAdjust(base,c){\n"
    "  if(!hcAdj||base==null) return base;\n"
    "  var q=hcqAt(c);\n"
    "  return q==null?null:(1-HC_W)*base+HC_W*q;\n"
    "}\n"
    "function indexName(){return hcAdj?'Human Capital Adjusted Demographic Health':'Demographic Health Index';}\n"
    "function indexShort(){return hcAdj?'HC-adjusted DHI':'DHI score';}\n")

# a missing HCQ year must stay missing; the old helper silently substituted 2025
rep("function hcqAt(c){ if(!c||!c.iso) return null; var yy=Math.min(2025,+(years[yi])); "
    "var hh=HCQ_DATA[c.iso]; if(!hh) return null; return (hh[String(yy)]!=null)?hh[String(yy)]:"
    "(hh['2025']!=null?hh['2025']:null); }",
    "function hcqAt(c){\n"
    "  if(!c||!c.iso) return null;\n"
    "  var hh=HCQ_DATA[c.iso]; if(!hh) return null;\n"
    "  var y=+(years[yi]);\n"
    "  /* Education is not projected here, so beyond 2025 the human-capital term\n"
    "     is HELD at its 2025 level -- stated in the map subtitle, not hidden. */\n"
    "  if(y>2025) return hh['2025']!=null?hh['2025']:null;\n"
    "  var v=hh[String(y)];\n"
    "  return v==null?null:v;   /* no silent fall-back to 2025 */\n"
    "}")

# ---------------------------------------------------------------- 3. scores
rep("""function scoreAt(c){
  if(scoreMode!=='dhi') return curScore(c);
  const y=String(years[yi]);
  if(variant!=='med'&&c.proj&&c.proj[y]&&c.proj[y][variant]!=null) return c.proj[y][variant];
  return c.scores[y];
}""",
"""function dhiBase(c){
  const y=String(years[yi]);
  if(variant!=='med'&&c.proj&&c.proj[y]&&c.proj[y][variant]!=null) return c.proj[y][variant];
  return c.scores?c.scores[y]:null;
}
function scoreAt(c){
  if(scoreMode!=='dhi') return curScore(c);
  return hcAdjust(dhiBase(c),c);
}""")

rep("""  if(variant!=='med'&&c.proj&&c.proj[y]&&c.proj[y][variant]!=null) return c.proj[y][variant];
  return c.scores?c.scores[y]:null;
}
function drawTraj(c)""",
"""  return hcAdjust(dhiBase(c),c);
}
function drawTraj(c)""")

# ---------------------------------------------------------------- 4. rankings
rep("function score25(c)" , "function score25(c)", 0)  # guard: name is free
rep("""function trendOf(c){
  const a=c.scores['2015'],b=c.scores['2025'];""",
"""/* The rankings view is a 2025 snapshot, so it adjusts against 2025 HCQ
   directly rather than going through the year-slider helpers. */
function hcq25(c){ var h=c&&c.iso?HCQ_DATA[c.iso]:null; return (h&&h['2025']!=null)?h['2025']:null; }
function score25(c){
  var b=c.scores['2025'];
  if(!hcAdj||b==null) return b;
  var q=hcq25(c); return q==null?null:0.85*b+0.15*q;
}
function trendOf(c){
  const a=c.scores['2015'],b=c.scores['2025'];""")

rep("function aggScore(mem){let ws=0,w=0;mem.forEach(c=>{const p=c.pop||0.001;ws+=c.scores['2025']*p;w+=p;});return w?ws/w:0;}",
    "function aggScore(mem){let ws=0,w=0;mem.forEach(c=>{const v=score25(c);if(v==null)return;"
    "const p=c.pop||0.001;ws+=v*p;w+=p;});return w?ws/w:0;}")

rep("""  pool.sort((a,b)=>b.scores['2025']-a.scores['2025']);
  list.innerHTML=pool.map((c,i)=>{
    const s=c.scores['2025'],t=trendOf(c);""",
"""  pool.sort((a,b)=>(score25(b)==null?-1e9:score25(b))-(score25(a)==null?-1e9:score25(a)));
  list.innerHTML=pool.map((c,i)=>{
    const s=score25(c),t=trendOf(c);""")

rep("""      '<span class=rsc style="color:'+ramp(s)+'">'+s.toFixed(1)+'</span>'+trendMark(t)+'</div>';""",
"""      '<span class=rsc style="color:'+(s==null?'#8a7f66':ramp(s))+'">'+(s==null?'\\u2014':s.toFixed(1))+'</span>'+trendMark(t)+'</div>';""")

rep("""    const s=c.scores['2025'], b=band(s), t=trendOf(c), pil=c.pillars['2025']||[0,0,0,0];""",
"""    const s=score25(c), b=band(s==null?0:s), t=trendOf(c), pil=c.pillars['2025']||[0,0,0,0];""")

# the legend heading names whichever index is showing
rep("function pillarLabel(){return ({dhi:'DHI score',",
    "function pillarLabel(){return ({dhi:indexShort(),")

# The panel's pillar bars must add up to the headline above them. Under the
# adjustment the four weights are rescaled to 85% and HCQ is shown as the fifth
# bar, so the breakdown still sums to the score on display.
rep("""  if(pil){ for(const[idx,nm,wt] of [[0,'Fertility Strength',34],[2,'Population Momentum',28],[1,'Workforce Sustainability',22],[3,'Migration Reliance',16]]){
    const v=pil[idx], contrib=v*wt/100;
    ph+='<div class=pbar><div class=pl><span>'+nm+'</span><b>'+contrib.toFixed(1)+'<span class="pb-of">/'+wt+'</span></b></div><div class=pt><div class=pf style="width:'+Math.max(2,v)+'%;background:'+ramp(v)+'"></div></div></div>';
  }}""",
"""  if(pil){ const k=hcAdj?0.85:1;
    for(const[idx,nm,wt] of [[0,'Fertility Strength',34],[2,'Population Momentum',28],[1,'Workforce Sustainability',22],[3,'Migration Reliance',16]]){
    const w=wt*k, v=pil[idx], contrib=v*w/100;
    ph+='<div class=pbar><div class=pl><span>'+nm+'</span><b>'+contrib.toFixed(1)+'<span class="pb-of">/'+(k===1?wt:w.toFixed(1))+'</span></b></div><div class=pt><div class=pf style="width:'+Math.max(2,v)+'%;background:'+ramp(v)+'"></div></div></div>';
  }
    if(hcAdj){ const q=hcqAt(c);
      ph+= (q==null)
        ? '<div class=pbar><div class=pl><span>Human Capital &amp; Fertility Quality</span><b>\\u2014<span class="pb-of">/15</span></b></div><div class=pt></div></div>'
        : '<div class=pbar><div class=pl><span>Human Capital &amp; Fertility Quality</span><b>'+(q*0.15).toFixed(1)+'<span class="pb-of">/15</span></b></div><div class=pt><div class=pf style="width:'+Math.max(2,q)+'%;background:'+ramp(q)+'"></div></div></div>';
    }
  }""")

# c.rank is the stored v2 rank. Showing it beside an adjusted score put
# "Rank 16" next to Israel's 83.4, whose rank under the adjustment is 5.
rep("""function score25(c){""",
"""let _rk3=null;
function rank25(c){
  if(!hcAdj) return c.rank;
  if(!_rk3){
    _rk3={};
    const pool=(typeof ALLC!=='undefined'?ALLC:[]).map(function(x){return [x.iso,score25(x)];})
      .filter(function(p){return p[1]!=null;})
      .sort(function(a,b){return b[1]-a[1];});
    pool.forEach(function(p,i){_rk3[p[0]]=i+1;});
  }
  return _rk3[c.iso]||null;
}
function score25(c){""")

rep("document.getElementById('cp-rank').textContent=(c.rank?'Rank '+c.rank+' of 236 ':'')",
    "document.getElementById('cp-rank').textContent=(rank25(c)?'Rank '+rank25(c)+' of 236 ':'')")
rep("'<div class=\"pf-meta\"><span>Rank <b>'+(c.rank||'&mdash;')+'</b> of 236</span>",
    "'<div class=\"pf-meta\"><span>Rank <b>'+(rank25(c)||'&mdash;')+'</b> of 236</span>")
rep("'<div class=\"ft-meta\">Rank <b>'+(c.rank||'\u2014')+'</b> of 236<br>'+",
    "'<div class=\"ft-meta\">Rank <b>'+(rank25(c)||'\u2014')+'</b> of 236<br>'+")

# ---------------------------------------------------------------- 5. the control
SEG = ('<div class="rgrp"><div class="rlbl">Index</div>'
       '<div class="hcseg" id="hcSegMap" role="group" aria-label="Index version">'
       '<button data-hc="0" class="on" title="DHI v2.0 \u2014 the four demographic pillars">Standard</button>'
       '<button data-hc="1" title="DHI v3.0 \u2014 the four pillars at 85% plus Human Capital '
       '&amp; Fertility Quality at 15%">HC-adjusted</button></div>'
       '<div class="hcnote" id="hcNoteMap"></div></div>')
rep('<div class="rgrp"><div class="rlbl">Colour map by</div>', SEG + '<div class="rgrp"><div class="rlbl">Colour map by</div>')

rep('<div class="rk-subnote" id="rk-subnote"></div>',
    '<div class="hcseg rk-hcseg" id="hcSegRk" role="group" aria-label="Index version">'
    '<button data-hc="0" class="on">Standard</button>'
    '<button data-hc="1">HC-adjusted</button></div>'
    '<div class="rk-subnote" id="rk-subnote"></div>')

rep('<div class="foot">DHI v2.0 &middot; WPP 2024 baseline with NSO overrides',
    '<div class="foot" id="railFoot">DHI v2.0 &middot; WPP 2024 baseline with NSO overrides')

# ---------------------------------------------------------------- 6. styles
rep('.scoreseg{', """
.hcseg{display:flex;gap:0;border:1px solid rgba(12,26,51,.22);border-radius:9px;overflow:hidden;background:rgba(255,253,248,.06)}
.hcseg button{flex:1;appearance:none;border:0;background:transparent;cursor:pointer;padding:7px 9px;
 font-family:'JetBrains Mono',monospace;font-size:.58rem;letter-spacing:.09em;text-transform:uppercase;
 font-weight:700;color:inherit;opacity:.62;transition:background .13s,opacity .13s}
.hcseg button+button{border-left:1px solid rgba(12,26,51,.18)}
.hcseg button:hover{opacity:.9}
.hcseg button.on{opacity:1;background:rgba(169,120,30,.26);box-shadow:inset 0 -2px 0 #a9781e}
.hcnote{margin-top:6px;font-size:.62rem;line-height:1.45;opacity:.72}
.rk-hcseg{max-width:260px;margin:8px 0 0}
@media(max-width:860px){.rk-hcseg{max-width:none}}
.scoreseg{""")

# ---------------------------------------------------------------- 7. wiring
WIRE = """<script>(function(){
 /* One piece of state, two controls, every surface re-rendered from it. */
 function label(on){
  var f=document.getElementById('railFoot');
  if(f) f.innerHTML=(on?'DHI v3.0 &middot; human capital adjusted &middot; ':'DHI v2.0 &middot; ')
    +'WPP 2024 baseline with NSO overrides &middot; geometry Natural Earth 1:50m';
  var n=document.getElementById('hcNoteMap');
  if(n) n.innerHTML=on
    ? 'Four pillars at 85% + Human Capital &amp; Fertility Quality at 15%. Education is not projected, so after 2025 the human-capital term is held at its 2025 level.'
    : 'The four demographic pillars only.';
  var sn=document.getElementById('rk-subnote');
  if(sn&&on&&!sn.dataset.hcBase) sn.dataset.hcBase=sn.textContent||'';
  try{
   var st=document.querySelector('#view-world .stage-subtitle');
   if(st){var l=st.querySelector('.stage-st-l'),r=st.querySelector('.stage-st-r');
    if(l) l.textContent=on?'Human Capital Adjusted Demographic Health':'Demographic Health Index';
    if(r) r.textContent=on
      ? 'the four pillars at 85% plus human capital & fertility quality at 15% \\u00b7 0\\u2013100'
      : 'populations most able to renew themselves through their own births \\u00b7 0\\u2013100';}
  }catch(e){}
  document.querySelectorAll('.hcseg').forEach(function(sg){
   sg.querySelectorAll('button').forEach(function(b){
    b.classList.toggle('on', (b.dataset.hc==='1')===on);
    b.setAttribute('aria-pressed', String((b.dataset.hc==='1')===on));
   });
  });
 }
 function setMode(on){
  if(typeof hcAdj==='undefined') return;
  if(hcAdj===on) return;
  hcAdj=on; try{ _rk3=null; }catch(e){} label(on);
  try{ if(typeof renderLegend==='function') renderLegend(); }catch(e){}
  try{ if(window.wmPaintSide) window.wmPaintSide(); }catch(e){}
  try{ if(typeof panelC!=='undefined'&&panelC&&typeof refreshPanel==='function') refreshPanel(); }catch(e){}
  try{ if(typeof invalidate==='function') invalidate(); if(typeof render==='function') render(); }catch(e){}
  try{ if(typeof rkRenderList==='function') rkRenderList(); }catch(e){}
  try{ if(typeof rkSel!=='undefined'&&rkSel&&typeof rkSelect==='function') rkSelect(rkSel); }catch(e){}
 }
 document.addEventListener('click',function(e){
  var b=e.target.closest('.hcseg button[data-hc]'); if(!b) return;
  setMode(b.dataset.hc==='1');
 });
 label(false);
})();</script>
</body>"""
rep('</body>', WIRE, 1)

io.open(SRC, 'w', encoding='utf-8').write(s)
print(f'{SRC}: {orig_len:,} -> {len(s):,} chars')
for m in MIRRORS:
    shutil.copyfile(SRC, m)
print('mirrored to', ', '.join(MIRRORS))
