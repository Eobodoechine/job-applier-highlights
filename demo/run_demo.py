"""python demo/run_demo.py [--show]   Four practice forms: one good, three that try to fool the tool."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from playwright.sync_api import sync_playwright

from applier.form_filler import apply
from demo import practice_site

CASES = {
    '/clean': 'A normal form',
    '/trick': 'A required question with no true answer',
    '/changes-answers': 'A page that changes what was typed',
    '/silent': 'A site that fails but hides a thank-you message in the page',
}


def main():
    resume = os.path.join(tempfile.mkdtemp(), 'Alex_Rivera_Resume.pdf')
    with open(resume, 'wb') as f:
        f.write(b'%PDF-1.4 practice file')
    answers = {'Full name': 'Alex Rivera', 'Email': 'alex.rivera@example.com',
               'Are you authorized to work in the United States?': 'Yes', 'Resume': resume}
    server, base = practice_site.start()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless='--show' not in sys.argv, slow_mo=400 if '--show' in sys.argv else 0)
        page = browser.new_page()
        for path, title in CASES.items():
            print(f'\n== {title}')
            page.goto(base + path)
            apply(page, answers, log=lambda s: print('  ', s))
        browser.close()
    server.shutdown()


if __name__ == '__main__':
    main()
