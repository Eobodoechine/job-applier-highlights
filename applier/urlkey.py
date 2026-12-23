"""One identity per job posting.

The same job shows up under many links: tracking tags, embedded forms, different hosts. Everything downstream
(duplicate checks, resume matching, history) compares these keys instead of raw links.
"""
import re
from urllib.parse import parse_qsl, unquote_plus, urlsplit

TRACKING_PARAMS = frozenset({'gclid', 'fbclid', 'mc_cid', 'mc_eid', 'ref', 'referrer', 'source', 'src', 'trk', 'trackingid',
                             'lever-source', 'lever-origin', 'gh_src', '_hsenc', '_hsmi', 'refid', 'si'})
TRACKING_PREFIXES = ('utm_', 'campaign')
_GENERIC_GH_HOSTS = {'boards', 'job-boards', 'boards-api', 'api', 'www', 'boards.eu', 'job-boards.eu', 'boards-api.eu', 'app'}


def is_tracking(name):
    n = unquote_plus(name or '').strip().lower()
    return n in TRACKING_PARAMS or n.startswith(TRACKING_PREFIXES)


def greenhouse_key(s):
    """Greenhouse serves one job from several hosts and as an embedded form. All of them reduce to company + job id."""
    host = (s.hostname or '').lower()
    q = {k.lower(): v for k, v in parse_qsl(s.query, keep_blank_values=True)}
    path = unquote_plus(s.path or '')
    if host == 'greenhouse.io' or host.endswith('.greenhouse.io'):
        m = re.search(r'/jobs/(\d+)', path)
        if m:
            before = [p for p in path[:m.start()].split('/') if p and p.lower() not in ('v1', 'boards', 'embed')]
            co = before[-1].lower() if before else ''
            if not co:
                sub = host[:-len('.greenhouse.io')] if host.endswith('.greenhouse.io') else ''
                co = '' if sub in _GENERIC_GH_HOSTS or sub.startswith(('boards', 'job-boards')) else sub
            return f'greenhouse|{co or "*"}|{m.group(1)}'
        if '/embed/job_app' in path and re.fullmatch(r'\d+', q.get('token', '')):
            return f'greenhouse|{(q.get("for") or "*").lower()}|{q["token"]}'
    if re.fullmatch(r'\d{5,}', q.get('gh_jid', '')):
        return f'greenhouse|*|{q["gh_jid"]}'
    return None


def aliases(k):
    """A company's own page knows only the job id, so a key with a company also answers to the one without."""
    if k.startswith('greenhouse|'):
        return {k, 'greenhouse|*|' + k.rsplit('|', 1)[1]}
    return {k}


def seen_in(keys, k):
    return any(a in keys for a in aliases(k))


def add_key(keys, k):
    keys.update(aliases(k))


def url_key(u):
    u = (u or '').strip()
    if not u:
        return ''
    s = urlsplit(u)
    if not s.scheme or not s.netloc:
        return u.split('#')[0].rstrip('/')
    pairs = sorted((unquote_plus(n), unquote_plus(v)) for n, _, v in (p.partition('=') for p in s.query.split('&') if p)
                   if not is_tracking(n))
    gh = greenhouse_key(s)
    if gh:
        return gh
    return f'{s.scheme.lower()}://{s.netloc.lower()}{s.path.rstrip("/")}' + ('?' + '&'.join(f'{n}={v}' for n, v in pairs) if pairs else '')
