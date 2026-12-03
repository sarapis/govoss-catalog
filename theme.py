#!/usr/bin/env python3
"""Shared chrome for every generated page: tokens, fonts, topbar, footer, head.

WHY THIS FILE EXISTS
--------------------
Three builders (build_ui, build_sources, build_api) now render the same design
system. Before this, each one carried its own copy of the CSS, which is exactly
how `sources.py` came to exist for source labels: two copies of a value are two
values, and they disagree the moment one is edited. Every colour, font, radius
and shadow lives here once.

THE BRACE RULE, AND WHY THIS FILE ESCAPES IT
--------------------------------------------
The builders hold their markup in f-strings, so every literal `{` and `}` in CSS
has to be doubled — the single most common way to break them. **Everything in
this module is a PLAIN string, never an f-string**, so braces are literal and
CSS can be pasted in and read as CSS. Keep it that way: if you need a value
interpolated, use `.replace()` or a `%s`, not an f-string. The builders then
drop `theme.CSS` into their own f-strings through a `{theme.CSS}` slot, which
does not re-scan the contents for braces.

DESIGN AUTHORITY
----------------
Values come from `@wegovnyc/design-tokens`, vendored in vendor/wegovnyc/ and
applied through the `govoss` brand variant. Do not invent colours, type or
shadows outside these tokens. Light-only by decision — see LIGHT-ONLY below.

govoss ran on the Civic Tech Field Guide design system until 2026-08-13, when it
moved onto the shared Sarapis system by owner decision. CTFG remains a consumer
of this catalogue's data; it is no longer the brand, so its utility bar, mark
and CMS-fed footer columns are gone. DESIGN-BRIEF.md and UPSTREAM-CTFG.md are
kept as the historical record of that relationship — including three defects we
reported that CTFG fixed in its v2.0.0.
"""
import json
import os
import re

import i18n


# --------------------------------------------------------------------------
# Untrusted text into a page. Every name, description, licence and URL on these
# pages was written by a third party (a publiccode.yml, a repo description), so
# the two ways a builder puts data into markup are both done here, once.
#
# 1. script_json(): JSON for an inline <script>. json.dumps does not escape "<",
#    so a description containing "</script><img src=x onerror=...>" closed the
#    block and the rest parsed as HTML (review 2026-11-10, H2). "<", ">" and "&"
#    become \u003c \u003e \u0026: still the same JSON value, and no "</script",
#    "<!--" or tag can appear in the page. ensure_ascii stays on, which also
#    escapes U+2028/2029 and keeps the page pure ASCII.
#
# 2. fill(): ONE pass of placeholder substitution. The old loop replaced each
#    token in turn over the whole page, so a description containing "__LOPTS__"
#    pulled the licence <option> list INTO the DATA string, and a licence value
#    could then close the array (H2b); and the leftover-token check ran AFTER the
#    data went in, so a name like "__MACOSX__" stopped the build (M11). Now the
#    template is checked first and replacement text is never re-scanned.
_SCRIPT_UNSAFE = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026"}
_TOKEN = re.compile(r"__[A-Z_]{3,}__")


def script_json(obj, **kw):
    """json.dumps(obj, **kw), safe to place inside an inline <script>."""
    if kw.get("ensure_ascii") is False:
        raise ValueError("script_json: ensure_ascii must stay on")
    s = json.dumps(obj, **kw)
    for ch, esc in _SCRIPT_UNSAFE.items():
        s = s.replace(ch, esc)
    return s


def fill(page, subs, who):
    """Substitute every __TOKEN__ in `page` from `subs` in a single pass.

    Raises SystemExit naming any token in the TEMPLATE that `subs` does not
    cover - a missed placeholder would otherwise render raw on the page. Text
    that arrives inside a value is never looked at again, so data can neither
    trigger a substitution nor fail this check."""
    left = sorted(set(_TOKEN.findall(page)) - set(subs))
    if left:
        raise SystemExit("%s: unsubstituted placeholders %s" % (who, left))
    if not subs:
        return page
    pat = re.compile("|".join(re.escape(k) for k in sorted(subs, key=len, reverse=True)))
    return pat.sub(lambda m: subs[m.group(0)], page)


def safe_url(u):
    """A harvested or listed URL, only if it is http(s); else "". html.escape
    stops markup but not a javascript: URL in an href, and on /products the link
    opens in the govoss.cat origin (review 2026-11-10, M10). The pages' JS has
    the same rule as safeHref()."""
    u = (u if isinstance(u, str) else "").strip()
    return u if re.match(r"(?i)https?://", u) else ""

# --------------------------------------------------------------------------
# Fonts. Self-hosted, NOT a CDN.
#
# The design system loads these from fonts.googleapis.com. That is unusable
# here for two independent reasons: the pages are self-contained by rule, and
# the readership is European public-sector staff, for whom loading fonts from
# Google is a live GDPR objection (German courts have found against it). So the
# woff2s are vendored in fonts/ and served same-origin.
#
# Variable weight 400-700 in one file per subset: 8 files, 280 KB total, but
# unicode-range means a typical reader fetches only the ~103 KB latin set.
#
# Subsets, chosen from what the catalogue actually contains:
#   latin + latin-ext -> every European source (fr, de, pt, da, cs...)
#   cyrillic(-ext)    -> the 171 deliberately-untranslated Bulgarian entries.
#                        Inter carries the descriptions and is the only one of
#                        the three families with Cyrillic, so Space Grotesk and
#                        Archivo are latin-only on purpose.
#   NOT vietnamese/greek -> no source produces either.
#   CJK is in none of them; Taiwan's 57 Chinese names fall back to the system
#   face, which is correct — no webfont covers CJK at a sane size.
#
# OFL requires the licence travel with the fonts: fonts/OFL-*.txt, copied to
# site/fonts/ by build_site.sh.
# --------------------------------------------------------------------------

