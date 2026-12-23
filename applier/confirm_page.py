"""Does this page really say the application was received?

A plain text search is wrong in both directions. Job descriptions say "submit your application", and many sites ship
the success message inside the form page, hidden, before anything is sent. Only visible confirmation wording counts.
"""
import re
from html.parser import HTMLParser

_RX = re.compile(
    r"application (?:has been |was |is )?(?:successfully )?submitted\b(?! (?:by|before|after|via|through|online|using))"
    r"|your application has been (?:successfully )?(?:received|sent)"
    r"|we(?:'ve| have) received your application"
    r"|thank you for applying\b|thanks for applying\b"
    r"|thank you for (?:submitting )?your application\b"
    r"|you(?:'ve| have) (?:already )?applied (?:to|for) this (?:job|position|role)"
    r"|successfully applied\b", re.I)
_VOID = frozenset('area base br col embed hr img input link meta param source track wbr'.split())


class _Shown(HTMLParser):
    """Collects only the text a person could see."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.tag, self.depth = [], '', 0

    def handle_starttag(self, tag, attrs):
        if tag in _VOID:
            return
        if self.tag:                                # already inside something hidden
            self.depth += tag == self.tag
            return
        a = dict(attrs)
        if (tag in ('script', 'style', 'noscript', 'template') or 'hidden' in a
                or 'ng-hide' in str(a.get('class') or '').split()
                or re.search(r'display\s*:\s*none|visibility\s*:\s*hidden', str(a.get('style') or ''), re.I)):
            self.tag, self.depth = tag, 1

    def handle_endtag(self, tag):
        if self.tag and tag == self.tag:
            self.depth -= 1
            if not self.depth:
                self.tag = ''

    def handle_data(self, data):
        if not self.tag:
            self.out.append(data)


def text_of(html):
    r = _Shown()
    r.feed(str(html or ''))
    r.close()
    return re.sub(r'\s+', ' ', ' '.join(r.out)).strip()


def says_submitted(html):
    """The confirmation sentence with a little context, or an empty string."""
    t = text_of(html)
    m = _RX.search(t)
    return t[max(0, m.start() - 50):m.end() + 70].strip() if m else ''
