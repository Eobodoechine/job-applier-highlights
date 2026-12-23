import pytest
from playwright.sync_api import sync_playwright

from applier.form_filler import apply
from demo import practice_site


@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def attempt(browser, tmp_path):
    server, base = practice_site.start()
    resume = tmp_path / 'Alex_Rivera_Resume.pdf'
    resume.write_bytes(b'%PDF-1.4')
    answers = {'Full name': 'Alex Rivera', 'Email': 'alex.rivera@example.com',
               'Are you authorized to work in the United States?': 'Yes', 'Resume': str(resume)}

    def run(path):
        page = browser.new_page()
        page.goto(base + path)
        result = apply(page, answers, log=lambda s: None)
        page.close()
        return result, server.posts
    yield run
    server.shutdown()


def test_good_form_is_verified_sent_once_and_confirmed(attempt):
    r, posts = attempt('/clean')
    assert r.outcome == 'submitted' and 'Thank you for applying' in r.detail
    assert len(r.verified) == 4 and posts == ['/sent']


def test_question_with_no_true_answer_stops_before_submit(attempt):
    r, posts = attempt('/trick')
    assert r.outcome == 'paused: needs a person' and 'badge number' in r.detail
    assert not r.clicked_submit and posts == []


def test_value_the_page_changed_is_caught_before_submit(attempt):
    r, posts = attempt('/changes-answers')
    assert r.outcome == 'blocked: value did not land' and 'someone.else@example.com' in r.detail
    assert posts == []


def test_hidden_thank_you_on_a_failed_page_is_not_success(attempt):
    r, posts = attempt('/silent')
    assert r.outcome == 'unconfirmed' and posts == ['/silent-failure']
