# PROJECTS helper (Claude, 12/21): build the Kinmere key-runs DATA record on Zenodo as a DRAFT (never publishes).
# Token: env ZENODO_TOKEN or ZENODO_ACCESS_TOKEN (e.g. op run --environment <id> -- python ...; process first, then the Windows User variable); scopes deposit:write + deposit:actions.
# The token goes only into the Authorization header; it is never printed, logged or saved.
# Each run folder is packed into one plain tar in a temp folder, uploaded, checked by MD5, then deleted, so at most one
# archive (about 2.2 GB) is on disk at a time. Re-running resumes: files already in the draft with the same MD5 are skipped.
# Usage (repo root): python -B PROJECTS/zenodo-data-upload.py [--dry-run]
import hashlib, json, os, sys, tarfile, tempfile, urllib.error, urllib.request

API = 'https://zenodo.org/api'
SOFTWARE_CONCEPT_DOI = '10.5281/zenodo.25490665'
FOLDERS = ['runs/f5-s1', 'runs/f5-s7', 'runs/f5-s8', 'runs/f5-s9', 'runs/bv2-v2', 'runs/bv2-smoke',
           'runs/bp-detect', 'runs/bp-detect-2m', 'saves/c_s1_h96_s1', 'saves/c_s1_h96_s2', 'saves/c_s1_h96_s3']
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zenodo-data-draft.json')  # draft id only, no secrets
README = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zenodo-data-README.md')

def token():
    t = os.environ.get('ZENODO_TOKEN') or os.environ.get('ZENODO_ACCESS_TOKEN')  # the latter via op run
    if not t and os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as k:
                t = winreg.QueryValueEx(k, 'ZENODO_TOKEN')[0]
        except OSError:
            t = None
    if not t:
        sys.exit('STOP: ZENODO_TOKEN is not set (process or User scope).')
    return t

def call(method, url, body=None, data=None, ctype='application/json'):
    req = urllib.request.Request(url, method=method, data=data if data is not None else
                                 (json.dumps(body).encode() if body is not None else None))
    req.add_header('Authorization', 'Bearer ' + token())
    if data is not None or body is not None:
        req.add_header('Content-Type', ctype)
    with urllib.request.urlopen(req, timeout=3600) as r:
        txt = r.read()
    return json.loads(txt) if txt else {}

class FileBody:
    """Stream a file to urllib without loading it into memory."""
    def __init__(self, path): self.f = open(path, 'rb'); self.n = os.path.getsize(path)
    def __len__(self): return self.n
    def read(self, k=-1): return self.f.read(k if k and k > 0 else 8 << 20)

def put_file(bucket, name, path, tries=10):
    import time
    for i in range(1, tries + 1):
        body = FileBody(path)
        try:
            req = urllib.request.Request(f'{bucket}/{name}', method='PUT', data=body)
            req.add_header('Authorization', 'Bearer ' + token())
            req.add_header('Content-Type', 'application/octet-stream')
            req.add_header('Content-Length', str(os.path.getsize(path)))
            with urllib.request.urlopen(req, timeout=7200) as r:
                return json.loads(r.read())
        except (OSError, urllib.error.URLError) as e:  # connection resets on long uploads: retry the whole file
            print(f'RETRY {name} try {i}/{tries}: {type(e).__name__}', flush=True)
            if i == tries: raise
            time.sleep(60 * i)
        finally:
            body.f.close()

def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(8 << 20), b''): h.update(b)
    return h.hexdigest()

METADATA = {'metadata': {
    'title': 'Kinmere key runs: study data for the Kinmere artificial-life sim (v0.3.5)',
    'upload_type': 'dataset',
    'description': open(README, encoding='utf-8').read().replace('\n', '<br>\n') if os.path.isfile(README) else '',
    'creators': [{'name': 'Jay the Eternal', 'orcid': '0009-0005-4566-6337'}],
    'contributors': [{'name': 'Claude (Anthropic)', 'type': 'Other'},
                     {'name': 'Team Sylas (local open-weight models in Unsloth Studio)', 'type': 'Other'},
                     {'name': 'Gemini (Google, via Antigravity)', 'type': 'Other'}],
    'license': 'cc-by-4.0',
    'keywords': ['artificial life', 'evolution', 'neuroevolution', 'GPU simulation', 'simulation data'],
    'related_identifiers': [{'identifier': SOFTWARE_CONCEPT_DOI, 'relation': 'isSupplementTo', 'scheme': 'doi',
                             'resource_type': 'software'}],
}}

def main():
    dry = '--dry-run' in sys.argv
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(root)
    missing = [d for d in FOLDERS if not os.path.isdir(d)]
    if missing: sys.exit(f'STOP: missing folders {missing}')
    if dry:
        tot = sum(os.path.getsize(os.path.join(p, f)) for d in FOLDERS for p, _, fs in os.walk(d) for f in fs)
        print(f'DRY RUN: {len(FOLDERS)} archives + README.md, {tot / 2**30:.2f} GiB'); return
    dep = None
    if os.path.isfile(STATE):
        dep = call('GET', f"{API}/deposit/depositions/{json.load(open(STATE))['id']}")
    if dep and dep.get('submitted'):  # already published: continue in a NEW VERSION draft (files + metadata carry over)
        r = call('POST', f"{API}/deposit/depositions/{dep['id']}/actions/newversion")
        dep = call('GET', r['links']['latest_draft'])
        json.dump({'id': dep['id'], 'newversion': True}, open(STATE, 'w'))
    if not dep:
        dep = call('POST', f'{API}/deposit/depositions', body={})
        json.dump({'id': dep['id']}, open(STATE, 'w'))
    if not json.load(open(STATE)).get('newversion'):  # a new version keeps the metadata edited on the website
        call('PUT', f"{API}/deposit/depositions/{dep['id']}", body=METADATA)
    bucket = dep['links']['bucket']
    have = {f['filename']: f['checksum'] for f in call('GET', f"{API}/deposit/depositions/{dep['id']}/files")}
    if have.get('README.md', '').split(':')[-1] != md5(README):
        put_file(bucket, 'README.md', README)
    print('OK README.md')
    sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpu"))
    import kin_tmp; kin_tmp.use()
    tmp = tempfile.mkdtemp(prefix='kinmere-data-')
    try:
        for d in FOLDERS:
            name = d.replace('/', '-') + '.tar'
            path = os.path.join(tmp, name)
            with tarfile.open(path, 'w') as tf:
                tf.add(d, arcname=d)
            m = md5(path)
            if have.get(name, '').split(':')[-1] == m:
                print('SKIP', name, '(already uploaded)'); os.remove(path); continue
            r = put_file(bucket, name, path)
            ok = r.get('checksum', '').endswith(m)
            print('OK' if ok else 'CHECKSUM MISMATCH', name, f'{os.path.getsize(path) / 2**30:.2f} GiB')
            os.remove(path)
            if not ok: sys.exit(1)
    finally:
        for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    print('DRAFT READY (not published):', dep['links']['html'])

if __name__ == '__main__':
    main()
