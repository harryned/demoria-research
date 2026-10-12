"""
DHI scoring engine — implements the 27-indicator spec.
"""
import math, json
from pathlib import Path


# ===== Indicator weights =====
WEIGHTS = {
    "TFR": 0.07, "TFR_5yr_Avg": 0.09, "∆_TFR_1yr": 0.02, "∆_TFR_5yr": 0.06,
    "∆_TFR_25yr": 0.02, "CRR": 0.0, "Years_Sub_2.1": 0.06,
    "NatChange_per_1000": 0.06, "Pop_5yr%change": 0.04, "Stationary_vs_Total": 0.05,
    "∆_pop_under20_5yr": 0.04, "Years_Nat_Decline": 0.02,
    "WRR (20-29/60-69)": 0.08, "LFPR": 0.02, "OADR": 0.04, "Labour_Force_Growth_%5yrs": 0.08,
    "NRR": 0.04, "Mean_Age_Childbearing": 0.02, "Teen_Birth_Share_%": 0.02,
    "Net_Mig_per_1000_5y_avg": 0.02, "Immigrant_Stock_%": 0.05,
    "NatChange_per_1000_5y_avg": 0.02, "Combined_MDS": 0.08,
}
CATEGORY = {
    "TFR": "TFS","TFR_5yr_Avg":"TFS","∆_TFR_1yr":"TFS","∆_TFR_5yr":"TFS","∆_TFR_25yr":"TFS","CRR":"TFS","Years_Sub_2.1":"TFS",
    "NatChange_per_1000":"Momentum","Pop_5yr%change":"Momentum","Stationary_vs_Total":"Momentum","∆_pop_under20_5yr":"Momentum","Years_Nat_Decline":"Momentum",
    "WRR (20-29/60-69)":"WSS","LFPR":"WSS","OADR":"WSS","Labour_Force_Growth_%5yrs":"WSS",
    "NRR":"FQS","Mean_Age_Childbearing":"FQS","Teen_Birth_Share_%":"FQS",
    "Net_Mig_per_1000_5y_avg":"MDS","Immigrant_Stock_%":"MDS","NatChange_per_1000_5y_avg":"MDS","Combined_MDS":"MDS",
}
CATEGORY_CAPS = {"TFS":32,"Momentum":21,"WSS":22,"FQS":8,"MDS":17}


def clip(x, lo=0, hi=100):
    return max(lo, min(hi, x))


# ===== Indicator scoring functions =====
def score_TFR(x):
    if x is None: return None
    if x < 2.1:    return clip(100 * math.exp(-1.8 * (2.1 - x)))
    if x <= 3.5:   return 100.0
    return max(55.0, 100 - 20 * (x - 3.5))

def score_TFR_5yr_Avg(x): return score_TFR(x)

def _trend_score(x, denom):
    if x is None: return None
    return clip(50 + (x / denom) * 50)

def score_dTFR_1yr(x):  return _trend_score(x, 0.10)
def score_dTFR_5yr(x):  return _trend_score(x, 0.20)
def score_dTFR_25yr(x): return _trend_score(x, 0.40)

def score_CRR(x):
    if x is None: return None
    if x < 1:    return clip(100 * math.exp(-4 * (1 - x)))
    if x <= 1.8: return 100.0
    return max(75.0, 100 - 15 * (x - 1.8))

def score_Years_Sub_21(x):
    if x is None: return None
    return clip(100 * math.exp(-0.03 * (x ** 1.15)))

def score_NatChange_per_1000(x):
    if x is None: return None
    if x >= 0:  return clip(50 + (x / 20) * 50)
    return clip(50 + (x / 5) * 50)

def score_Pop_5yrPct(x):
    if x is None: return None
    if x >= 0:  return clip(50 + (x / 0.15) * 50)
    return clip(50 + (x / 0.10) * 50)

def score_Stationary_vs_Total(x):
    if x is None: return None
    if x >= 0:  return clip(50 + (x / 1) * 50)
    return clip(50 + (x / 0.5) * 50)

def score_dpop_under20_5yr(x):
    if x is None: return None
    if x >= 0: return clip(60 + (x / 0.01) * 40)
    return clip(60 + (x / 0.03) * 60)

