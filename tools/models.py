#!/usr/bin/env python3
"""Download and cache metabolic models (stoichiometry, names, formulas).

Usage:
    python3 tools/models.py recon1        human (the model behind the central map)
    python3 tools/models.py iRC1080       any model id from http://bigg.ucsd.edu/models
                                          (iRC1080 = Chlamydomonas, has the chloroplast;
                                           e_coli_core / iJO1366 = E. coli, has the glyoxylate cycle)

Models are saved under .cache/models/ (not tracked by Git). tools/new_map.py
calls this automatically when a spec names a model that is not cached yet.
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / '.cache' / 'models'
# The central map was built with the RECON1 file published with Escher; other ids come from BiGG.
KNOWN = {'recon1': 'https://escher.github.io/1-0-0/6/models/Homo%20sapiens/RECON1.json'}
BIGG = 'http://bigg.ucsd.edu/static/models/{name}.json'


def model_path(name, fetch=True):
    """Return the cached file for a model id, downloading it first if needed."""
    path = CACHE / f'{name}.json'
    if path.exists() or not fetch:
        return path
    url = KNOWN.get(name.lower(), BIGG.format(name=name))
    print(f'downloading model {name} from {url}')
    request = urllib.request.Request(url, headers={'User-Agent': 'metabolic-network-tools'})
    with urllib.request.urlopen(request, timeout=120) as response:
        payload = response.read()
    model = json.loads(payload)
    if 'reactions' not in model or 'metabolites' not in model:
        sys.exit(f'{url} is not a model file')
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


def main():
    if len(sys.argv) != 2 or sys.argv[1].startswith('-'):
        sys.exit(__doc__)
    path = model_path(sys.argv[1])
    model = json.loads(path.read_text(encoding='utf-8'))
    print(f'{path.relative_to(ROOT)}: {len(model["reactions"])} reactions, {len(model["metabolites"])} metabolites')


if __name__ == '__main__':
    main()
