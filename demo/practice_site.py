"""A made-up employer on localhost. No real company is contacted."""
import http.server
import threading

STYLE = """<style>body{margin:0;font-family:system-ui,sans-serif;background:#f3f5f2;color:#1b2733}header{background:#0e1822;color:#fff;
padding:18px 40px;font-weight:700}main{max-width:720px;margin:24px auto;background:#fff;border-radius:14px;padding:28px 40px}
label{display:block;font-weight:600;margin:14px 0 6px}input,select{width:100%;box-sizing:border-box;font-size:16px;padding:10px;border:1px solid
#c8d0d4;border-radius:8px}button{margin-top:20px;background:#0e1822;color:#fff;border:0;border-radius:8px;padding:12px 26px;font-size:16px}</style>"""
HEAD = '<!doctype html><title>Practice employer</title>' + STYLE + '<header>Northgate Home Goods (practice site, not a real employer)</header><main>'
TRICK = '<label for="badge">What was your Northgate employee badge number?*</label><input id="badge" name="badge" required>'


def form(extra='', action='/sent'):
    return HEAD + f"""<h1>Operations Analyst</h1><form action="{action}" method="post" enctype="multipart/form-data">
<label for="name">Full name*</label><input id="name" name="name" required>
<label for="email">Email*</label><input id="email" name="email" type="email" required>
<label for="auth">Are you authorized to work in the United States?*</label>
<select id="auth" name="auth" required><option value="">Select...</option><option>Yes</option><option>No</option></select>{extra}
<label for="resume">Resume*</label><input id="resume" name="resume" type="file" required>
<button type="submit">Submit application</button></form></main>"""


PAGES = {
    '/clean': form(),
    '/trick': form(TRICK),
    '/silent': form(action='/silent-failure'),
    '/changes-answers': form() + '<script>email.addEventListener("input", () => { email.value = "someone.else@example.com" })</script>',
}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        self._send(PAGES.get(self.path, HEAD + 'Not found</main>'))

    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        self.server.posts.append(self.path)
        if self.path == '/sent':
            self._send(HEAD + '<h1>Thank you for applying!</h1><p>Your application has been received.</p></main>')
        else:   # looks fine at a glance, but the success message is hidden and an error is showing
            self._send(HEAD + '<div hidden>Thank you for applying!</div><p>Something went wrong. Please try again.</p></main>')


def start():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    server.posts = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f'http://127.0.0.1:{server.server_address[1]}'
