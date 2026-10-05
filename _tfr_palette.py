#!/usr/bin/env python3
"""Single source of truth for the TFR choropleth scale.

One scale, shared by every TFR surface on the site, so the US map and the China
map can be read against each other.

Breakpoints are every 0.20 births per woman. The earlier version used bands of
0.30 anchored on the demographic literature (2.1 replacement, 1.4 the
low-fertility-trap line, 0.8 the East Asian floor), which was defensible in the
abstract and useless in practice: American state fertility spans only 1.20 to
2.00, so the entire country collapsed into three colours and 1.45 was
indistinguishable from 1.65. Even steps across the range where the data
actually lives beat theoretically meaningful ones that the data never reaches.
2.1 survives as a band edge, so replacement is still exactly where the colour
changes.

The eight sub-replacement fills are built in CIE LCh with evenly spaced
lightness, which is why adjacent bands are a near-constant ~10 dE2000 apart
rather than bunching at one end of the ramp. At and above replacement the hue
switches to green, because crossing 2.1 is a categorical change rather than one
more step. verify() checks all of this and both build scripts assert on it, so
a failing colour breaks the build instead of shipping.
"""
import math

# lo, hi, fill, label, on-swatch label colour, type-on-cream colour
BANDS = [
    (0.00, 0.70, '#480b20', 'under 0.70',      '#ffffff', '#480b20'),
    (0.70, 0.90, '#731c33', '0.70 – 0.90', '#ffffff', '#731c33'),
    (0.90, 1.10, '#9a3240', '0.90 – 1.10', '#ffffff', '#9a3240'),
    (1.10, 1.30, '#b94d48', '1.10 – 1.30', '#ffffff', '#b94d48'),
    (1.30, 1.50, '#d1684d', '1.30 – 1.50', '#0c1a33', '#bb553c'),
    (1.50, 1.70, '#de8452', '1.50 – 1.70', '#0c1a33', '#b15d2e'),
    (1.70, 1.90, '#e7a262', '1.70 – 1.90', '#0c1a33', '#a36629'),
    (1.90, 2.10, '#edbf7c', '1.90 – 2.10', '#0c1a33', '#936d2e'),
    (2.10, 99.0, '#2f7d5e', '2.10 and above',   '#ffffff', '#2f7d5e'),
]
NO_DATA = '#d9cfb8'
CARD    = '#fffdf8'
N_SEQ   = 8          # sub-replacement bands; the green is categorical

def fill(t):
    """Band fill for a TFR value."""
    if t is None: return NO_DATA
    for lo, hi, c, *_ in BANDS:
        if lo <= t < hi: return c
    return NO_DATA

def on(t):
    """Colour for a label printed ON the band's fill."""
    if t is None: return '#0c1a33'
    for lo, hi, _c, _l, o, _tx in BANDS:
        if lo <= t < hi: return o
    return '#0c1a33'

def text(t):
    """Colour for TFR-coloured TYPE sitting on the cream card."""
    if t is None: return '#8a7f66'
    for lo, hi, _c, _l, _o, tx in BANDS:
        if lo <= t < hi: return tx
    return '#8a7f66'

def label(t):
    if t is None: return 'no data'
    for lo, hi, _c, l, _o, _tx in BANDS:
        if lo <= t < hi: return l
    return 'no data'

def legend_compact(cls='lg'):
    """A one-line legend: the swatch plus the band's lower edge, which is all a
    reader needs once the bands are evenly spaced. Nine full "1.30 - 1.50"
    labels wrap onto a second row and cost the panel ~20px of height."""
    out = []
    for i, (lo, hi, c, _l, _o, _tx) in enumerate(BANDS):
        if i == 0:               txt = f'&lt;{hi:.2f}'
        elif hi >= 99.0:         txt = f'{lo:.2f}+'
        else:                    txt = f'{lo:.2f}'
        out.append(f'<span class="{cls}"><i style="background:{c}"></i>{txt}</span>')
    return ''.join(out)


def legend(cls='lg'):
    return ''.join(f'<span class="{cls}"><i style="background:{c}"></i>{l}</span>'
                   for _lo, _hi, c, l, _o, _tx in BANDS)

# ------------------------------------------------------------ colour science
def _lin(c):
    c /= 255.0
    return c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4

def lum(hx):
    hx = hx.lstrip('#')
    r, g, b = (int(hx[i:i+2], 16) for i in (0, 2, 4))
    return 0.2126*_lin(r) + 0.7152*_lin(g) + 0.0722*_lin(b)

def contrast(a, b):
    la, lb = lum(a), lum(b)
    if la < lb: la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)

