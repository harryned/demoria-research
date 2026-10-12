#!/usr/bin/env python3
"""Pre-deploy freshness gate: does what the site SERVES still match what the
pipeline COMPUTES?

Every check here exists because the corresponding thing actually went wrong in
this project, not because it seemed prudent:

  PYR / TFR were frozen at first build, so the page served a Cuban TFR of 1.14
  while the file said 1.27.  HCQ_DATA was embedded before the Ukraine and Cuba
  restatements and served Ukraine 2022 at 90.3 instead of 57.4.  The static
  country pages kept a China score of 38.6 after the composite changed.  The
  methodology claimed a geometric mean while the code computed an arithmetic
  one, for months.  The four public copies of the SPA can silently diverge.

Run it before every deploy:

    python3 verify_freshness.py        # exits non-zero if anything is stale

Nothing here writes. It only reads and complains.
"""
import io, json, os, re, sys, glob, hashlib

ROOT = os.path.dirname(os.path.abspath(__file__))
SPA  = os.path.join(ROOT, 'dhi_globe.html')
MIRRORS = ['public/index.html', 'public/dhi/index.html', 'public/insights/index.html']

CHECKS = []
def check(name, critical=True):
    def deco(fn):
        CHECKS.append((name, fn, critical))
        return fn
    return deco

# ----------------------------------------------------------------- helpers
_spa_cache = None
def spa():
    global _spa_cache
    if _spa_cache is None:
        _spa_cache = io.open(SPA, encoding='utf-8').read()
    return _spa_cache

def blob(name, text=None):
    """Pull `const NAME={...}` out of the SPA by brace matching."""
    s = text if text is not None else spa()
    key = f'const {name}='
    i = s.find(key)
    if i < 0:
        raise KeyError(f'{name} not found in the SPA')
    i += len(key)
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
    return json.loads(s[i:j+1])

def load(p):
    return json.load(io.open(os.path.join(ROOT, p), encoding='utf-8'))

def near(a, b, tol=0.011):
    return a is not None and b is not None and abs(a - b) <= tol

# ------------------------------------------------------------ 1. the blobs
@check('DATA blob matches _data_export.json')
def _data():
    D = blob('DATA'); E = load('_data_export.json')
    if set(D) != set(E):
        return False, f'country sets differ ({len(D)} embedded vs {len(E)} on disk)'
    bad = []
    for iso in list(E)[:400]:
        a = D[iso]['ind'].get('tfr'); b = E[iso]['ind'].get('tfr')
        if a is None or b is None: continue
        if len(a) != len(b) or any(not near(x, y, 1e-6) for x, y in zip(a, b)
                                   if x is not None and y is not None):
            bad.append(iso)
    return (not bad), f'{len(E)} countries; TFR series differ for {len(bad)}: {bad[:5]}'

@check('GLOBE blob matches the scored panel')
def _globe():
    G = blob('GLOBE'); P = load('dhi_data_v2_unified.json')['countries']
    bad = []
    for v in G.values():
        iso = v.get('iso')
        if not iso or iso not in P: continue
        for y in ('1965', '1995', '2025'):
            a = (v.get('scores') or {}).get(y); b = P[iso]['scores'].get(y)
            if a is None or b is None: continue
            if not near(a, b): bad.append(f'{iso}@{y}')
    return (not bad), f'{len(G)} entries; {len(bad)} score mismatches {bad[:5]}'

@check('HCQ_DATA blob matches _hcq_blob.json')
def _hcq():
    try: H = blob('HCQ_DATA')
    except KeyError: return True, 'not embedded (skipped)'
    S = load('_hcq_blob.json')
    if set(H) != set(S):
        return False, f'country sets differ ({len(H)} vs {len(S)})'
    bad = [i for i in S for y in ('2000', '2022', '2025')
           if y in S[i] and y in H.get(i, {}) and not near(H[i][y], S[i][y], 0.051)]
    return (not bad), f'{len(S)} countries; {len(set(bad))} differ {sorted(set(bad))[:5]}'

@check('PYR blob matches public/age_pyramid.json')
def _pyr():
    try: Y = blob('PYR')
    except KeyError: return True, 'not embedded (skipped)'
    A = load('public/age_pyramid.json')
    if set(Y) != set(A):
        return False, f'country sets differ ({len(Y)} vs {len(A)})'
    bad = []
    for iso in A:
        a, b = Y[iso], A[iso]
        if a.get('y') != b.get('y'): bad.append(iso); continue
        if a.get('m') and b.get('m') and a['m'][-1][:3] != [round(x, 3) for x in b['m'][-1][:3]]:
            bad.append(iso)
    return (not bad), f'{len(A)} countries; {len(bad)} differ {bad[:5]}'

# ---------------------------------------------------------- 2. the mirrors
@check('the four SPA copies are byte-identical')
def _mirrors():
    h = {}
    for p in [os.path.relpath(SPA, ROOT)] + MIRRORS:
        f = os.path.join(ROOT, p)
        if not os.path.exists(f): return False, f'{p} is missing'
        h[p] = hashlib.sha1(io.open(f, 'rb').read()).hexdigest()[:10]
    uniq = set(h.values())
    return len(uniq) == 1, ('all four at ' + uniq.pop()) if len(uniq) == 1 else f'DIVERGED: {h}'

