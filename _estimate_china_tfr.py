#!/usr/bin/env python3
"""Demoria Research Estimation: provincial total fertility rate for China, 2023.

China publishes no annual provincial TFR. It publishes provincial CRUDE BIRTH
RATES, which are confounded by age structure -- severely so, because internal
migration has stripped young adults out of the northeast and concentrated them
on the coast. Converting CBR to TFR naively would be wrong in exactly the way
this index exists to avoid.

METHOD -- three steps, each with a stated anchor:

  1. Naive conversion. TFR_naive(p) = TFR_national x CBR(p)/CBR_national.
     This assumes every province has the national share of women 15-49, which
     is false. It is only the starting shape.

  2. Regional age-structure correction. The reverse-survival reassessment of
     the 2020 census (Scientific Reports, 2024) publishes TFR for seven broad
     regions. For each region the ratio
         k(R) = published TFR(R) / population-weighted naive TFR(R)
     is the age-structure distortion in that region. Applying k(R) to each
     province corrects the naive figure for where the childbearing-age women
     actually are. The LEVEL comes from 2020; the correction is a ratio, which
     is far more stable across three years than the level itself.

  3. Rescale so the population-weighted national TFR equals the DHI's own
     national figure for 2023 (1.04), keeping the provincial map consistent
     with the rest of the site.

The published regional anchors give exact values for five of seven regions.
North and East are reported only as "below 1.3"; both are set to 1.25 and the
national rescaling in step 3 absorbs the residual. Those two are the weakest
links and are flagged per-province in the output.

EVERY VALUE THIS PRODUCES IS AN ESTIMATE, NOT A MEASUREMENT.
Output: china_tfr_dre.json
"""
import json

CBR = {p['name']: p for p in json.load(open('china_provinces.json'))['provinces']}
NAT = json.load(open('china_provinces.json'))['national']
E = json.load(open('_data_export.json'))['CHN']
YR = 2023
i = E['yrs'].index(YR)
TFR_NAT = E['ind']['tfr'][i]          # the DHI's own national series
CBR_NAT = NAT['cbr']                  # NBS national, same table as the provinces

REGION = {
 'North':      ['Beijing','Tianjin','Hebei','Shanxi','Inner Mongolia'],
 'Northeast':  ['Liaoning','Jilin','Heilongjiang'],
 'East':       ['Shanghai','Jiangsu','Zhejiang','Anhui','Fujian','Jiangxi','Shandong'],
 'Central':    ['Henan','Hubei','Hunan'],
 'South':      ['Guangdong','Guangxi','Hainan'],
 'Southwest':  ['Chongqing','Sichuan','Guizhou','Yunnan','Tibet'],
 'Northwest':  ['Shaanxi','Gansu','Qinghai','Ningxia','Xinjiang'],
}
# 2020 reverse-survival TFR by region (Scientific Reports 2024). North and East
# are published only as "below 1.3" -- assumed, and flagged.
ANCHOR  = {'Northeast':0.86,'Central':1.39,'South':1.49,'Southwest':1.40,
           'Northwest':1.30,'North':1.25,'East':1.25}
ASSUMED = {'North','East'}

assert sum(len(v) for v in REGION.values()) == 31, 'region map must cover 31 divisions'
assert set(sum(REGION.values(), [])) == set(CBR), 'region names must match the NBS table'

prov2reg = {p: r for r, ps in REGION.items() for p in ps}

# step 1
naive = {p: TFR_NAT * CBR[p]['cbr'] / CBR_NAT for p in CBR}

# step 2
k = {}
for r, ps in REGION.items():
    popw = sum(CBR[p]['pop_10k'] for p in ps)
    nv   = sum(naive[p]*CBR[p]['pop_10k'] for p in ps) / popw
    k[r] = ANCHOR[r] / nv
corrected = {p: naive[p]*k[prov2reg[p]] for p in CBR}

# step 3
popw_all = sum(CBR[p]['pop_10k'] for p in CBR)
nat_now  = sum(corrected[p]*CBR[p]['pop_10k'] for p in CBR) / popw_all
scale    = TFR_NAT / nat_now
tfr = {p: corrected[p]*scale for p in CBR}

check = sum(tfr[p]*CBR[p]['pop_10k'] for p in CBR) / popw_all
assert abs(check - TFR_NAT) < 1e-6, 'national rescaling failed'

out = {'year': YR, 'kind': 'Demoria Research Estimation',
       'national_tfr': TFR_NAT, 'national_cbr': CBR_NAT,
       'anchors_2020': ANCHOR, 'assumed_regions': sorted(ASSUMED),
       'regional_correction': {r: round(v,4) for r,v in k.items()},
       'national_rescale': round(scale,4),
       'sources': ['NBS China Statistical Yearbook 2024 table 2-7 (provincial CBR, 2023)',
                   'Scientific Reports 2024, reverse-survival regional TFR (2020 census)',
                   'Demoria Research DHI national series (China TFR 2023)'],
       'provinces': {p: {'tfr': round(tfr[p],3), 'cbr': CBR[p]['cbr'],
                         'region': prov2reg[p], 'assumed_region': prov2reg[p] in ASSUMED,
                         'pop_10k': CBR[p]['pop_10k'], 'ngr': CBR[p]['ngr']}
                     for p in CBR}}
json.dump(out, open('china_tfr_dre.json','w'), indent=1)

print(f'national anchor: TFR {TFR_NAT} (DHI series), CBR {CBR_NAT} (NBS)')
print(f'national rescale after regional correction: x{scale:.4f}\n')
print('regional age-structure corrections (>1 = CBR understates fertility there)')
for r in sorted(k, key=lambda r:-k[r]):
    flag = '  [anchor assumed]' if r in ASSUMED else ''
    print(f'   {r:<11}anchor {ANCHOR[r]:.2f}   k = {k[r]:.3f}{flag}')
s = sorted(tfr, key=lambda p:-tfr[p])
print(f'\n{"province":<17}{"CBR":>7}{"TFR est":>9}{"region":>12}')
for p in s:
    print(f'   {p:<14}{CBR[p]["cbr"]:>7.2f}{tfr[p]:>9.3f}{prov2reg[p]:>12}'
          + ('  *' if prov2reg[p] in ASSUMED else ''))
print(f'\nrange {tfr[s[-1]]:.3f} ({s[-1]}) .. {tfr[s[0]]:.3f} ({s[0]})')
print(f'population-weighted national check: {check:.4f} vs {TFR_NAT}  OK')
print('* region anchor assumed (published only as "below 1.3")')
print('\nwrote china_tfr_dre.json')
