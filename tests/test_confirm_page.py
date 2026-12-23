import pytest

from applier.confirm_page import says_submitted

REAL = ['<h3>Application submitted!</h3><a>Return to the main page</a>',
        '<p>Thank you! We have received your application. We will be in touch.</p>',
        '<h1>Thank you for applying</h1>',
        '<div data-state="active"><p>Your application has been successfully submitted!</p></div>']
NOT_REAL = ['<p>Submit your application below. Applications submitted after Friday are not reviewed.</p><button>Submit application</button>',
            '<p>The application is submitted through our portal.</p>',
            '<script>var m = "Thank you for applying";</script><form>Name</form>',
            '<div class="box ng-hide"><h1>Application Submitted</h1></div><label>Name</label>',
            '<div hidden><p>We have received your application.</p></div>',
            '<code style="display:none;">{"msg": "Thank You For Applying!"}</code>',
            '<div hidden><div>inner</div><p>Thank you for applying</p></div><p>Form</p>', '', None]


@pytest.mark.parametrize('html', REAL)
def test_confirmations_are_seen(html):
    assert says_submitted(html)


@pytest.mark.parametrize('html', NOT_REAL)
def test_forms_job_ads_and_hidden_messages_do_not_count(html):
    assert says_submitted(html) == ''
