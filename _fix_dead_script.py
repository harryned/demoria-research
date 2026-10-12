#!/usr/bin/env python3
"""Remove the leftover script block that threw on every page load.

    <script>(function(){
    function port(){}
    window.setHb=function(){};
    setInterval(port,900);setTimeout(function(){port();build();},500);
    })();</script>

Everything in it is inert: port() is a no-op, window.setHb is assigned a no-op
and referenced nowhere else in the document, and build() belongs to the
PRECEDING IIFE's scope -- so the only things this block actually did were spin
a pointless 900ms interval and throw an uncaught ReferenceError half a second
after every load. build() and rev() themselves are fine and are left alone.
"""
import io, shutil

SRC = 'dhi_globe.html'
MIRRORS = ['public/index.html', 'public/dhi/index.html', 'public/insights/index.html']
DEAD = ("<script>(function(){ function port(){} window.setHb=function(){}; "
        "setInterval(port,900);setTimeout(function(){port();build();},500); })();</script>")

s = io.open(SRC, encoding='utf-8').read()

# match tolerantly on whitespace, since the block sits inside minified output
import re
pat = re.compile(
    r'<script>\(function\(\)\{\s*function port\(\)\{\}\s*'
    r'window\.setHb=function\(\)\{\};\s*'
    r'setInterval\(port,900\);setTimeout\(function\(\)\{port\(\);build\(\);\},500\);\s*'
    r'\}\)\(\);</script>')
hits = pat.findall(s)
assert len(hits) == 1, f'expected 1 dead block, found {len(hits)}'

# nothing outside the block may depend on what it defined
rest = pat.sub('', s)
assert 'setHb' not in rest, 'setHb is referenced elsewhere -- do not delete'
assert rest.count('function build(') >= 1, 'build() definition went missing'
assert rest.count('rev()') >= 1, 'rev() calls went missing'

io.open(SRC, 'w', encoding='utf-8').write(rest)
print(f'{SRC}: removed {len(s)-len(rest)} chars of dead script')
for m in MIRRORS:
    shutil.copyfile(SRC, m)
print('mirrored to', ', '.join(MIRRORS))