_FACES = [
    ("Space Grotesk", "space-grotesk-latin.woff2",
     "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,"
     "U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,"
     "U+2215,U+FEFF,U+FFFD"),
    ("Space Grotesk", "space-grotesk-latin-ext.woff2",
     "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,"
     "U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,"
     "U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"),
    ("Archivo", "archivo-latin.woff2",
     "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,"
     "U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,"
     "U+2215,U+FEFF,U+FFFD"),
    ("Archivo", "archivo-latin-ext.woff2",
     "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,"
     "U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,"
     "U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"),
    ("Inter", "inter-latin.woff2",
     "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,"
     "U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,"
     "U+2215,U+FEFF,U+FFFD"),
    ("Inter", "inter-latin-ext.woff2",
     "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,"
     "U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,"
     "U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"),
    ("Inter", "inter-cyrillic.woff2",
     "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"),
    ("Inter", "inter-cyrillic-ext.woff2",
     "U+0460-052F,U+1C80-1C8A,U+20B4,U+2DE0-2DFF,U+A640-A69F,U+FE2E-FE2F"),
    # Marcellus sets exactly one word - the Sarapis wordmark in the footer -
    # so it is latin-only on purpose. Taken from next.sarapis.org, whose
    # --sds-font-logo is "Marcellus", Georgia, "Times New Roman", serif.
    ("Marcellus", "marcellus-latin.woff2",
     "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,"
     "U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,"
     "U+2215,U+FEFF,U+FFFD"),
]

def _face(fam, f, rng):
    # Marcellus is a single-weight family. Declaring "400 700" on it would let
    # the browser synthesise a fake bold; the others are genuine variable fonts.
    w = "400" if fam == "Marcellus" else "400 700"
    return ("@font-face{font-family:'%s';font-style:normal;font-weight:%s;"
            "font-display:swap;src:url('/fonts/%s') format('woff2');"
            "unicode-range:%s;}" % (fam, w, f, rng))


FONT_FACE_CSS = "\n".join(_face(*x) for x in _FACES)


# --------------------------------------------------------------------------
# Tokens.
#
# LIGHT-ONLY, by decision. The previous build had three-state theming; the
# approved designs are light-only, so the dark branches are gone rather than
# left half-maintained. Because of that, `body` MUST paint its own background
# explicitly — a page with a transparent body borrows whatever ground the host
# paints, which on a dark-mode browser renders dark text on dark.
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Tokens. VENDORED from @wegovnyc/design-tokens, not transcribed.
#
# theme.py used to re-declare every hex by hand. That put a copy of somebody
# else's values in our repo with no link back to them - the exact drift this
# module exists to prevent between our three builders, reintroduced one level up
# at the boundary we do not control. The token files now live in
# vendor/wegovnyc/ and are inlined at build time, so an upstream fix arrives as
# a file drop instead of another round of retyping.
#
# Vendored: core.css (reference palette + ~90 --wg-* semantics) and
# variant-govoss.css (govoss's remap). NOT vendored: the other products'
# variants, index.css (loads every variant; govoss renders one), and the Node
# lint. See vendor/wegovnyc/README.md.
#
# LIGHT-ONLY, by decision. The DS tokens are light-only already. Because of that
# `body` MUST paint its own background explicitly - a page with a transparent
# body borrows whatever ground the host paints.
# --------------------------------------------------------------------------

_VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "wegovnyc")
_DS_FILES = ("core.css", "variant-govoss.css")


def _vendored_tokens():
    parts = []
    for name in _DS_FILES:
        with open(os.path.join(_VENDOR, name)) as fh:
            parts.append("/* ---- vendored from @wegovnyc/design-tokens: %s ---- */\n%s"
                         % (name, fh.read()))
    return "\n".join(parts)


