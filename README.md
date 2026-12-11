# cv

My CV, served at [cv.afonsoazaruja.com](https://cv.afonsoazaruja.com).

Everything comes from `cv.yaml` (English) and its translations, `cv.<lang>.yaml` (now `cv.pt.yaml`):

- **PDF** — [RenderCV](https://github.com/rendercv/rendercv) (Typst), one page, single column; one per language (`afonso-azaruja-cv.pdf`, `afonso-azaruja-cv-pt.pdf`).
- **Web pages** — `build_html.py` fills `template.html`: English at `/`, each translation at `/<lang>/`, with an EN | PT toggle (plain links), `hreflang` alternates and a download button for that language's PDF. Plain HTML/CSS, no JavaScript, with schema.org `Person` data.

```sh
./build.sh    # builds dist/ (needs uv)
./deploy.sh   # builds and rsyncs dist/ to the VPS (ssh host "site")
```

## Translations

`cv.yaml` is the original. Each translation keeps the same sections, entries, fields and bullets in the same order, with the same dates, links, contact details and `design`; only the text changes (section keys are the translated titles, e.g. `Experiência:`).

`check_translations.py` enforces this, and stamps each translation with the hash of the `cv.yaml` it matches. Any edit to `cv.yaml` stops `build.sh`, `deploy.sh` and commits until the translations are updated:

1. Edit `cv.yaml`.
2. Make the same change in `cv.pt.yaml`. To see what changed: `git diff $(git log -1 --format=%h -- cv.pt.yaml) -- cv.yaml`.
3. Run `./check_translations.py --accept` to record it, then build.

The commit check is a pre-commit hook; enable it once per clone with `git config core.hooksPath .githooks`.

To add a language: copy `cv.pt.yaml` to `cv.<lang>.yaml`, translate it, set its `locale` and `pdf_path`, add its section title to `design.sections.show_time_spans_in` (in every file), and add its interface texts to `UI` in `build_html.py`.

The server is the same Caddy VPS as the personal site, with this block in `/etc/caddy/Caddyfile`:

```
cv.afonsoazaruja.com {
    root * /var/www/cv.afonsoazaruja.com
    file_server
}
```
