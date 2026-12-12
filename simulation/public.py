"""Public demo mode (MATIVEO_PUBLIC=1), e.g. for a Hugging Face Space.

Local behaviour is unchanged when MATIVEO_PUBLIC is unset. Public mode:
- accepts same-origin browser requests from the public host instead of loopback only;
- offers only self-contained engines (no external executables, licences or operator files);
- runs one job at a time with a shorter timeout, a per-visitor rate limit and automatic cleanup;
- lists only each visitor's own jobs.
"""
import os, time, hashlib, shutil, threading
from fnmatch import fnmatch
from collections import deque
from urllib.parse import urlparse

PUBLIC = os.getenv('MATIVEO_PUBLIC', '0') == '1'
ENGINES = {x.strip() for x in os.getenv('MATIVEO_PUBLIC_ENGINES', 'rdkit,ase,pymatgen,chgnet,mace,numpy-md').split(',') if x.strip()}
TIMEOUT = int(os.getenv('MATIVEO_PUBLIC_TIMEOUT', '180'))
KEEP_RUNS = int(os.getenv('MATIVEO_PUBLIC_KEEP_RUNS', '25'))
RATE_JOBS = int(os.getenv('MATIVEO_PUBLIC_RATE_JOBS', '12'))
RATE_WINDOW = int(os.getenv('MATIVEO_PUBLIC_RATE_WINDOW', '600'))
MAX_THREADS = int(os.getenv('MATIVEO_PUBLIC_MAX_THREADS', '2'))
DISABLED = 'Not offered on the public demo. Run MATIVEO locally for this engine.'
_hits = {}
_lock = threading.Lock()


def allowed_hosts():
    extra = [h.strip() for h in os.getenv('MATIVEO_ALLOWED_HOSTS', '*.hf.space').split(',') if h.strip()]
    return ['localhost', '127.0.0.1', 'testserver'] + (extra if PUBLIC else [])


def client_id(request):
    """Best-effort visitor key (proxy IP + user agent). Not an authentication mechanism."""
    fwd = [x.strip() for x in request.headers.get('x-forwarded-for', '').split(',') if x.strip()]
    ip = fwd[0] if fwd else (request.client.host if request.client else 'unknown')
    return hashlib.sha256((ip + '|' + request.headers.get('user-agent', '')).encode()).hexdigest()[:16]


def same_origin(request):
    """Accept the page's own origin. Behind a proxy the Host header may differ, so the
    origin may also match X-Forwarded-Host or the public host allow-list. Cross-origin
    pages are still stopped by the browser: the required X-Mativeo-Local header triggers
    a CORS preflight that this server never approves."""
    origin = request.headers.get('origin')
    if not origin:
        return True
    o = urlparse(origin)
    if o.netloc in (request.headers.get('host', ''), request.headers.get('x-forwarded-host', '')):
        return True
    return PUBLIC and o.scheme == 'https' and any(fnmatch(o.hostname or '', p) for p in allowed_hosts()[3:])


def rate_ok(cid):
    now = time.time()
    with _lock:
        q = _hits.setdefault(cid, deque())
        while q and now - q[0] > RATE_WINDOW:
            q.popleft()
        if len(q) >= RATE_JOBS:
            return False
        q.append(now)
        return True


def prune(runs, jobs, active):
    """Keep the newest KEEP_RUNS finished run folders; never touch active jobs."""
    if not runs.is_dir():
        return
    busy = {k for k, j in jobs.items() if j['status'] in active}
    dirs = sorted((d for d in runs.iterdir() if d.is_dir() and d.name not in busy), key=lambda d: d.stat().st_mtime, reverse=True)
    for d in dirs[max(0, KEEP_RUNS - 1):]:
        shutil.rmtree(d, ignore_errors=True)
        jobs.pop(d.name, None)


def restrict(row):
    if PUBLIC and row['id'] not in ENGINES:
        row = dict(row, available=False, missing=[DISABLED])
    return row