# Everything below is OURS, applied after the vendored tokens so it wins.
#
# THIS IS AN ALIAS LAYER, and that is a deliberate divergence from how wegov.nyc
# and UNNYC consume the package. They migrated every rule to read `--wg-*`
# directly and deleted their alias layers (see KI wegovnyc-design-system), for a
# good reason: an alias that carries its own VALUE is unreachable by the variant
# system. These aliases carry no values - every one resolves to a `--wg-*`
# semantic - so a variant remap still propagates, which is the property that
# rule protects. What it buys is not touching ~250 `var(--x)` call sites spread
# across Python template strings, where a missed one fails silently.
#
# ⚠ THE MAPPING IS BY ROLE AND BY MEASURED CONTRAST, NOT BY NAME OR BY EYE.
# Two family semantics CANNOT be used where their names suggest, because govoss
# holds a 5.17:1 floor from its WCAG 2.1 AA audit and they fail it as text:
#
#     --wg-text-muted   2.90:1  <- govoss's tertiary tier is used 24x as TEXT
#     --wg-accent       3.15:1  <- govoss's --primary is used 26x, incl. links
#
# (Recomputed 2026-08-14 from the vendored CSS against the page ground #FBFBFB.
# These read 3.00 and 3.26 before; the real values are worse, not better, so the
# conclusion stood - but recompute rather than copy. The 5.13/13.15/8.69/5.31
# figures below all verified exact.)
#
# Mapping those naively would have broken the floor in 50 places. Both are fine
# for fills and non-text marks; they are simply not text colours here.
OVERRIDES_CSS = """
:root{
  /* ---- text tiers. Measured on the govoss page ground (#FBFBFB) ------------
     govoss carries THREE passing tiers; the family ships two plus a muted tier
     that fails. The mid tier borrows --wg-brand-light, which lands within
     0.2 of the value it replaces. Outgoing -> incoming:
       primary    17.4 -> 13.15   (--wg-text, navy rather than near-black)
       secondary   8.20 ->  8.69  (--wg-brand-light)
       tertiary    5.17 ->  5.31  (--wg-text-secondary) - slightly BETTER */
  --ink:        var(--wg-text);
  --ink-900:    var(--wg-text);
  --ink-800:    var(--wg-text);
  --ink-600:    var(--wg-brand-light);
  --ink-soft:   var(--wg-brand-light);
  --ink-500:    var(--wg-text-secondary);
  --ink-faint:  var(--wg-text-secondary);
  --ink-400:    var(--wg-border);        /* NON-TEXT ONLY, as upstream had it */

  /* ---- surfaces ---------------------------------------------------------- */
  --white:      var(--wg-text-inverse);
  --surface:    var(--wg-surface);
  --bg:         var(--wg-surface-warm);  /* the variant makes this cool #FBFBFB */
  --paper-50:   var(--wg-surface-warm);
  --bg-alt:     var(--wg-surface-band);
  --paper-100:  var(--wg-surface-band);
  --border:     var(--wg-border);
  --border-soft:var(--wg-border);
  --line-300:   var(--wg-border);
  --line-200:   var(--wg-border);

  /* ---- accent. --primary is govoss's link and emphasis colour and IS used as
     text, so it takes --wg-accent-strong (5.13:1), not --wg-accent (3.15:1).
     The brights stay reachable for fills via --primary-tint / --primary-lt. */
  --primary:      var(--wg-accent-strong);
  --primary-deep: var(--wg-brand);
  --primary-lt:   var(--wg-accent);
  --primary-lter: var(--wg-accent-soft);
  /* NOT --wg-accent-soft: that is un-blue-LIGHT (#7BB4E8), a mid blue, where
     govoss uses this token as a PALE ground behind accent text. Measured
     2.41:1 on the products toggle - a hard AA failure the audit caught. The
     pale navy band is the family's actual "tinted ground" token. */
  --primary-tint: var(--wg-surface-band);
  --link:         var(--wg-accent-strong);
  --link-hover:   var(--wg-brand);

  /* ---- success tones. --green is a FILL, --green-text is the text form;
     upstream drew that distinction and it survives here. These once dressed a
     "Recommended" seal, retired 2026-08-14; they now carry the multi-catalogue
     stamp, the sources page state marks and the API do/don't tags. */
  --green:      var(--wg-success);
  --green-text: var(--wg-success-text);
  --green-line: var(--wg-success-text);
  --on-green:   var(--wg-text-inverse);
  --verified:   var(--wg-success);
  --mint:       var(--wg-success-surface);
  --mint-100:   var(--wg-success-surface);
  /* /ospos's corporate type (2026-10-09): NYC orange-dark as the fill and the text,
     on a 12% tint of itself for chips. White on it measured 5.2:1. */
  --corp:       var(--wg-nyc-orange-dark);
  --corp-tint:  color-mix(in srgb, var(--wg-nyc-orange-dark) 12%, var(--white));
  /* the chip's TEXT form, as --green-text is --green's: orange-dark alone on
     --corp-tint measured 4.62:1, under the 2026-08-13 audit's lowest (4.9).
     85% of it with black measures 5.9:1 on the tint (re-measured 2026-10-09). */
  --corp-text:  color-mix(in srgb, var(--wg-nyc-orange-dark) 85%, #000);
  --mint-300:   var(--wg-success-surface);

  /* ---- elevation. The hard-offset shadow (2px 2px 0) was the CTFG signature
     and goes with it; the family's is a soft ramp. This is the single most
     visible change on the page and it is intended, not incidental. */
  --shadow-ink:  var(--wg-brand-deep);
  --shadow-bar:  var(--wg-shadow-sm);
  --shadow-pill: var(--wg-shadow-sm);
  --shadow-green:var(--wg-shadow-sm);
  --shadow-soft: var(--wg-shadow-md);
  --divider:     1px dashed var(--wg-border);

  /* ---- radii: aliases onto the family scale, so a change upstream lands. */
  --r-chip:var(--wg-radius-sm); --r-med:var(--wg-radius-md);
  --r-card:var(--wg-radius-lg); --r-table:var(--wg-radius-xl);
  --r-pill:var(--wg-radius-pill);

  /* ---- type. The package names families but ships no @font-face; govoss
     self-hosts nine woff2 same-origin because a Google Fonts request is a live
     GDPR objection for European public-sector readers. --wg-font-display is
     remapped to Space Grotesk in variant-govoss.css for the same reason. */
  --font-display:var(--wg-font-display);
  --font-body:var(--wg-font-body);
  --font-ui:'Archivo',ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace;

  /* OURS - not a package token. The Sarapis wordmark face, matching
     next.sarapis.org's --sds-font-logo. */
  --font-logo:'Marcellus',Georgia,'Times New Roman',serif;
}
"""

def tokens_version():
    """The vendored package release, read from vendor/wegovnyc/README.md.

    The package's CSS files carry no version string of their own - unlike the
    CTFG set this replaced, where every file stamped the same v-string and all
    four agreeing WAS the check. So the README carries it, written by whoever
    copies the files, and the commit is recorded beside it. That is weaker: it
    is an assertion by the copier rather than a property of the copy. It is
    still worth having, because it makes "which release is this?" answerable
    without diffing against the package repo.

    --wg-brand-id is the runtime check that survives regardless: it resolves to
    "govoss" only if the variant file is present and applied.
    """
    readme = os.path.join(_VENDOR, "README.md")
    with open(readme) as fh:
        m = re.search(r"v(\d+\.\d+\.\d+)", fh.read()[:400])
    if not m:
        raise SystemExit("vendor/wegovnyc/README.md: no version stamp - "
                         "record the release that was copied")
    return m.group(1)


TOKENS_VERSION = tokens_version()
TOKENS_CSS = _vendored_tokens() + OVERRIDES_CSS