def score_Years_Nat_Decline(x):
    if x is None: return None
    return clip(100 * math.exp(-0.045 * (x ** 1.08)))

def score_WRR(x):
    if x is None: return None
    if x < 1: return clip(100 * math.exp(-5.5 * (1 - x)))   # steepened: far sub-1.0 punished
    if x <= 3: return 100.0
    return max(65.0, 100 - 10 * (x - 3))

def score_LFPR(x):
    if x is None: return None
    return clip(((x - 0.40) / (0.70 - 0.40)) * 100)         # tightened to actual global range

def score_OADR(x):
    if x is None: return None
    return clip(((0.40 - x) / (0.40 - 0.05)) * 100)

def score_LF_Growth_5y(x):
    if x is None: return None
    if x >= 0: return clip(50 + (x / 0.15) * 50)
    return clip(50 + (x / 0.10) * 50)

def score_NRR(x):
    if x is None: return None
    if x < 0.5:  return max(0.0, 100 * math.exp(-5   * (0.5 - x)))
    if x <= 1:   return 100 * math.exp(-2.5 * (1 - x))
    if x <= 1.8: return 100.0
    return max(70.0, 100 - 20 * (x - 1.8))

def score_Mean_Age_Childbearing(x):
    if x is None: return None
    if x <= 28.5: return 100.0
    return max(50.0, 100 - 10 * (x - 28.5))

def score_Teen_Birth_Share(x):
    if x is None: return None
    p = x
    if p <= 1.5:   return clip(100 * math.exp(-0.4 * (1.5 - p)))
    if p <= 8:     return 100.0
    if p <= 15:    return max(65.0, 100 - 5 * (p - 8))
    return max(50.0, 65 - 3 * (p - 15))

def score_Net_Mig_5y_avg(x):
    if x is None: return None
    if x < 0:    return clip(100 * (1 - abs(x) / 15))
    if x <= 2:   return 100.0
    return clip(100 - (x - 2) * 6)

def score_Immigrant_Stock(x, regime):
    if x is None: return None
    p = x * 100
    if   p <= 3:  base = 100
    elif p <= 8:  base = 100 - (p - 3) / 5 * 5
    elif p <= 12: base = 95  - (p - 8) / 4 * 10
    elif p <= 20: base = 85  - (p - 12) / 8 * 20
    elif p <= 30: base = 65  - (p - 20) / 10 * 25
    elif p <= 45: base = 40  - (p - 30) / 15 * 40
    else:         base = 0
    base = clip(base)
    m_table = {
        "Birth-Led Growth": 0.50, "Outflow Growth": 0.65,
        "Migration-Sustained Stability": 0.85,
        "Migration-Offset Decline": 1.00,
        "Migration-Dominated Growth": 1.15,
        "Accelerated Decline": 1.10,
    }
    m = m_table.get(regime, 1.00)
    return max(0.0, 100 - min(100, (100 - base) * m))

# ---------------------------------------------------------------------------
# Migration outflow gate (v2.1, 2026-08)
#
# score_Immigrant_Stock answers "how dependent is this population on a
# foreign-born stock?" -- a low stock scores 100. That reading is only valid
# as a STRENGTH when the population is not simultaneously draining. Cuba
# exposed the failure: ONEI's 2025 balance puts net migration at -25.6 per
# 1,000 (1.5M people, 13.4% of the population, in five years), yet Cuba scored
# a perfect 100 on this indicator precisely BECAUSE nobody immigrates there.
# The absence of immigrants was being read as self-reliance when it is in fact
# a symptom of the same collapse.
#
# rho = net migration / births = birth-cohorts lost per year. The gate reaches
# its floor at rho = -1.7, i.e. once a country loses close to two full birth
# cohorts a year no claim of migration-structural health survives. The 0.15
# floor (rather than 0) preserves the genuine, if small, fact that a country
# with no immigrant stock does carry no immigration-dependence risk.
#
# Denominator 2.0 is also the most globally neutral setting tested: across all
# 236 country-years the mean DHI change is -0.04 and only 12 countries move by
# more than a point.
OUTFLOW_GATE_DENOM = 2.0
OUTFLOW_GATE_FLOOR = 0.15

