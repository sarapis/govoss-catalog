#!/bin/bash
# Assemble the Vercel deploy directory from tracked sources.
#
# site/ is gitignored (it holds an 821KB copy of catalogue.html plus a ~2.8MB
# JSON export), so it MUST be fully reproducible from tracked files — an earlier
# revision kept vercel.json only inside site/, where the next rebuild would have
# silently dropped the CORS and content-type headers.
#
# The redirects in deploy-vercel.json exist because the first agent to use this
# catalogue probed /api/entries, /api/catalog, /data.json and /catalog.json and
# got 404 from all of them. Cheaper to answer where callers already look than to
# expect them to read docs.
#
# Content-Type is scoped to *.json and "/" separately on purpose: a blanket
# text/html on /(.*) would serve entries.json as HTML.
#
# Fonts are VENDORED, not loaded from a CDN. The design system's own CSS pulls
# Space Grotesk / Archivo / Inter from fonts.googleapis.com, which fails two
# tests here: the pages are self-contained by rule, and the readership is
# European public-sector staff, for whom a Google Fonts request is a live GDPR
# objection. So fonts/ is tracked in the repo and copied to site/fonts/, served
# same-origin. The OFL requires the licence travel with the fonts, so the
# OFL-*.txt files are copied too - do not drop them to save bytes.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p site site/fonts site/ca
# Since 2026-10-07: / is the home page and /software the catalog (build_ui.py writes
# both). Clean paths are served from <path>.html by site-worker.js.
cp home.html site/index.html
cp catalogue.html site/software.html
# Catalan copies (i18n.py); the other /ca/ pages are written by their builders
cp home.ca.html site/ca/index.html
cp catalogue.ca.html site/ca/software.html
# The pre-2026-10-07 page files must not linger in site/: _redirects 301s their
# paths, and a stale asset under the same name would be served instead.
rm -f site/sources.html site/api.html site/ca/sources.html site/ca/api.html
# Cloudflare Workers static assets (wrangler.site.jsonc): headers, redirects, and
# what never to upload. Same rules as deploy-vercel.json, in Cloudflare's format.
cp deploy-cloudflare/_headers deploy-cloudflare/_redirects deploy-cloudflare/.assetsignore site/
cp fonts/*.woff2 fonts/OFL-*.txt site/fonts/
# the real Sarapis mark, pulled from next.sarapis.org - not redrawn
cp assets/sarapis-mark.png site/
# the GovOSS ring: header mark and favicon; the touch icon is rendered from it
# (assets/logo/make_touch_icon.sh). Both are named at the root, where browsers look.
cp assets/logo/govoss-mark.svg assets/logo/apple-touch-icon.png site/
echo "site/ assembled: index.html + software.html + ca/ copies + _headers + _redirects + $(ls fonts/*.woff2 | wc -l | tr -d ' ') fonts"