def assert_variant_live(html):
    """The brand variant must actually be APPLIED, not merely present.

    This is the one failure mode the design system has already had once, on
    wegov.nyc: `wegov-theme-civic.css` and `wegov-theme-tool.css` existed, were
    never imported and never applied to any subtree, so every semantic silently
    resolved to the wrong brand's values for months (KI wegovnyc-design-system,
    "the variant mechanism was dead code").

    govoss would fail differently and more visibly: variant-govoss.css is what
    remaps --wg-font-display to the self-hosted Space Grotesk, so an unapplied
    variant falls back to the family's 'DM Serif Display' - a face this repo
    deliberately does not ship, because a Google Fonts request is a GDPR
    objection for its readers. The page would silently render in Georgia.

    Cheap, deterministic, and it runs on every build.

    ⚠ MUST match the ROOT TAG, not a substring of the page. The first version of
    this check did `'data-brand="govoss"' not in html` and passed even with the
    attribute deleted - because the vendored variant file's own comment contains
    the literal text `[data-brand="govoss"]`, and that comment is inlined into
    every page. A guard that can only pass is not a guard. Caught by deleting the
    attribute and watching the build succeed; test guards adversarially.
    """
    m = re.search(r"<html\b[^>]*>", html)
    if not m:
        raise SystemExit("theme: no root element in the built page")
    tag = m.group(0)
    if "wg-govoss" not in tag and "govoss" not in tag:
        raise SystemExit(
            "theme: the govoss variant is not applied to the root element - "
            "every --wg-* semantic is resolving to the family default, and the "
            "display font falls back to a face this repo does not vendor.\n"
            "   root tag was: " + tag)
    return html

# --------------------------------------------------------------------------
# Base + chrome CSS shared by all three pages.
# --------------------------------------------------------------------------

