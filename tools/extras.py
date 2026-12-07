"""Standalone pages under extras/: each folder is one page, described by its extra.json.

extras/<id>/extra.json:
    {"title": {"zh", "en"}, "summary": {"zh", "en"}, "author": "<GitHub handle>",
     "case": "<case id, optional>", "entry": "index.html"}

The folder is published as it is next to the main page (extras/<id>/...), so it must work
offline: no scripts, stylesheets, images or fonts loaded from another site. Ordinary links
(<a href="https://...">) are allowed. The main page links to every page from the atlas
overview, and from the case named in "case".
"""
import json
import re
from pathlib import Path

KEYS = {'title', 'summary', 'author', 'case', 'entry'}
FOLDER_ID = re.compile(r'^[a-z0-9][a-z0-9-]*$')
MAX_BYTES = 20 * 1024 * 1024
# Resources fetched from another site; anchors (<a href>) are plain links and are not matched.
REMOTE = [
    (re.compile(r'<(?:script|img|iframe|source|video|audio|embed)\b[^>]*\bsrc\s*=\s*["\']?\s*(?:https?:)?//', re.I),
     'loads a script, image or frame from another site'),
    (re.compile(r'<link\b[^>]*\bhref\s*=\s*["\']?\s*(?:https?:)?//', re.I), 'loads a stylesheet or font from another site'),
    (re.compile(r'url\(\s*["\']?\s*(?:https?:)?//', re.I), 'loads a file from another site in CSS'),
    (re.compile(r'@import\s+["\'](?:https?:)?//', re.I), 'imports a stylesheet from another site'),
    (re.compile(r'\bimport\b[^;\n]*\bfrom\s*["\'](?:https?:)?//', re.I), 'imports a module from another site'),
    (re.compile(r'\b(?:fetch|importScripts)\s*\(\s*["\'](?:https?:)?//', re.I), 'fetches from another site'),
]
TEXT_SUFFIXES = {'.html', '.htm', '.css', '.js', '.mjs', '.svg'}


def validate(root, case_ids, report, check_text):
    """Check every folder under root (the extras/ directory); return the list for the web page."""
    if not root.is_dir():
        return []
    out = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith('.')):
        where = f'extras/{folder.name}'
        if not FOLDER_ID.match(folder.name):
            report.error(where, 'folder name must be lowercase letters, digits and hyphens')
            continue
        meta_path = folder / 'extra.json'
        if not meta_path.is_file():
            report.error(where, 'missing extra.json')
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding='utf-8'))
        except (ValueError, UnicodeDecodeError) as exc:
            report.error(f'{where}/extra.json', f'not valid JSON: {exc}')
            continue
        if not isinstance(meta, dict):
            report.error(f'{where}/extra.json', 'expected an object')
            continue
        for key in meta:
            if key not in KEYS:
                report.error(f'{where}/extra.json', f'unknown key "{key}"')
        check_text(meta.get('title'), f'{where}/extra.json title', report)
        check_text(meta.get('summary'), f'{where}/extra.json summary', report)
        author = meta.get('author')
        if not isinstance(author, str) or not author.strip():
            report.error(f'{where}/extra.json', '"author" must be the GitHub handle of whoever made the page')
        case = meta.get('case')
        if case is not None and case not in case_ids:
            report.error(f'{where}/extra.json', f'case "{case}" does not exist in cases.json')
        entry = meta.get('entry', 'index.html')
        entry_path = (folder / entry).resolve() if isinstance(entry, str) else None
        if (not entry_path or folder.resolve() not in entry_path.parents or not entry_path.is_file()
                or entry_path.suffix.lower() not in ('.html', '.htm')):
            report.error(f'{where}/extra.json', f'"entry" must name an HTML file inside the folder (got {entry!r})')
            continue
        total = 0
        for path in sorted(folder.rglob('*')):
            if not path.is_file():
                continue
            total += path.stat().st_size
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            rel = path.relative_to(folder)
            for pattern, why in REMOTE:
                hit = pattern.search(text)
                if hit:
                    line = text.count('\n', 0, hit.start()) + 1
                    report.error(f'{where}/{rel}:{line}', f'{why}; the page must work offline (copy the file into the folder)')
        if total > MAX_BYTES:
            report.error(where, f'folder is {total // (1024 * 1024)} MB; keep it under {MAX_BYTES // (1024 * 1024)} MB')
        out.append({'id': folder.name, 'title': meta.get('title'), 'summary': meta.get('summary'),
                    'author': author, 'case': case, 'href': f'extras/{folder.name}/{entry}'})
    return out
