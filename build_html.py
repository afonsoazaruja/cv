"""Render each CV (cv.yaml in English, cv.<lang>.yaml translations) as a plain HTML page (no JavaScript).

English goes to dist/index.html, every other language to dist/<lang>/index.html. Each page links to
the others with a language toggle and to the PDF of its own language. RenderCV makes the PDFs; this
makes the web pages from the same data. Run through build.sh, which provides PyYAML.
"""
import datetime
import html
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).parent
DIST = ROOT / 'dist'
SITE = 'https://cv.afonsoazaruja.com'
NETWORKS = {'LinkedIn': 'https://www.linkedin.com/in/{}', 'GitHub': 'https://github.com/{}'}

# Text that is not in the YAML. A new cv.<lang>.yaml needs an entry here too.
UI = {
    'en': {
        'name': 'English',
        'months': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
        'month_names': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                        'September', 'October', 'November', 'December'],
        'present': 'present',
        'degree': '{degree} in {area}',
        'description': 'CV of {name}, {headline} in {location}.',
        'download': 'Download PDF',
        'updated': 'Updated {month} {year}',
        'languages': 'Language',
    },
    'pt': {
        'name': 'Português',
        'months': ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'],
        'month_names': ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto',
                        'setembro', 'outubro', 'novembro', 'dezembro'],
        'present': 'presente',
        'degree': '{degree} em {area}',
        'description': 'CV de {name}, {headline} em {location}.',
        'download': 'Descarregar PDF',
        'updated': 'Atualizado em {month} de {year}',
        'languages': 'Idioma',
    },
}


def inline(text: str) -> str:
    """The Markdown RenderCV accepts in our fields: [links](url) and **bold**."""
    out = html.escape(str(text), quote=False)
    out = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', r'<a href="\2">\1</a>', out)
    return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', out)


def plain(text: str) -> str:
    return re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', str(text)).replace('**', '')


def section_title(key: str) -> str:
    """As RenderCV does it: keys with a capital or a space are kept, snake_case is capitalised."""
    if ' ' in key or any(c.isupper() for c in key):
        return key
    return ' '.join(w if w in {'and', 'of', 'in', 'for', 'to'} else w.capitalize() for w in key.split('_'))