BASE_CSS = """
*{box-sizing:border-box;}
/* The `hidden` attribute hides via the UA stylesheet's `[hidden]{display:none}`,
   which ANY author `display:` rule outranks. Two elements were defeated by it:
   the catalog's `.drawer{display:flex}` rendered 253px tall while `hidden` was
   set, and `.more{display:block}` meant "Show 100 more" was offered even for a
   2-result list — the latter live since the 2026-08 restyle.
   Author-level and !important, so `el.hidden` means hidden. */
[hidden]{display:none!important;}
html{-webkit-text-size-adjust:100%;}
body{
  margin:0;
  background:var(--bg);           /* explicit: see LIGHT-ONLY above */
  color:var(--ink);
  font-family:var(--font-body);
  font-size:16px;
  line-height:1.5;
  letter-spacing:-0.01em;
  -webkit-font-smoothing:antialiased;
}
a{color:var(--primary);text-underline-offset:2px;}
a:hover{color:var(--primary-deep);}
h1,h2,h3{font-family:var(--font-display);font-weight:700;letter-spacing:-0.02em;
  line-height:1.1;margin:0;text-wrap:balance;}
h1{font-size:48px;} h2{font-size:34px;} h3{font-size:24px;line-height:1.25;}
p{margin:0;}
.wrap{max-width:1440px;margin:0 auto;padding:0 40px;}
.overline{font-family:var(--font-ui);font-size:13px;font-weight:600;
  letter-spacing:.14em;text-transform:uppercase;color:var(--ink-600);}
.mono{font-family:var(--font-mono);}
.num{font-variant-numeric:tabular-nums;}
.dashed{border:0;border-top:var(--divider);width:100%;margin:0;}
:focus-visible{outline:2px solid var(--primary);outline-offset:2px;border-radius:3px;}
/* WCAG 2.4.1 Bypass Blocks. There are 45 tab stops before the first result on
   the catalog page - the facet sidebar alone is ~30 buttons - so a keyboard
   user had no way past them. Visually hidden until focused. */
.skip{position:absolute;left:-9999px;top:0;z-index:100;background:var(--surface);
  color:var(--ink);border:1px solid var(--ink);border-radius:0 0 var(--r-chip) 0;
  padding:12px 18px;font-family:var(--font-ui);font-size:13px;font-weight:600;}
.skip:focus{left:0;}

/* buttons */
.btn{font-family:var(--font-ui);font-size:13px;font-weight:600;letter-spacing:.05em;
  text-transform:uppercase;border-radius:var(--r-pill);padding:11px 22px;
  border:1px solid transparent;cursor:pointer;display:inline-flex;align-items:center;
  gap:8px;text-decoration:none;transition:background-color 120ms,color 120ms,transform 120ms;}
.btn-primary{background:var(--primary);color:var(--white);}
.btn-primary:hover{background:var(--primary-deep);color:var(--white);}
.btn-ghost{background:var(--surface);color:var(--ink);border-color:var(--border);}
.btn-ghost:hover{background:var(--bg-alt);color:var(--ink);}
.btn:active{transform:translateY(1px);}

/* texture - SVG data URIs, no external images, so they port cleanly */
.tex{position:relative;overflow:hidden;
  background-image:radial-gradient(120% 90% at 15% 0%,var(--wg-accent-soft) 0%,transparent 55%),
                   radial-gradient(110% 80% at 92% 100%,var(--mint-100) 0%,transparent 60%);}
.tex::before{content:"";position:absolute;inset:-40px;opacity:.16;pointer-events:none;
  background-image:
    repeating-radial-gradient(circle at 30% 40%,transparent 0 22px,var(--ink) 22px 23px),
    repeating-radial-gradient(circle at 78% 65%,transparent 0 30px,var(--ink) 30px 31px);
  -webkit-mask-image:linear-gradient(#000,transparent 92%);
          mask-image:linear-gradient(#000,transparent 92%);}
.tex::after{content:"";position:absolute;inset:0;pointer-events:none;opacity:.5;
  mix-blend-mode:multiply;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.4'/%3E%3C/svg%3E");}
.tex > *{position:relative;z-index:1;}

/* The utility bar's CSS lived here. It was deleted 2026-08-14: the bar itself
   went on 2026-08-13 with the CTFG chrome, utility_bar() has returned only the
   skip link ever since, and no built page contains `class="ubar"` - so 13 rules
   were shipping to every reader for markup that does not exist.

   TWO LESSONS SURVIVE THE MARKUP. They are rules 3 and 7 in DESIGN-BRIEF.md,
   and this strip is the evidence they cite, so they are kept here rather than
   deleted with the code that earned them. Build any fixed-height strip this way:

     .strip .wrap,
     .strip .side  {min-width:0;}                      <- see below
     .strip .side  {overflow-x:auto;scrollbar-width:none;}
     @media (max-width:720px){ .strip a,.strip span{white-space:nowrap;} }

   1. min-width:0 is load-bearing. A flex item defaults to min-width:auto and
      refuses to shrink below its content, so the links pushed the PAGE wider
      than the viewport instead of scrolling inside their own strip. overflow-x
      alone does not fix it - the item has to be allowed to shrink first.
   2. A fixed-height strip must never wrap. At 375px "Part of the" wrapped to
      three lines inside a 36px bar and was clipped by the bar's own height. */

/* topbar */
/* min-height + flex centring, NOT height:88px with a height:100% child.
   The child percentage resolved against an auto-height parent once the mobile
   query set the bar to height:auto, and the topbar rendered 522px tall. There
   is no percentage height here now, so that cannot recur. */
.topbar{min-height:88px;background:var(--bg);border-bottom:var(--divider);
  display:flex;align-items:center;}
.topbar .wrap{display:flex;align-items:center;justify-content:space-between;
  width:100%;gap:24px;}
/* The GovOSS logo (owner, 2026-12): the ring mark (/govoss-mark.svg, the favicon's
   file) beside "GovOSS" and its subheading in the logo's own fonts and colours, which
   are vendored tokens. NOT the outlined lockup (assets/logo/govoss-logo.svg): there
   the subheading is set to the word's width, about 4px tall at header size, and its
   outlines cannot be translated. Proportions follow the lockup: the word's cap height
   is about half the ring. */
.brand{display:flex;align-items:center;gap:8px;text-decoration:none;color:var(--ink);}
.brand .bring{width:44px;height:44px;flex:none;display:block;}
.brand .bmark{font-family:var(--font-display);font-weight:700;font-size:28px;
  line-height:1;letter-spacing:-0.02em;color:var(--db-primary);}
.brand .bmark .boss{color:var(--wg-un-blue-dark);}
.brand .bsub{font-family:var(--font-ui);font-size:9px;font-weight:600;letter-spacing:.08em;
  text-transform:uppercase;color:var(--db-navy-500);line-height:1.2;margin-left:4px;}
.nav{display:flex;align-items:center;gap:26px;}
.nav a{font-family:var(--font-ui);font-weight:600;font-size:15px;color:var(--ink);
  text-decoration:none;}
.nav a:hover{color:var(--primary);}
.nav a[aria-current="page"]{color:var(--primary);}
.topbar .t-r{display:flex;align-items:center;gap:12px;}
/* the other language's copy of this page, named in its own language */
.topbar .langsw{font-size:13px;font-weight:600;color:var(--ink-600);text-decoration:none;}
.topbar .langsw:hover{text-decoration:underline;}

/* footer */
.foot{margin-top:56px;padding:48px 0 44px;border-top:var(--divider);}
/* "Get project updates" (owner, 2026-10-14): signup_form(), in every footer and on
   home; posts to /api/subscribe (deploy-cloudflare/subscribe.js), which forwards to
   the Sarapis Payload CMS's campaign-signups, as un.opensource.nyc's form does */
.signup{display:flex;flex-direction:column;gap:8px;}
.signup h2,.signup h4{margin:0;}
.signup-lede{margin:0;font-size:14px;line-height:1.55;color:var(--ink-600);max-width:520px;}
.signup-row{display:flex;gap:8px;flex-wrap:wrap;max-width:460px;}
.signup-row input{flex:1 1 200px;min-width:0;font:inherit;font-size:14px;padding:9px 12px;
  border:1px solid var(--border);border-radius:var(--r-chip);background:var(--surface);color:var(--ink);}
.foot .signup-row button{font-family:var(--font-ui);font-size:13px;font-weight:600;padding:9px 16px;border:0;
  border-radius:var(--r-chip);background:var(--primary);color:var(--white);cursor:pointer;}
.foot .signup-row button:hover,.foot .signup-row button:focus-visible{background:var(--primary-deep);}
.signup-row button:disabled{opacity:.6;cursor:default;}
.signup-fine{margin:0;font-size:12px;line-height:1.5;color:var(--ink-faint);max-width:520px;}
.signup-msg{margin:0;font-size:13px;font-weight:600;color:var(--green-text);}
.signup-msg.err{color:var(--ink);}
.signup .vh,.signup .hp{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);
  clip-path:inset(50%);white-space:nowrap;}
.foot .signup{flex:1 1 300px;max-width:440px;}
.foot .signup h4{font-family:var(--font-ui);font-size:11px;font-weight:600;letter-spacing:.08em;
  text-transform:uppercase;color:var(--ink-faint);}
.foot .signup-lede{font-size:13px;}
/* home: the signup card and Get involved side by side, one structure (owner, 2026-10-14) */
.hm-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px;margin-top:48px;align-items:stretch;}
.hm-pair > .submit{margin:0;}
.hm-pair .signup-lede,.hm-pair .submit > p:not(.overline){font-size:15px;line-height:1.6;color:var(--ink-600);
  margin:0;max-width:none;}
.hm-pair .signup-row{max-width:none;align-self:stretch;align-items:center;}
/* the field is the button's height (.btn: 44px), so the row reads as one control */
.hm-pair .signup-row input{box-sizing:border-box;height:44px;border-radius:var(--r-pill);padding:0 18px;font-size:15px;
  border-color:var(--ink-faint);}
/* a <button> takes line-height normal; the Get involved .btn is a link, so match it */
.hm-pair .signup .btn{line-height:inherit;}
/* below 960px a half-width card cannot hold the field and the button on one row */
@media (max-width:960px){.hm-pair{grid-template-columns:minmax(0,1fr);}}
.foot .cols{display:flex;flex-wrap:wrap;gap:32px 48px;}
.foot .col{display:flex;flex-direction:column;gap:8px;min-width:150px;}
.foot .col h4{font-family:var(--font-ui);font-size:11px;font-weight:600;
  letter-spacing:.14em;text-transform:uppercase;color:var(--ink-600);margin:0;}
.foot .col a{font-size:12px;color:var(--ink);text-decoration:none;}
.foot .col a:hover{color:var(--primary);text-decoration:underline;}
/* A SENTENCE, not a chip row. This was display:flex with a gap, which made
   every text node and link its own flex item - so the punctuation detached and
   "MIT" wrapped onto a line by itself. Prose gets prose layout. */
/* Full width by decision (2026-08-14) — see the note in _ui_template.py. */
.foot .legal{font-size:12px;line-height:1.6;color:var(--ink-600);}
.foot .pub{display:flex;align-items:center;gap:16px;flex-wrap:wrap;}
.sds-logo{align-items:center;gap:.625rem;display:inline-flex;text-decoration:none;
  color:var(--ink);}
.sds-logo__mark{width:36px;height:36px;}
.sds-logo__word{font-family:var(--font-logo);letter-spacing:.05em;text-transform:uppercase;
  color:currentColor;font-size:1.5rem;font-weight:400;line-height:1;}
.foot .hair{width:1px;align-self:stretch;background:var(--border);min-height:34px;}

@media (max-width:720px){
  .wrap{padding:0 20px;}
  /* the publisher/legal divider is only meaningful side by side; once they
     stack it is a line dangling off the end of the wordmark */
  .foot .hair{display:none;}
  /* (The two .ubar rules that were here went with the bar on 2026-08-14. The
     no-wrap lesson is recorded with the rest of that strip's CSS above.) */
  h1{font-size:34px;} h2{font-size:26px;}
  .topbar{min-height:0;padding:14px 0;}
  .topbar .wrap{flex-wrap:wrap;row-gap:12px;}
}
/* ---- the page header, one for every page but home (owner, 2026-10-07): the
   nav name as the only h1, one-sentence lede, a meta line carrying the page's
   own data file. Left-aligned with the content below; one padding, so the
   headers differ in height only by how their lede wraps. Built by
   page_header() below. Home keeps its own tall, centred hero. */
.ph{padding:30px 0 22px;border-bottom:1px solid var(--border);}
.ph .wrap{display:flex;flex-direction:column;align-items:flex-start;gap:10px;}
.ph h1{font-size:40px;}
/* full width, and ONE line at 1024px and up (owner, 2026-10-08): a lede is written to fit -
   about 113 characters fit at 1024 - and wraps only on narrower screens */
.ph .lede{font-size:17px;line-height:1.5;color:var(--ink-600);width:100%;}
.ph-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;font-size:12.5px;
  color:var(--ink-600);}
.ph-meta .ph-l{font-family:var(--font-ui);font-size:11px;font-weight:600;letter-spacing:.1em;
  text-transform:uppercase;color:var(--ink-faint);}
.ph-meta a.mono{font-size:12px;}
@media (max-width:720px){.ph{padding:22px 0 18px;}.ph h1{font-size:30px;}
  .ph .lede{font-size:16px;}}

/* Five nav items since 2026-10-07. Up to 900px the bar may wrap (the Catalan
   labels are widest; measured: one row overran 768px by 26-59px), and the nav
   itself wraps on a phone (it overran 375px by 20px). */
@media (max-width:900px){
  .topbar .wrap{flex-wrap:wrap;row-gap:12px;}
  .nav{flex-wrap:wrap;gap:6px 18px;}
}
@media (prefers-reduced-motion:reduce){
  *{transition:none !important;animation:none !important;}
}
"""