def migration_outflow_gate(rho):
    """Multiplier applied to the immigrant-stock score. 1.0 for net inflow or
    no data; declines linearly with net emigration to a floor."""
    if rho is None or rho >= 0: return 1.0
    return max(OUTFLOW_GATE_FLOOR, 1.0 + rho / OUTFLOW_GATE_DENOM)

def score_Immigrant_Stock_gated(x, regime, rho):
    """score_Immigrant_Stock with the outflow gate applied."""
    v = score_Immigrant_Stock(x, regime)
    return None if v is None else v * migration_outflow_gate(rho)

def score_NatChange_5y_avg(x):
    if x is None: return None
    if x <= -10: s = 0.0
    elif x <  0: s = ((x + 10) / 10) * 50
    elif x < 20: s = 50 + (x / 20) * 50
    elif x < 30: s = 100 - ((x - 20) / 10) * 10
    elif x < 40: s = 90  - ((x - 30) / 10) * 15
    else:        s = 75.0
    return clip(s)

def score_Combined_MDS(net_mig_5y, mig_share_growth_pct, regime, nat_change_per1000):
    """Combined_MDS = min(branch_A, branch_B)."""
    if net_mig_5y is None or mig_share_growth_pct is None or regime is None or nat_change_per1000 is None:
        return None
    n = net_mig_5y; g = mig_share_growth_pct; r = regime; nc = nat_change_per1000
    # Branch A
    if n <= -20:   a1 = 0
    elif n <= 0:   a1 = (n + 20) / 20 * 55
    elif n <= 20:  a1 = 55 + (n / 20) * 45
    elif n <= 35:  a1 = 100 - (n - 20) / 15 * 15
    elif n <= 50:  a1 = 85 - (n - 35) / 15 * 20
    else:          a1 = max(40, 65 - (n - 50) * 1.25)
    if g <= -35:   a2 = 0.95
    elif g <= -15: a2 = 0.95 + (g + 35) / 20 * 0.15
    elif g <= -5:  a2 = 1.10 + (g + 15) / 10 * 0.10
    elif g <= 0:   a2 = 1.20 - (g + 5) / 5 * 0.10
    elif g <= 5:   a2 = 1.10 - (g / 5) * 0.15
    elif g <= 15:  a2 = 0.95 - (g - 5) / 10 * 0.15
    elif g <= 30:  a2 = 0.80 - (g - 15) / 15 * 0.15
    else:          a2 = 0.65
    a3 = {
        "Birth-Led Growth": 1.35, "Outflow Growth": 1.15,
        "Migration-Dependent Growth": 0.88, "Migration-Offset Decline": 0.78,
        "Migration-Sustained Stability": 0.68, "Migration-Dominated Growth": 0.58,
        "Accelerated Decline": 0.45,
    }.get(r, 1.00)
    branch_A = clip(a1 * a2 * a3)
    # Branch B
    if nc <= 0:    b = 50 + nc * 2
    elif nc <= 10: b = 50 + (nc / 10) * 50
    elif nc <= 20: b = 100 - ((nc - 10) / 10) * 20
    elif nc <= 30: b = 80  - ((nc - 20) / 10) * 40
    else:          b = 40 - (nc - 30) * 3
    branch_B = clip(b)
    return min(branch_A, branch_B)


SCORERS = {
    "TFR": score_TFR, "TFR_5yr_Avg": score_TFR_5yr_Avg,
    "∆_TFR_1yr": score_dTFR_1yr, "∆_TFR_5yr": score_dTFR_5yr, "∆_TFR_25yr": score_dTFR_25yr,
    "CRR": score_CRR, "Years_Sub_2.1": score_Years_Sub_21,
    "NatChange_per_1000": score_NatChange_per_1000, "Pop_5yr%change": score_Pop_5yrPct,
    "Stationary_vs_Total": score_Stationary_vs_Total, "∆_pop_under20_5yr": score_dpop_under20_5yr,
    "Years_Nat_Decline": score_Years_Nat_Decline,
    "WRR (20-29/60-69)": score_WRR, "LFPR": score_LFPR, "OADR": score_OADR,
    "Labour_Force_Growth_%5yrs": score_LF_Growth_5y,
    "NRR": score_NRR, "Mean_Age_Childbearing": score_Mean_Age_Childbearing,
    "Teen_Birth_Share_%": score_Teen_Birth_Share,
    "Net_Mig_per_1000_5y_avg": score_Net_Mig_5y_avg,
    "NatChange_per_1000_5y_avg": score_NatChange_5y_avg,
    # Immigrant_Stock_% and Combined_MDS handled separately (need regime)
}


