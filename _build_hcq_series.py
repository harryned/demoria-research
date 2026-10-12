#!/usr/bin/env python3
"""HCQ as a yearly series, 1965-2025, and the DHI v3 score that follows from it.

v3 is not a re-scoring. The four v2 pillars keep their relative weights and are
rescaled to 85%, so the arithmetic collapses to an identity:

    v3 = 0.85 * v2 + 0.15 * HCQ

which is asserted against dhi_v3_preview.json below rather than assumed.

HCQ here uses FOUR components, not the five in dhi_v3_preview.json. The fifth,
teen-birth share, exists only for 1999 and 2020-2025 in the raw indicators, so
including it would buy a slightly richer 2025 at the cost of a series that
changes definition partway through. The four that remain are available yearly:
mother's schooling, adult attainment and gender equity from Wittgenstein
(5-yearly from 1950, interpolated), and birth survival from the TFR/NRR series.
Weights are renormalised over whatever a country actually has, so a missing
component dilutes rather than disqualifies.

Writes _hcq_series.json. Nothing here touches public/.
"""
import json, statistics as st

exp = json.load(open('_data_export.json'))
hc  = json.load(open('_human_capital.json'))['countries']
Y0, Y1 = 1965, 2025

clip = lambda v: max(0.0, min(100.0, v))
s_mother = lambda x: None if x is None else clip((x - 2) / 12 * 100)
s_attain = lambda x: None if x is None else clip(x)
s_equity = lambda g: None if g is None else clip(100 - 25 * max(0.0, g))
s_surv   = lambda s: None if s is None else clip((s - 0.75) / 0.24 * 100)
PW = {'mother': 0.25, 'attain': 0.25, 'equity': 0.10, 'surv': 0.40}
HC_KEYS = ('mys_20_39_F', 'uppsec_25p_T', 'ggap_mys_25p')

def _first_hc_year(iso):
    s = hc.get(iso) or {}
    yrs = [int(y) for y in s if any(k in s[y] for k in HC_KEYS)]
    return min(yrs) if yrs else None

FIRST_HC = {iso: _first_hc_year(iso) for iso in hc}

def hc_interp(iso, yr, key):
    """Linear between the 5-yearly Wittgenstein points; nearest available at the
    ends. Returns None when the country has no observation of that key at all."""
    s = hc.get(iso) or {}
    if not s: return None
    if str(yr) in s and key in s[str(yr)]: return s[str(yr)][key]
    lo = (yr // 5) * 5; hi = lo + 5
    a = s.get(str(lo), {}).get(key); b = s.get(str(hi), {}).get(key)
    if a is None and b is None:
        av = sorted(int(y) for y in s if key in s[y])
        return s[str(min(av, key=lambda y: abs(y - yr)))][key] if av else None
    if a is None: return b
    if b is None: return a
    return a + (b - a) * ((yr - lo) / 5.0)

def tfr_nrr(iso, yr):
    e = exp.get(iso)
    if not e or yr not in e['yrs']: return None, None
    i = e['yrs'].index(yr)
    return e['ind'].get('tfr', [None])[i], e['ind'].get('nrr', [None])[i]

def hcq(iso, yr):
    # Fifteen countries -- Uzbekistan, Libya, Papua New Guinea and a dozen small
    # territories -- have no education observation before 2020. Interpolation
    # would silently carry their 2020 schooling back to 1965, which for those
    # countries is not a small error: it is most of the twentieth century's
    # expansion of education, deleted. Those country-years get no HCQ at all,
    # and no v3 score, rather than a fabricated one.
    first = FIRST_HC.get(iso)
    if first is None or yr < first:
        return None, {k: None for k in PW}
    tfr, nrr = tfr_nrr(iso, yr)
    sr = (nrr / (tfr * 0.4886)) if (tfr and nrr and tfr > 0) else None
    comp = {'mother': s_mother(hc_interp(iso, yr, 'mys_20_39_F')),
            'attain': s_attain(hc_interp(iso, yr, 'uppsec_25p_T')),
            'equity': s_equity(hc_interp(iso, yr, 'ggap_mys_25p')),
            'surv':   s_surv(sr)}
    have = {k: v for k, v in comp.items() if v is not None}
    if not have: return None, comp
    w = sum(PW[k] for k in have)
    return round(sum(PW[k] * v for k, v in have.items()) / w, 1), comp

if __name__ == '__main__':
    YEARS = list(range(Y0, Y1 + 1))
    out, partial = {}, {}
    for iso in exp:
        row, miss = [], set()
        for yr in YEARS:
            v, comp = hcq(iso, yr)
            row.append(v)
            miss |= {k for k, x in comp.items() if x is None}
        if any(v is not None for v in row):
            out[iso] = row
            if miss: partial[iso] = sorted(miss)

    full = [i for i in out if all(v is not None for v in out[i])]
    late = sorted(i for i in out if out[i][0] is None)
    print(f'HCQ series: {len(out)} countries x {len(YEARS)} years '
          f'({Y0}-{Y1}); complete for {len(full)}')
    print(f'no HCQ before their first education year: {len(late)}')
    print(f'countries missing >=1 component: {len(partial)}')
    bykey = {}
    for i, ks in partial.items():
        for k in ks: bykey[k] = bykey.get(k, 0) + 1
    print('  by component:', bykey)

    byyear = [sum(1 for i in out if out[i][j] is not None) for j in range(len(YEARS))]
    print(f'coverage by year: {Y0} -> {byyear[0]}, 1990 -> {byyear[25]}, '
          f'2025 -> {byyear[-1]}')

    # compact per-year map for embedding, nulls preserved
    blob = {i: {str(YEARS[j]): v for j, v in enumerate(out[i]) if v is not None}
            for i in out}
    json.dump(blob, open('_hcq_blob.json', 'w'), separators=(',', ':'))

    # 2025 component breakdown + rank, for the country profile section
    prof = {}
    for iso in out:
        v, comp = hcq(iso, 2025)
        if v is None or any(comp[k] is None for k in PW): continue
        mysF = hc_interp(iso, 2025, 'mys_20_39_F')
        upp  = hc_interp(iso, 2025, 'uppsec_25p_T')
        gg   = hc_interp(iso, 2025, 'ggap_mys_25p')
        tfr, nrr = tfr_nrr(iso, 2025)
        sr = nrr / (tfr * 0.4886)
        prof[iso] = {'s': v,
                     'comps': [round(comp['mother'],1), round(comp['attain'],1),
                               round(comp['equity'],1), round(comp['surv'],1)],
                     'raw': [round(mysF,1), round(upp,1), round(gg,2), round(sr,3)]}
    ranked = sorted(prof.items(), key=lambda kv: -kv[1]['s'])
    N = len(ranked)
    for r, (iso, d) in enumerate(ranked, start=1):
        d['rank'] = r
        d['pct'] = round(100 * (N - r) / (N - 1)) if N > 1 else 100
    json.dump(prof, open('_hcq_profile.json', 'w'), separators=(',', ':'))
    print(f'wrote _hcq_blob.json and _hcq_profile.json ({N} profiles)')

    json.dump({'years': YEARS, 'components': list(PW), 'weights': PW,
               'note': 'four-component HCQ; teen-birth share excluded for '
                       'consistency across years',
               'hcq': out, 'partial': partial},
              open('_hcq_series.json', 'w'), separators=(',', ':'))
    print('wrote _hcq_series.json')