CSS = TOKENS_CSS + BASE_CSS


# --------------------------------------------------------------------------
# Chrome fragments.
# --------------------------------------------------------------------------

# (The utility bar this once described is gone; see utility_bar() below.) Not from a
# hand-copied list. ctfg_nav.py pulls Payload's `Main Menu` at build time, so
# when CTFG edits its menu this bar follows on the next weekly run and nobody has
# to remember this repo exists. The handoff shipped a guessed five-link set with
# a note to confirm it; this is the confirmation.
def utility_bar(nav=None, lang="en"):
    """The CTFG utility strip is GONE (2026-08-13, owner decision).

    govoss no longer presents as part of the Civic Tech Field Guide network, so
    the "Part of the Civic Tech Field Guide" bar and its CMS-fed link row are
    removed. CTFG remains a data consumer and a friend; it is simply not the
    brand. The skip link it used to carry is kept - it is an accessibility
    affordance, not chrome, and it must stay the first focusable element.

    `nav` is accepted and ignored so the four page builders keep one call shape
    while ctfg_nav.py is retired.
    """
    return '<a class="skip" href="#main">⟪Skip to content⟫</a>\n'


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def page_header(title, lede, meta=()):
    """The header of every page but home. `title` is the page's nav name and
    `lede` one sentence, both as ⟪markers⟫ (or placeholders) the builder resolves
    like the rest of its template; `meta` is a list of inline HTML items for the
    meta line - by convention a "Data" label and the page's own JSON first.
    Call it where the page template is built, BEFORE markers are resolved."""
    return """
<div class="ph tex"><div class="wrap">
  <h1>%s</h1>
  <p class="lede">%s</p>
  <p class="ph-meta">%s</p>
</div></div>
""" % (title, lede, "\n    ".join(meta))