def compute_scores(raw, regime):
    """raw = dict of indicator → value. Returns (per_indicator_scores, category_totals, overall)."""
    ind_scores = {}
    for name, fn in SCORERS.items():
        ind_scores[name] = fn(raw.get(name))
    ind_scores["Immigrant_Stock_%"] = score_Immigrant_Stock(raw.get("Immigrant_Stock_%"), regime)
    # Combined_MDS needs migration share-of-growth
    n5 = raw.get("Net_Mig_per_1000_5y_avg")
    nc5 = raw.get("NatChange_per_1000_5y_avg")
    if n5 is not None and nc5 is not None:
        total = n5 + nc5
        g = (n5 / total * 100) if abs(total) > 0.01 else 0.0
        g = max(-100, min(100, g))
    else:
        g = None
    ind_scores["Combined_MDS"] = score_Combined_MDS(
        n5, g, regime, raw.get("NatChange_per_1000")
    )

    # Weighted sum into categories
    cat_totals = {cat: 0.0 for cat in CATEGORY_CAPS}
    for name, s in ind_scores.items():
        if s is None: continue
        w = WEIGHTS.get(name, 0)
        contribution = s * w
        cat_totals[CATEGORY.get(name, "")] = cat_totals.get(CATEGORY.get(name, ""), 0) + contribution
    overall = sum(cat_totals.values())
    return ind_scores, cat_totals, overall


if __name__ == "__main__":
    # Self-validation against anchors
    raw = json.loads(Path("_dhi_raw_indicators.json").read_text())
    regimes = json.loads(Path("migration_regimes.json").read_text())
    for iso in ("UZB","GBR","UKR"):
        cell = raw[iso]["2024"]
        ind, cat, overall = compute_scores(cell, regimes.get(iso))
        print(f"\n{iso} 2024:")
        print(f"  TFS={cat['TFS']:.2f}  Momentum={cat['Momentum']:.2f}  WSS={cat['WSS']:.2f}  FQS={cat['FQS']:.2f}  MDS={cat['MDS']:.2f}  Overall={overall:.2f}")


# ---------------------------------------------------------------- composite
# The four pillars are combined GEOMETRICALLY, which is what the methodology
# has always claimed and what the code did not do until now. An arithmetic mean
# lets a strong pillar offset a collapsed one -- Qatar's migration pillar at 6
# was being carried by the other three -- and for a sustainability measure the
# weakest link should govern.
#
# Within a pillar the aggregation stays arithmetic. The published argument is
# about combining the four pillars, not the indicators inside them.
PILLAR_W = {'Fertility': 0.34, 'Renewal': 0.28, 'AgeStruct': 0.22, 'Migration': 0.16}

# A pillar of exactly 0 would annihilate the whole composite. Across the full
# 1965-2100 panel only two cells are <= 0 (Macao's migration pillar in 1974 and
# 1975) and three are < 1, against a next-lowest observed value of 1.70. Those
# zeros are rounded display values, not true absolute zeros, so they are floored
# rather than allowed to delete the other three pillars. The floor binds on 3 of
# 61,360 cells.
PILLAR_FLOOR = 1.0

def composite(pil, weights=None, floor=PILLAR_FLOOR):
    """Weighted geometric mean of the four pillar scores."""
    W = weights or PILLAR_W
    num = 0.0
    den = 0.0
    for p, w in W.items():
        v = pil.get(p)
        if v is None:
            continue
        num += w * math.log(max(float(v), floor))
        den += w
    if den == 0:
        return None
    return math.exp(num / den)
