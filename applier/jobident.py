"""Does this saved file belong to this job?

Job numbers restart every day and resumes used to be matched by number alone. One morning 9 of 12 queued applications
had another company's resume attached and nothing raised an error. Files now carry the job's address and this check
runs before a file is used.
"""
import re

from . import urlkey


def co_slug(s):
    return re.sub(r'[^a-z0-9]', '', str(s or '').lower())


def ident(url, company, entry, fname=''):
    entry = entry if isinstance(entry, dict) else {}
    saved_key = str(entry.get('url_key') or '')
    if saved_key:                                   # best proof: the exact job address
        return bool(url) and urlkey.url_key(url) == saved_key
    saved_company = str(entry.get('company') or '')
    if saved_company:                               # older files: the company has to match
        return co_slug(saved_company) == co_slug(company)
    cs = co_slug(company)
    if len(cs) >= 4 and fname and 'resume' in str(fname).lower():
        return cs in co_slug(fname)                 # oldest files: only the file name is left
    return False                                    # nothing to prove it with, so refuse