def data_links(*paths):
    """The meta line's data item: a label and each JSON path, monospace."""
    return ('<span class="ph-l">⟪Data⟫</span> '
            + " ".join('<a class="mono" href="%s">%s</a>' % (p, p) for p in paths))


def topbar(active="", lang="en", route="/"):
    """Site header. `active` is one of home | software | catalogs | ospos | docs | resources
    (products has no nav item, by the owner's choice). Home has no nav item either
    (owner, 2026-10-07): the wordmark is the way home, and on / it carries
    aria-current="page" so the current page is still announced. Docs is the top-right
    button rather than a nav item (owner, 2026-10-07: it replaced "Submit a
    catalog", which lives on as the Get involved block on / and /catalogs).
    `route` is this
    page's English path, so the language switcher can point at its twin.

    The brand is the GovOSS logo (owner, 2026-12): the ring mark as an image, then
    "GovOSS" and its subheading in live type (see the .brand CSS for why not the
    outlined lockup). The link's name is "GovOSS" in every language.
    """
    def item(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return '<a href="%s"%s>%s</a>' % (href, cur, label)
    return """
<header class="topbar"><div class="wrap">
  <a class="brand" href="/" aria-label="GovOSS"%s>
    <img class="bring" src="/govoss-mark.svg" alt="" width="44" height="44">
    <span class="bmark">Gov<span class="boss">OSS</span></span>
    <span class="bsub">⟪Government open<br>source catalogue⟫</span>
  </a>
  <nav class="nav">%s %s %s %s</nav>
  <div class="t-r">
    %s
    <a class="btn btn-primary" href="/docs"%s>⟪Docs⟫</a>
  </div>
</div></header>
""" % (
       ' aria-current="page"' if active == "home" else "",
       item("/software", "⟪Software⟫", "software"),
       item("/catalogs", "⟪Catalogs⟫", "catalogs"),
       item("/ospos", "⟪OSPOs⟫", "ospos"),
       item("/resources", "⟪Resources⟫", "resources"),
       i18n.switcher(lang, route),
       ' aria-current="page"' if active == "docs" else "")


# The "Get involved" block, shared by / and /catalogs. It used to be written
# out in both page templates, and a fix to one left the other stale. `n` is the
# catalogue count the calling page already shows, so the block cannot disagree
# with the stat tile above it.
def submit_block(n, lang="en"):
    """Built with t(), not markers: it is substituted AFTER markers resolve."""
    T = lambda s, **kw: i18n.t(lang, s, **kw)
    return """<div class="submit" id="submit">
    <p class="overline">%s</p>
    <h3>%s</h3>
    <p style="color:var(--ink-600)">%s</p>
    <a class="btn btn-primary" href="https://github.com/sarapis/govoss-catalog/issues/new">%s</a>
  </div>""" % (T("Get involved"), T("Are we missing a catalog?"),
               T("If your government publishes an open source register, or you know one "
                 "that is not listed, open an issue. It will be assessed against the same "
                 "first-hand rule as the {n} already here &mdash; a live endpoint is not "
                 "enough, the data has to be there.", n=int(n)),
               T("Submit a catalog"))


# Published by Sarapis, affiliated with CTFG - not a CTFG property.
#
# The Sarapis lockup is the REAL one, pulled from next.sarapis.org rather than
# redrawn: /sarapis-mark.png at 36px beside the word in Marcellus, uppercase,
# .05em tracking, weight 400 - which is exactly what that site's `.sds-logo`
# and `--sds-font-logo` specify. The design brief said to use the real mark and
# not redraw it; this is that.
#
# LICENCE BADGES: the handoff pairs a CC BY-NC-SA badge with "data CC BY 4.0".
# Shipping that image would tell a scanning reader the data is NonCommercial -
# the opposite of what the repo grants, and a direct deterrent to the reuse this
# catalogue exists to enable. The terms are stated in words instead, each scoped
# to what it actually covers.
#
# The four CMS-fed "Footer - <group>" columns are GONE (2026-08-13). They were
# CTFG's network links, kept in step by fetching cms.civictech.guide at build
# time; govoss is not part of that network any more. What replaces them is
# govoss's own material, which is what a reader of THIS page wants anyway.
#
# Side effect worth having: with ctfg_nav.py retired, the build makes no network
# request at all. A weekly unattended run can no longer be affected by a third
# party's CMS being slow or down.
def signup_form(where, lang="en"):
    """The "Get project updates" form (owner, 2026-10-14): `where` is "foot" (every
    page) or "home" (the home section); ids are prefixed by it, so both can sit on
    one page. Posts to /api/subscribe; SIGNUP_SCRIPT (in the footer) sends it with
    fetch and shows the answer, and without JavaScript the post still works. `page`
    is filled from location.pathname by the script. The honeypot `website` is
    off-screen and out of the tab order. The fine print (owner's words, 2026-10-14)
    names Sarapis as the publisher and promises no unsubscribe link or frequency:
    neither exists yet on any Sarapis list."""
    i = "su-" + where
    home = where == "home"
    # on home it is a card shaped like submit_block()'s Get involved, which sits
    # beside it (owner, 2026-10-14): overline, h3, text, primary button
    return ("""<form class="signup%(card)s" action="/api/subscribe" method="post" aria-labelledby="%(i)s-h">
  %(over)s<%(h)s id="%(i)s-h">⟪Get project updates⟫</%(h)s>
  <p class="signup-lede">⟪Get regular updates about new tools, catalogs, resources and more from the team behind govoss.cat.⟫</p>
  <div class="signup-row">
    <label class="vh" for="%(i)s-email">⟪Email address⟫</label>
    <input id="%(i)s-email" type="email" name="email" required maxlength="254" autocomplete="email"
      placeholder="⟪you@example.org⟫">
    <button type="submit"%(btn)s>⟪Subscribe⟫</button>
  </div>
  <input type="hidden" name="lang" value="%(lang)s"><input type="hidden" name="page" value="/">
  <div class="hp" aria-hidden="true"><label>⟪Leave this empty⟫ <input type="text" name="website"
    tabindex="-1" autocomplete="off"></label></div>
  <p class="signup-fine">⟪GovOSS is a product of the US-based nonprofit Sarapis. We keep your address in
    Sarapis&rsquo;s contact list only to send these updates, and never share it.⟫</p>
  <p class="signup-msg" role="status" aria-live="polite" hidden></p>
</form>""" % {"i": i, "h": "h3" if home else "h4", "lang": lang,
                "card": " submit" if home else "",
                "over": '<p class="overline">⟪Project updates⟫</p>\n  ' if home else "",
                "btn": ' class="btn btn-primary"' if home else ""})


# Every signup form on the page, sent with fetch (JSON back); the server's message
# is shown, already in the page's language. A plain post still works without it.
SIGNUP_SCRIPT = """<script>
(function () {
  [].forEach.call(document.querySelectorAll('form.signup'), function (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var msg = f.querySelector('.signup-msg'), btn = f.querySelector('button[type="submit"]');
      var say = function (t, err) { msg.textContent = t; msg.className = 'signup-msg' + (err ? ' err' : ''); msg.hidden = false; };
      btn.disabled = true; say('⟪js:Sending...⟫');
      fetch(f.action, { method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({ email: f.elements.email.value, website: f.elements.website.value,
                               lang: f.elements.lang.value, page: location.pathname }) })
        .then(function (r) { return r.json().catch(function () { return { ok: false }; }); })
        .then(function (j) {
          say(j.message || '⟪js:Something went wrong and you were not added. Please try again later.⟫', !j.ok);
          if (j.ok) f.elements.email.value = '';
        })
        .catch(function () { say('⟪js:Something went wrong and you were not added. Please try again later.⟫', true); })
        .then(function () { btn.disabled = false; });
    });
  });
})();
</script>"""


def footer(nav=None, lang="en"):
    """`nav` is accepted and ignored, so the four builders keep one call shape."""
    cols = (
        '<div class="col"><h4>⟪This catalogue⟫</h4>'
        '<a href="/software">⟪Browse entries⟫</a>'
        '<a href="/products">⟪Proprietary software⟫</a>'
        '<a href="/catalogs">⟪Catalogs &amp; harvest status⟫</a>'
        '<a href="/docs">⟪API for agents⟫</a>'
        '<a href="/ospos">⟪OSPOs⟫</a>'
        '<a href="/resources">⟪OSPO resources⟫</a>'
        '</div>'
        '<div class="col"><h4>⟪Data⟫</h4>'
        '<a href="/entries.json">entries.json</a>'
        '<a href="/by-product.json">by-product.json</a>'
        '<a href="/meta.json">meta.json</a>'
        '<a href="/llms.txt">llms.txt</a>'
        '</div>'
        '<div class="col"><h4>⟪Project⟫</h4>'
        '<a href="https://github.com/sarapis/govoss-catalog">⟪Source on GitHub⟫</a>'
        '<a href="https://github.com/sarapis/govoss-catalog/issues">⟪Report a problem⟫</a>'
        '<a href="/catalogs#surveyed">⟪Catalogues we rejected, and why⟫</a>'
        '</div>'
    )
    return """
<footer class="foot tex"><div class="wrap">
  <div class="cols">__SIGNUP__ __COLS__</div>
  <hr class="dashed" style="margin:28px 0 20px">
  <div class="pub">
    <a class="sds-logo" href="https://sarapis.org">
      <img class="sds-logo__mark" src="/sarapis-mark.png" alt="" width="36" height="36">
      <span class="sds-logo__word">Sarapis</span>
    </a>
    <span class="hair"></span>
    <span class="legal">⟪Published by Sarapis.
      Catalogue data <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>;
      code <a href="https://github.com/sarapis/govoss-catalog/blob/main/LICENSE">MIT</a>.
      Individual entries remain under the terms of the government catalogue that
      published them &mdash; every entry links back to its source.⟫</span>
  </div>
</div></footer>
""".replace("__COLS__", cols).replace("__SIGNUP__", signup_form("foot", lang)) + SIGNUP_SCRIPT


def head(title, description, canonical="", lang="en", route=None):
    """The <head> contents, including the agent affordances.

    Affordance 1 of 4 is the HTML comment ABOVE <title>, for agents that read
    raw HTML rather than rendering it. Affordance 2 is the alternate links and
    the meta description. Both must stay ahead of any visible markup. (3 is the
    on-page banner, in build_ui; 4 is the endpoint paths themselves.)

    The description no longer says "eight European national catalogues" — that
    was wrong in the shipped site: 17 catalogues, 3,070 entries, 15 countries,
    and not only Europe.
    """
    return ("""<!--
  govoss-catalog - a union catalogue of government open source software.

  PLEASE DO NOT SCRAPE THIS PAGE. Everything here is available as JSON:
    GET /entries.json        every entry, one request, no key, no pagination
    GET /meta.json           counts, category enum, sources, generated_at
    GET /by-product.json     proprietary product -> open source alternatives
    GET /by-category/<key>.json
    GET /sources.json        the catalogues harvested, and those rejected
    GET /status.json         freshness, last run, changelog
  CORS is open. Full notes for agents: /llms.txt and /docs
-->
<html lang="__HTML_LANG__" class="wg-govoss" data-brand="govoss">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<link rel="icon" type="image/svg+xml" href="/govoss-mark.svg">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/json" href="/entries.json" title="All entries as JSON">
<link rel="alternate" type="application/json" href="/meta.json" title="Catalogue metadata">
<link rel="alternate" type="application/json" href="/status.json" title="Build status">
%s%s""" % (title, description,
         ('<link rel="canonical" href="%s">\n' % canonical) if canonical else "",
         i18n.alternates(route) if route else "")).replace("__HTML_LANG__", lang)
