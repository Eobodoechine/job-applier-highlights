"""Fill a form, prove every value landed, and only then submit.

A small, readable version of the private form lane. Rules it keeps:
  1. Every value is read back from the page and compared with what was wanted.
  2. A required question with no answer on file stops the attempt. Nothing is guessed.
  3. "Submitted" needs a visible confirmation on the page. A click is not proof.
"""
from dataclasses import dataclass, field

from . import confirm_page

_CONTROLS = """() => [...document.querySelectorAll('form input, form select, form textarea')]
  .filter(e => e.type !== 'hidden' && e.id)
  .map(e => ({id: e.id, kind: e.tagName === 'SELECT' ? 'select' : e.type, required: e.required,
              label: (e.labels && e.labels[0] ? e.labels[0].innerText : '').replace(/[*]/g, '').trim()}))"""


@dataclass
class Result:
    outcome: str = 'not_started'
    detail: str = ''
    verified: list = field(default_factory=list)
    clicked_submit: bool = False


def _put(page, control, want):
    box = page.locator(f'[id="{control["id"]}"]')
    if control['kind'] == 'file':
        box.set_input_files(want)
        return want.replace('\\', '/').rsplit('/', 1)[-1], box.evaluate('e => e.files.length ? e.files[0].name : ""')
    if control['kind'] == 'select':
        box.select_option(label=want)
        return want, box.evaluate('e => e.options[e.selectedIndex].text')
    box.fill(want)
    return want, box.input_value()


def apply(page, answers, log=print):
    r = Result()
    controls = page.evaluate(_CONTROLS)
    log(f'{len(controls)} questions on the page')
    missing = [c['label'] for c in controls if c['required'] and not answers.get(c['label'])]
    for c in controls:
        value = answers.get(c['label'])
        if not value:
            continue
        want, got = _put(page, c, value)
        if want != got:
            r.outcome, r.detail = 'blocked: value did not land', f'{c["label"]}: want {want!r}, got {got!r}'
            log(f'STOP {r.detail}')
            return r
        r.verified.append(c['label'])
        log(f'OK   {c["label"]}: want {want!r}, got {got!r}')
    if missing:
        r.outcome, r.detail = 'paused: needs a person', '; '.join(missing)
        log(f'STOP no answer on file for: {r.detail}. Submit was not pressed.')
        return r
    r.clicked_submit = True
    page.locator('form button[type=submit]').click()
    page.wait_for_load_state()
    said = confirm_page.says_submitted(page.content())
    r.outcome, r.detail = ('submitted', said) if said else ('unconfirmed', 'clicked Submit, but the page never confirmed it')
    log(f'{r.outcome.upper()}: {r.detail}')
    return r
