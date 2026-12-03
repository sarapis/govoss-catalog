"""GovOSS logo: ring-of-catalogues mark + "GovOSS" (Space Grotesk 700) + "Government open source catalogue" (Archivo 600).
Text is outlined from govoss.cat's own font files, so the SVG needs no webfont.
Usage: python3 make_logo.py <fonts dir> <out dir>
"""
import math, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FD, OUT = sys.argv[1:3]
NAVY, BLUE, MID, SOFT, SUBC = "#162E51", "#2E6EAE", "#4B92DB", "#7BB4E8", "#2C4A73"


def load(name, wght):
    return instantiateVariableFont(TTFont(f"{FD}/{name}"), {"wght": wght})


def text_path(font, s, size, x, y, track_em=0.0):
    """Outline s at baseline (x, y); returns (svg path d, advance width)."""
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    k = size / font["head"].unitsPerEm
    pen = SVGPathPen(gs)
    pos = 0.0
    for i, ch in enumerate(s):
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x + pos, y)))
        pos += hmtx[g][0] * k + (track_em * size if i < len(s) - 1 else 0)
    return pen.getCommands(), pos


def ring(cx, cy, r, sw, dot):
    """Four arcs (the catalogues) around one dot (one place)."""
    out, gap = [], math.radians(14)
    for i, col in enumerate([SOFT, MID, BLUE, NAVY]):
        a0 = -3 * math.pi / 4 + i * math.pi / 2 + gap / 2
        a1 = a0 + math.pi / 2 - gap
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        out.append(f'<path d="M{p0[0]:.2f} {p0[1]:.2f}A{r} {r} 0 0 1 {p1[0]:.2f} {p1[1]:.2f}" fill="none" stroke="{col}" stroke-width="{sw}"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{dot}" fill="{NAVY}"/>')
    return "\n  ".join(out)


sg, ar = load("space-grotesk-latin.woff2", 700), load("archivo-latin.woff2", 600)

# --- lockup ---
H = 300
mark = ring(150, 150, 104, 44, 32)
tx = 330
word_size = 190                      # cap height ~133
base = 172
gov, w_gov = text_path(sg, "Gov", word_size, tx, base, -0.02)
oss_x = tx + w_gov - 0.02 * word_size
oss, w_oss = text_path(sg, "OSS", word_size, oss_x, base, -0.02)
word_w = (oss_x + w_oss) - tx
# subheading set to the wordmark's width
sub_txt, track = "GOVERNMENT OPEN SOURCE CATALOGUE", 0.08
_, w1 = text_path(ar, sub_txt, 100, 0, 0, track)
sub_size = 100 * word_w / w1
sub, _ = text_path(ar, sub_txt, sub_size, tx, base + 30 + 0.686 * sub_size, track)
W = math.ceil(tx + word_w + 24)
lockup = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="GovOSS: Government open source catalogue">
  <title>GovOSS: Government open source catalogue</title>
  {mark}
  <path d="{gov}" fill="{NAVY}"/>
  <path d="{oss}" fill="{BLUE}"/>
  <path d="{sub}" fill="{SUBC}"/>
</svg>
'''
open(f"{OUT}/govoss-logo.svg", "w").write(lockup)

# --- mark alone (favicon / small tile) ---
mark_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" width="300" height="300" role="img" aria-label="GovOSS">
  <title>GovOSS</title>
  {mark}
</svg>
'''
open(f"{OUT}/govoss-mark.svg", "w").write(mark_svg)
print(f"lockup {W}x{H}, sub size {sub_size:.1f}px, word width {word_w:.0f}")
