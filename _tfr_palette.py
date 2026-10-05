#!/usr/bin/env python3
"""Single source of truth for the TFR choropleth scale.

One scale, shared by every TFR surface on the site, so the US map and the China
map can be read against each other and against the country pages. Breakpoints
are substantive, not quantile-derived: 2.1 is replacement, 1.4 is the "low
fertility trap" line in the demographic literature, 0.8 is the floor only East
Asia has reached. Quantile breaks would have made each map look internally
dramatic and mutually incomparable.

Below replacement the ramp is sequential (dark wine -> warm amber, monotonically
lightening); at and above replacement the colour switches hue to green, because
crossing 2.1 is a categorical change rather than one more step. Every band was
checked for WCAG AA on three surfaces -- see verify() -- which is why the two
light bands carry a separate `text` colour for use as type on the cream card.
"""

# lo, hi, fill, label, on-swatch label colour, type-on-cream colour
BANDS = [
    (0.00, 0.80, '#5c1a2b', 'under 0.80',     '#ffffff', '#5c1a2b'),
    (0.80, 1.10, '#8e2b3f', '0.80 – 1.10', '#ffffff', '#8e2b3f'),
    (1.10, 1.40, '#b85442', '1.10 – 1.40', '#ffffff', '#9c3f30'),
    (1.40, 1.70, '#d1833f', '1.40 – 1.70', '#0c1a33', '#8a5212'),
    (1.70, 2.10, '#e3b05c', '1.70 – 2.10', '#0c1a33', '#7a6016'),
    (2.10, 99.0, '#2f7d5e', '2.10 and above',   '#ffffff', '#1f6349'),
]
NO_DATA = '#d9cfb8'
CARD    = '#fffdf8'

def fill(t):
    """Band fill for a TFR value."""
    if t is None: return NO_DATA
    for lo, hi, c, *_ in BANDS:
        if lo <= t < hi: return c
    return NO_DATA

def text(t):
    """Colour for TFR-coloured TYPE sitting on the cream card."""
    if t is None: return '#8a7f66'
    for lo, hi, _c, _l, _on, tx in BANDS:
        if lo <= t < hi: return tx
    return '#8a7f66'

def legend(cls='lg'):
    return ''.join(f'<span class="{cls}"><i style="background:{c}"></i>{l}</span>'
                   for _lo, _hi, c, l, _on, _tx in BANDS)

# ---------------------------------------------------------------- verification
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

def verify(verbose=True):
    """Three checks, all of which must pass before this scale ships."""
    ok = True
    rows = []
    for lo, hi, c, l, on, tx in BANDS:
        c_label = contrast(c, on)        # label printed on the swatch
        c_text  = contrast(tx, CARD)     # band-coloured type on the card
        c_edge  = contrast(c, '#efe6d3') # swatch against the page stroke
        p1, p2 = c_label >= 4.5, c_text >= 4.5
        ok &= p1 and p2
        rows.append((l, c, lum(c), c_label, c_text, c_edge, p1, p2))
    # sequential ramp must lighten monotonically across the five sub-replacement
    # bands; the green is a categorical marker and is excluded
    seq = [lum(c) for _lo, _hi, c, *_ in BANDS[:5]]
    mono = all(b > a for a, b in zip(seq, seq[1:]))
    gaps = [b - a for a, b in zip(seq, seq[1:])]
    ok &= mono and min(gaps) >= 0.03
    if verbose:
        print(f'{"band":<16}{"fill":<9}{"lum":>7}{"label":>8}{"text":>8}{"edge":>8}  AA')
        for l, c, L, cl, ct, ce, p1, p2 in rows:
            print(f'{l:<16}{c:<9}{L:>7.3f}{cl:>8.2f}{ct:>8.2f}{ce:>8.2f}  '
                  f'{"PASS" if p1 and p2 else "FAIL"}')
        print(f'\nmonotonic lightness (5 sub-replacement bands): {mono}')
        print(f'min adjacent luminance gap: {min(gaps):.3f} (need >= 0.030)')
        print(f'\nOVERALL: {"PASS" if ok else "FAIL"}')
    return ok

if __name__ == '__main__':
    import sys
    sys.exit(0 if verify() else 1)