class Page:
    def __init__(self, lang: str, source: Path, cv: dict, pdf: str):
        self.lang, self.source, self.cv, self.pdf = lang, source, cv, pdf
        self.ui = UI[lang]
        self.path = '/' if lang == 'en' else f'/{lang}/'

    def month(self, value) -> str:
        if str(value) == 'present':
            return self.ui['present']
        year, _, m = str(value).partition('-')
        return f"{self.ui['months'][int(m) - 1]} {year}" if m else year

    def when(self, entry: dict) -> str:
        if entry.get('date'):
            return self.month(entry['date'])
        if not entry.get('start_date'):
            return ''
        return f"{self.month(entry['start_date'])} – {self.month(entry['end_date'])}"

    def entry(self, title: str, entry: dict, sub: str = '') -> str:
        parts = ['<article>']
        if title:
            date = self.when(entry)
            parts.append(f'<header><h3>{inline(title)}</h3>' + (f'<time>{date}</time>' if date else '') + '</header>')
        if sub:
            # Without a title the line continues the entry above (a second client), so match its summary style.
            parts.append(f'<p class="sub">{inline(sub)}</p>' if title else f'<p>{inline(sub)}</p>')
        if entry.get('summary'):
            parts.append(f'<p>{inline(entry["summary"])}</p>')
        if entry.get('highlights'):
            parts.append('<ul>' + ''.join(f'<li>{inline(h)}</li>' for h in entry['highlights']) + '</ul>')
        return ''.join(parts) + '</article>'

    def section(self, key: str, entries: list) -> str:
        """The entry type is told by its fields, as in RenderCV; section keys differ between languages."""
        first = entries[0]
        if 'label' in first:
            items = '<dl>' + ''.join(f'<div><dt>{inline(k["label"])}</dt><dd>{inline(k["details"])}</dd></div>'
                                     for k in entries) + '</dl>'
        elif 'company' in first:
            items = ''.join(self.entry(e['company'], e, e['position']) for e in entries)
        elif 'institution' in first:
            items = ''.join(self.entry(e['institution'], e, self.ui['degree'].format(**e)) for e in entries)
        else:
            items = ''.join(self.entry(e['name'], e) for e in entries)
        return f'<section><h2>{html.escape(section_title(key))}</h2>{items}</section>'

    def render(self, pages: list['Page'], knows_about: list[str]) -> str:
        cv, ui = self.cv, self.ui
        s = cv['sections']
        profiles = [(n['network'], NETWORKS[n['network']].format(n['username'])) for n in cv['social_networks']]
        links = [f'<a href="mailto:{cv["email"]}">{cv["email"]}</a>',
                 f'<a href="{cv["website"]}">{cv["website"].split("//")[1].rstrip("/")}</a>',
                 *(f'<a href="{url}">{name}</a>' for name, url in profiles)]
        body = ''.join(self.section(key, entries) for key, entries in s.items())

        toggle = ''.join(
            f'<a aria-current="page" lang="{p.lang}">{p.lang.upper()}</a>' if p is self else
            f'<a href="{p.path}" hreflang="{p.lang}" lang="{p.lang}" title="{p.ui["name"]}">{p.lang.upper()}</a>'
            for p in pages)
        alternates = ''.join(f'<link rel="alternate" hreflang="{p.lang}" href="{SITE}{p.path}">' for p in pages)
        alternates += f'<link rel="alternate" hreflang="x-default" href="{SITE}/">'

        by_type = {next(iter(e[0])): e for e in s.values()}  # first field of the first entry → section
        person = {
            '@context': 'https://schema.org',
            '@type': 'Person',
            'name': cv['name'],
            'jobTitle': cv['headline'],
            'url': cv['website'],
            'email': f'mailto:{cv["email"]}',
            'homeLocation': {'@type': 'Place', 'name': cv['location']},
            'worksFor': {'@type': 'Organization', 'name': plain(by_type['company'][0]['company'])},
            'alumniOf': {'@type': 'CollegeOrUniversity', 'name': plain(by_type['institution'][0]['institution'])},
            'knowsAbout': knows_about,
            'sameAs': [url for _, url in profiles],
        }

        today = datetime.date.today()
        page = (ROOT / 'template.html').read_text()
        for key, value in {
            'lang': self.lang,
            'name': html.escape(cv['name']),
            'headline': html.escape(cv['headline']),
            'location': html.escape(cv['location']),
            'description': html.escape(ui['description'].format(**cv)),
            'canonical': f'{SITE}{self.path}',
            'alternates': alternates,
            'toggle_label': ui['languages'],
            'toggle': toggle,
            'links': ' · '.join(links),
            'pdf': f'/{self.pdf}',
            'download': ui['download'],
            'body': body,
            'updated': ui['updated'].format(month=ui['month_names'][today.month - 1], year=today.year),
            'jsonld': json.dumps(person, ensure_ascii=False).replace('</', '<\\/'),
        }.items():
            page = page.replace('{{' + key + '}}', value)
        return page


def load(source: Path) -> Page:
    lang = 'en' if source.name == 'cv.yaml' else source.name.split('.')[1]
    if lang not in UI:
        raise SystemExit(f'✗ {source.name}: add the "{lang}" interface texts to UI in build_html.py')
    data = yaml.safe_load(source.read_text())
    pdf = Path(data['settings']['render_command']['pdf_path']).name
    return Page(lang, source, data['cv'], pdf)


def main() -> None:
    pages = [load(ROOT / 'cv.yaml')] + [load(p) for p in sorted(ROOT.glob('cv.*.yaml'))]
    # Technologies are the same in every language: take them from the English skills, minus spoken languages.
    english = pages[0].cv['sections']['skills']
    knows_about = [x.strip() for k in english if k['label'] != 'Spoken' for x in k['details'].split(',')]
    for page in pages:
        out = DIST / page.path.strip('/') / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page.render(pages, knows_about))


if __name__ == '__main__':
    main()
