from applier import jobident, urlkey

JOB = 'https://boards.greenhouse.io/acme/jobs/1234567'


def test_one_job_has_one_key_under_every_link():
    same = [JOB, JOB + '?gh_src=abc&utm_source=board', 'https://job-boards.greenhouse.io/acme/jobs/1234567',
            'https://boards.greenhouse.io/embed/job_app?for=acme&token=1234567']
    assert {urlkey.url_key(u) for u in same} == {'greenhouse|acme|1234567'}


def test_the_employers_own_page_is_recognised_as_the_same_job():
    seen = set()
    urlkey.add_key(seen, urlkey.url_key(JOB))
    assert urlkey.seen_in(seen, urlkey.url_key('https://acme.example/careers?gh_jid=1234567'))
    assert not urlkey.seen_in(seen, urlkey.url_key('https://acme.example/careers?gh_jid=7654321'))


def test_tracking_tags_go_but_real_parameters_stay():
    assert urlkey.url_key('https://x.example/apply?id=7&utm_medium=mail') == 'https://x.example/apply?id=7'
    assert urlkey.url_key('https://x.example/apply?id=7') != urlkey.url_key('https://x.example/apply?id=8')


def test_yesterdays_resume_is_refused_for_todays_job():
    """The bug that started this: same job number, different company."""
    yesterday = {'n': 12, 'url_key': urlkey.url_key('https://jobs.example/other-company/55'), 'company': 'Other Company'}
    assert not jobident.ident(JOB, 'Acme', yesterday, 'Resume_Other_Company_12.pdf')


def test_the_right_resume_is_accepted_even_with_a_tracking_link():
    assert jobident.ident(JOB + '?utm_source=x', 'Acme', {'url_key': urlkey.url_key(JOB)})


def test_older_files_fall_back_to_company_then_file_name():
    assert jobident.ident(JOB, 'Acme, Inc.', {'company': 'ACME Inc'})
    assert jobident.ident(JOB, 'Acme', {}, 'Resume_Acme_12.pdf')
    assert not jobident.ident(JOB, 'Acme', {}, 'Resume_Globex_12.pdf')


def test_a_file_with_no_proof_is_refused():
    assert not jobident.ident(JOB, 'Acme', {})
    assert not jobident.ident(JOB, 'Acme', None, 'scan0001.pdf')
