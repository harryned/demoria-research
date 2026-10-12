#!/usr/bin/env python3
"""Rename the five DHI bands to match what a geometric composite measures.

The old ladder -- Thriving / Steady / Declining slowly / Declining fast /
Collapsing -- described a trajectory. The index describes a capacity: whether a
population can carry itself forward on its own demographics, with the weakest
pillar governing. Those are not the same thing, and the gap showed once the
composite became geometric: 71 of 236 countries landed in the bottom band,
including the UAE, whose age structure scores 88 and whose renewal scores 63.
Calling that "Collapsing" is wrong. Its migration pillar is 5.5 -- its stability
is rented, which is a structural deficit, not a collapse.

The thresholds are NOT moved. Choosing cut-points to produce a comfortable
headline count would be fitting the words to the data after seeing it. Only the
words change, to the vocabulary already used in _gen_profiles.py.

  80-100  Thriving          -> Self-sustaining
  65-80   Steady            -> Holding
  50-65   Declining slowly  -> Slipping
  35-50   Declining fast    -> Not self-sustaining
  <35     Collapsing        -> Structural deficit
"""
import io, shutil

SRC='dhi_globe.html'
MIRRORS=['public/index.html','public/dhi/index.html','public/insights/index.html']
s=io.open(SRC,encoding='utf-8').read()

def rep(a,b,n=1):
    global s
    assert s.count(a)==n, f'expected {n} of {a[:60]!r}, found {s.count(a)}'
    s=s.replace(a,b)

# 1. the canonical definition + the fallback in band()
rep("const BANDS=[[80,'Thriving','#22c55e'],[65,'Steady','#eab308'],"
    "[50,'Declining slowly','#f97316'],[35,'Declining fast','#ef4444'],"
    "[0,'Collapsing','#7f1d1d']];",
    "const BANDS=[[80,'Self-sustaining','#22c55e'],[65,'Holding','#eab308'],"
    "[50,'Slipping','#f97316'],[35,'Not self-sustaining','#ef4444'],"
    "[0,'Structural deficit','#7f1d1d']];")
rep("return['Collapsing','#7f1d1d'];", "return['Structural deficit','#7f1d1d'];")

# 2. the "five bands" legend in the essay. The 35-50 description loses the
#    phrase "structural deficit", which is now the NAME of the band below it.
rep("<b>Thriving</b>The structure renews itself.",
    "<b>Self-sustaining</b>The structure renews itself.")
rep("<b>Steady</b>Sustained, with visible strain.",
    "<b>Holding</b>Sustained, with visible strain.")
rep("<b>Declining slowly</b>Renewal is no longer assured.",
    "<b>Slipping</b>Renewal is no longer assured.")
rep("<b>Declining fast</b>Structural deficit; decline is the baseline.",
    "<b>Not self-sustaining</b>Decline is the baseline.")
rep("<b>Collapsing</b>Self-replacement has effectively ended.",
    "<b>Structural deficit</b>Self-replacement has effectively ended, or is "
    "sustained only from outside.")

# 3. prose that names the old band
rep("a country can sit in the Collapsing band with a world-class human-capital base",
    "a country can sit in the structural-deficit band with a world-class human-capital base")

# 4. stale comments
rep("/* remove band words (\"Thriving\" etc), keep the trend arrow */",
    "/* remove band words (\"Self-sustaining\" etc), keep the trend arrow */")
rep("// reader can read 'this country lives in Declining slowly territory'",
    "// reader can read 'this country lives in Slipping territory'")

for old in ('Thriving','Steady','Declining slowly','Declining fast','Collapsing'):
    assert old not in s, f'{old!r} still present after rename'

io.open(SRC,'w',encoding='utf-8').write(s)
print(f'{SRC}: bands renamed')
for m in MIRRORS:
    shutil.copyfile(SRC,m)
print('mirrored to', ', '.join(MIRRORS))
