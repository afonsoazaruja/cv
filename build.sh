#!/bin/sh
# Build the CV into dist/: a PDF per language (RenderCV) and the web pages (build_html.py).
# cv.yaml is the English original; cv.<lang>.yaml are its translations.
set -e
cd "$(dirname "$0")"
./check_translations.py
rm -rf dist
for cv in cv.yaml cv.*.yaml; do
  uvx --from 'rendercv[full]==2.8' rendercv render "$cv" --dont-generate-html --dont-generate-markdown
done
rm -f dist/*.typ
uv run --no-project --with pyyaml python build_html.py
