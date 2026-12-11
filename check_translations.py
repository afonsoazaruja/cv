#!/usr/bin/env -S uv run --quiet --no-project --with pyyaml python
"""Keep the translated CVs (cv.<lang>.yaml) in step with the main one, cv.yaml.

Two checks, run by build.sh and the pre-commit hook:

1. Structure: every translation has the same sections in the same order, the same
   entries, the same fields and the same number of bullets as cv.yaml, and the same
   language-neutral values (dates, links, contact details, design). Only text differs.
2. Freshness: each translation starts with a stamp holding the SHA-256 of the cv.yaml
   it was last checked against. Any edit to cv.yaml makes the stamp stale, so the build
   stops until the translations are brought up to date.

After updating the translations, run `./check_translations.py --accept` to record the
current cv.yaml in their stamps. To see what changed in cv.yaml since a translation
was last committed: git diff $(git log -1 --format=%h -- cv.pt.yaml) -- cv.yaml
"""
import hashlib
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parent
MAIN = ROOT / 'cv.yaml'
STAMP = re.compile(r'^# translated-from: cv\.yaml sha256 (\S+)\n')
LINK = re.compile(r'\]\(([^)\s]+)\)')
NEUTRAL_KEYS = {'date', 'start_date', 'end_date'}  # values that must match exactly
SAME_AS_MAIN = ('name', 'email', 'website', 'social_networks')  # top-level cv fields


def translations() -> list[Path]:
    return sorted(ROOT.glob('cv.*.yaml'))


def digest() -> str:
    return hashlib.sha256(MAIN.read_bytes()).hexdigest()


def compare(main, other, path: str, problems: list[str]) -> None:
    """Walk both trees together; sections are matched by position, since their keys are translated."""
    if isinstance(main, dict) and isinstance(other, dict):
        if path.endswith('sections'):
            if len(main) != len(other):
                problems.append(f'{path}: {len(main)} sections in cv.yaml, {len(other)} here')
            for (key, value), (other_key, other_value) in zip(main.items(), other.items()):
                compare(value, other_value, f'{path}.{key} (here: {other_key})', problems)
            return
        if main.keys() != other.keys():
            problems.append(f'{path}: fields {sorted(main)} in cv.yaml, {sorted(other)} here')
        for key in main.keys() & other.keys():
            if key in NEUTRAL_KEYS and main[key] != other[key]:
                problems.append(f'{path}.{key}: {main[key]!r} in cv.yaml, {other[key]!r} here')
            else:
                compare(main[key], other[key], f'{path}.{key}', problems)
    elif isinstance(main, list) and isinstance(other, list):
        if len(main) != len(other):
            problems.append(f'{path}: {len(main)} items in cv.yaml, {len(other)} here')
        for i, (a, b) in enumerate(zip(main, other)):
            compare(a, b, f'{path}[{i}]', problems)
    elif isinstance(main, str) and isinstance(other, str):
        if LINK.findall(main) != LINK.findall(other):
            problems.append(f'{path}: links {LINK.findall(main)} in cv.yaml, {LINK.findall(other)} here')
    elif type(main) is not type(other):
        problems.append(f'{path}: {type(main).__name__} in cv.yaml, {type(other).__name__} here')


def check(path: Path, current: str) -> list[str]:
    text = path.read_text()
    main, other = yaml.safe_load(MAIN.read_text()), yaml.safe_load(text)
    problems = []
    stamp = STAMP.match(text)
    if not stamp:
        problems.append('missing first line "# translated-from: cv.yaml sha256 <hash>"')
    elif stamp.group(1) != current:
        problems.append('cv.yaml changed since this translation was last updated')
    for key in SAME_AS_MAIN:
        if main['cv'].get(key) != other['cv'].get(key):
            problems.append(f'cv.{key} differs from cv.yaml (it should be the same in every language)')
    if main.get('design') != other.get('design'):
        problems.append('design differs from cv.yaml (it should be the same in every language)')
    compare(main['cv']['sections'], other['cv']['sections'], 'cv.sections', problems)
    return problems


def accept(path: Path, current: str) -> None:
    text = path.read_text()
    line = f'# translated-from: cv.yaml sha256 {current}\n'
    path.write_text(STAMP.sub(line, text, count=1) if STAMP.match(text) else line + text)


def main() -> int:
    current = digest()
    if '--accept' in sys.argv[1:]:
        for path in translations():
            accept(path, current)
            print(f'✓ {path.name}: stamped with the current cv.yaml')
    failed = False
    for path in translations():
        problems = check(path, current)
        failed |= bool(problems)
        for problem in problems:
            print(f'✗ {path.name}: {problem}', file=sys.stderr)
    if failed:
        print('\nBring the translations up to date with cv.yaml, then run ./check_translations.py --accept.\n'
              'What changed in cv.yaml since a translation was last committed:\n'
              '  git diff $(git log -1 --format=%h -- cv.pt.yaml) -- cv.yaml', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