def lab(hx):
    hx = hx.lstrip('#')
    r, g, b = (_lin(int(hx[i:i+2], 16)) for i in (0, 2, 4))
    X = (0.4124*r + 0.3576*g + 0.1805*b)/0.95047
    Y = (0.2126*r + 0.7152*g + 0.0722*b)
    Z = (0.0193*r + 0.1192*g + 0.9505*b)/1.08883
    f = lambda t: t**(1/3) if t > 0.008856 else 7.787*t + 16/116
    fx, fy, fz = f(X), f(Y), f(Z)
    return (116*fy - 16, 500*(fx - fy), 200*(fy - fz))

def de2000(c1, c2):
    """CIEDE2000. Luminance alone says nothing about whether two reds read as
    different colours; this does."""
    L1, a1, b1 = c1; L2, a2, b2 = c2
    C1 = math.hypot(a1, b1); C2 = math.hypot(a2, b2); Cb = (C1 + C2)/2
    G = 0.5*(1 - math.sqrt(Cb**7/(Cb**7 + 25**7))) if Cb > 0 else 0
    a1p, a2p = (1+G)*a1, (1+G)*a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1 = math.degrees(math.atan2(b1, a1p)) % 360 if (a1p or b1) else 0
    h2 = math.degrees(math.atan2(b2, a2p)) % 360 if (a2p or b2) else 0
    dLp = L2 - L1; dCp = C2p - C1p
    d = h2 - h1
    dh = 0 if C1p*C2p == 0 else (d-360 if d > 180 else d+360 if d < -180 else d)
    dHp = 2*math.sqrt(C1p*C2p)*math.sin(math.radians(dh)/2)
    Lb = (L1+L2)/2; Cbp = (C1p+C2p)/2
    if C1p*C2p == 0:       hb = h1 + h2
    elif abs(h1-h2) <= 180: hb = (h1+h2)/2
    elif h1+h2 < 360:       hb = (h1+h2+360)/2
    else:                   hb = (h1+h2-360)/2
    T = (1 - 0.17*math.cos(math.radians(hb-30)) + 0.24*math.cos(math.radians(2*hb))
         + 0.32*math.cos(math.radians(3*hb+6)) - 0.20*math.cos(math.radians(4*hb-63)))
    Rc = 2*math.sqrt(Cbp**7/(Cbp**7 + 25**7)) if Cbp > 0 else 0
    Sl = 1 + (0.015*(Lb-50)**2)/math.sqrt(20 + (Lb-50)**2)
    Sc = 1 + 0.045*Cbp; Sh = 1 + 0.015*Cbp*T
    Rt = -math.sin(math.radians(2*(30*math.exp(-((hb-275)/25)**2))))*Rc
    return math.sqrt((dLp/Sl)**2 + (dCp/Sc)**2 + (dHp/Sh)**2 + Rt*(dCp/Sc)*(dHp/Sh))

# ---------------------------------------------------------------- verification
MIN_DE   = 8.5    # adjacent bands must be this far apart perceptually
MIN_AA   = 4.5

def verify(verbose=True):
    ok = True
    rows = []
    for lo, hi, c, l, o, tx in BANDS:
        c_label = contrast(c, o)
        c_text  = contrast(tx, CARD)
        p = c_label >= MIN_AA and c_text >= MIN_AA
        ok &= p
        rows.append((l, c, lum(c), c_label, c_text, p))
    seq   = [lum(c) for _lo, _hi, c, *_ in BANDS[:N_SEQ]]
    mono  = all(b > a for a, b in zip(seq, seq[1:]))
    labs  = [lab(c) for _lo, _hi, c, *_ in BANDS[:N_SEQ]]
    des   = [de2000(labs[i], labs[i+1]) for i in range(N_SEQ-1)]
    gsep  = min(de2000(lab(BANDS[-1][2]), labs[i]) for i in range(N_SEQ))
    ok &= mono and min(des) >= MIN_DE and gsep >= 20
    if verbose:
        print(f'{"band":<16}{"fill":<9}{"lum":>7}{"label":>8}{"text":>8}  AA')
        for l, c, L, cl, ct, p in rows:
            print(f'{l:<16}{c:<9}{L:>7.3f}{cl:>8.2f}{ct:>8.2f}  {"PASS" if p else "FAIL"}')
        print(f'\nmonotonic lightness across the {N_SEQ} sequential bands: {mono}')
        print('adjacent dE2000: ' + ' '.join(f'{d:.1f}' for d in des))
        print(f'  min {min(des):.2f} (need >= {MIN_DE})   max {max(des):.2f}')
        print(f'green vs nearest sequential band: dE {gsep:.1f} (need >= 20)')
        for v in (1.0, 1.2, 1.5, 1.8):
            print(f'  {v:.1f} -> {label(v):<14} {fill(v)}')
        print(f'\nOVERALL: {"PASS" if ok else "FAIL"}')
    return ok

if __name__ == '__main__':
    import sys
    sys.exit(0 if verify() else 1)