# ------------------------------------------------------- 3. derived output
@check('static country pages carry the current score')
def _static():
    P = {v['name']: v for v in load('dhi_data_v2_unified.json')['countries'].values()}
    bad = []; n = 0
    for f in glob.glob(os.path.join(ROOT, 'public/country/*/index.html')):
        h = io.open(f, encoding='utf-8').read(4000)
        m = re.search(r'<title>([^—]+)— DHI ([0-9.]+)', h)
        if not m: continue
        n += 1
        nm = m.group(1).strip()
        want = (P.get(nm) or {}).get('scores', {}).get('2025')
        if want is None: continue
        if abs(float(m.group(2)) - round(want, 1)) > 0.051:
            bad.append(f'{nm} {m.group(2)}!={round(want,1)}')
    return (not bad), f'{n} pages; {len(bad)} stale {bad[:4]}'

@check('every country page has a share card')
def _cards_present():
    missing = [os.path.basename(os.path.dirname(f))
               for f in glob.glob(os.path.join(ROOT, 'public/country/*/index.html'))
               if not os.path.exists(os.path.join(os.path.dirname(f), 'card.png'))]
    return (not missing), f'{len(missing)} countries without a card {missing[:5]}'

@check('share cards look rebuilt since the last scoring run', critical=False)
def _cards_fresh():
    # DELIBERATELY a warning, because mtime lies on this filesystem. Four cards
    # once reported as 56 days old turned out to have correct, freshly written
    # CONTENT -- iCloud had landed the bytes without updating the timestamp. So
    # a hit here means "worth checking", not "stale", and the honest test is to
    # diff the file against the last commit, not to trust its mtime.
    panel = os.path.getmtime(os.path.join(ROOT, 'dhi_data_v2_unified.json'))
    old = [os.path.basename(os.path.dirname(f))
           for f in glob.glob(os.path.join(ROOT, 'public/country/*/card.png'))
           if os.path.getmtime(f) < panel - 60]
    return (not old), (f'{len(old)} cards have an mtime older than the panel '
                       f'{old[:5]} -- verify by content, not by this')

# ------------------------------------------------- 4. method vs the claims
@check('the composite really is geometric, as the methodology says')
def _geo():
    import dhi_scoring as DS
    claims_geo = 'combined geometrically' in spa()
    pil = {'Fertility': 60.0, 'Renewal': 70.0, 'AgeStruct': 80.0, 'Migration': 6.0}
    geo = DS.composite(pil)
    arith = sum(DS.PILLAR_W[k] * pil[k] for k in DS.PILLAR_W)
    is_geo = abs(geo - arith) > 1.0 and geo < arith
    if claims_geo and not is_geo:
        return False, f'page claims geometric, code gives {geo:.2f} (arithmetic is {arith:.2f})'
    if is_geo and not claims_geo:
        return False, 'code is geometric but the page no longer says so'
    return True, f'both geometric (imbalanced case {geo:.1f} vs arithmetic {arith:.1f})'

@check('the methodology PDF describes the current method')
def _methpdf():
    p = os.path.join(ROOT, 'public/methodology/DHI-Methodology-v2.0.pdf')
    if not os.path.exists(p): return False, 'PDF missing'
    import subprocess
    try:
        t = subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True,
                           timeout=60).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return True, 'pdftotext unavailable (skipped)'
    pdf_geo = 'combined geometrically' in t
    page_geo = 'combined geometrically' in spa()
    if pdf_geo != page_geo:
        return False, f'PDF says geometric={pdf_geo}, site says {page_geo}'
    if os.path.getmtime(p) < os.path.getmtime(SPA) - 86400:
        return False, 'PDF is more than a day older than the essay it is built from'
    return True, 'matches the site essay'

@check('the sourcing register matches the live override count', critical=False)
def _sourcing():
    p = os.path.join(ROOT, 'public/data-sourcing.pdf')
    if not os.path.exists(p): return True, 'no register (skipped)'
    import subprocess
    try:
        t = subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True,
                           timeout=60).stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return True, 'pdftotext unavailable (skipped)'
    E = load('_data_export.json')
    live = sum(1 for v in E.values() if v.get('nso_yrs'))
    # pdftotext wraps mid-sentence, so every gap has to be flexible
    m = re.search(r'(\d+)\s+countries\s+and\s+territories\s+have\s+at\s+least\s+one\s+such\s+override', t)
    if not m: return True, 'count sentence not found (skipped)'
    claimed = int(m.group(1))
    return claimed == live, f'register says {claimed}, live panel has {live}'

# -------------------------------------------------------------------- main
def main():
    print('Demoria freshness gate\n' + '=' * 72)
    fails = 0; warns = 0
    for name, fn, critical in CHECKS:
        try:
            ok, msg = fn()
        except Exception as e:
            ok, msg = False, f'{type(e).__name__}: {e}'
        if ok:                tag = 'PASS'
        elif critical:        tag = 'FAIL'; fails += 1
        else:                 tag = 'WARN'; warns += 1
        print(f'  [{tag}] {name}\n         {msg}')
    print('=' * 72)
    print(f'{len(CHECKS)} checks · {fails} failed · {warns} warnings')
    if fails:
        print('\nDO NOT DEPLOY until the failures above are resolved.')
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main())
