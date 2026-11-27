"""Download the pinned MyoSuite reflex-controller tutorial files (Apache-2.0) that g1_reflex.py imports, check their
sha256 against g1_reflex.REFLEX_FILES and write a download record (URL, bytes, sha256). Standard library only.

Usage: python -I fetch_reflex_source.py <empty target dir> <record json>
"""
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

COMMIT = 'd914c4aa1eea568dd45bcc3d760a83dc9362c093'
BASE = f'https://raw.githubusercontent.com/MyoHub/myosuite/{COMMIT}/tutorials/'
FILES = {'files/2.4/reflex_ctr.py': 'ac23e5cda1d701ac6c4d9349dd88065c118403897cc926b8019344dd496ec792',
         'files/2.4/baseline_params.txt': 'c360bf3213daef0cb5141058efce8b8cdc132286c129cc85701615553e0c9512',
         'files/2.4/reflex_ctr_interface.py': '41cb40a36931c62d79aedba720f1d0da786f9dea0b408e3593af0b889fbe4894',
         '2.4_MyoReflex_Walk.ipynb': '85b72e40806f4cf7fda714dbe80b39b92edb50a7486d49adb1d4b4130daafe18'}


def main(target, record):
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    assert not any(target.iterdir()), 'target folder must be empty'
    rows = []
    for rel, want in FILES.items():
        url = BASE + rel
        with urllib.request.urlopen(url, timeout=60) as r:
            body = r.read()
            status = r.status
        got = hashlib.sha256(body).hexdigest()
        assert got == want, (url, got)
        (target / Path(rel).name).write_bytes(body)
        rows.append({'url': url, 'http_status': status, 'bytes': len(body), 'sha256': got})
        time.sleep(1.0)
    Path(record).write_text(json.dumps({'source': 'MyoHub/myosuite tutorials at commit ' + COMMIT,
                                        'licence': 'Apache-2.0 (MyoSuite repository licence)', 'files': rows}, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
