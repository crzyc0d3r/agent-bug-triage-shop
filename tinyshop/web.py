"""Read-only local HTML and JSON dashboard, without provider or Slack calls."""

import json
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from .orders import page_orders, regression_report


def render_page(data: dict) -> str:
    rows = "".join(
        f"<tr><td>#{item['id']}</td><td>{escape(item['customer'])}</td>"
        f"<td>{escape(item['status'])}</td><td>{escape(item['total'])}</td></tr>"
        for item in data["items"]
    )
    links = " ".join(
        f'<a {"aria-current=page" if p == data["page"] else ""} '
        f'href="/?{urlencode({"page": p, "per_page": data["per_page"]})}">{p}</a>'
        for p in range(1, data["pages"] + 1)
    )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tinyshop orders</title><style>
body{{font:16px system-ui;background:#f4f6fa;color:#182335;max-width:950px;margin:3rem auto;padding:0 1rem}}
header,panel{{display:block;background:white;padding:1.5rem;border-radius:14px;margin-bottom:1rem}}
h1{{margin:.2rem 0}}small{{color:#52617b}}table{{width:100%;border-collapse:collapse;background:white}}
td,th{{text-align:left;padding:1rem;border-bottom:1px solid #dce2ed}}nav{{margin:1.5rem 0}}a{{color:#235ac4}}
nav a{{padding:.6rem 1rem;border:1px solid #9baac0;border-radius:5px;margin-right:.4rem}}
a[aria-current]{{background:#235ac4;color:white}}code{{font-size:.9rem}}
</style><header><small>AGENT BUG TRIAGE SHOP · SYNTHETIC DATA</small>
<h1>Orders dashboard</h1><p>37 orders, one complete sequence. Page boundaries never overlap.</p>
<a href="/workflow">Two-agent workflow</a> · <a href="/api/orders">JSON API</a></header>
<main><p>Page {data['page']} of {data['pages']} · {data['per_page']} orders per page · {data['total']} total</p>
<table><caption>Orders on page {data['page']}</caption><thead><tr><th>Order</th><th>Customer</th><th>Status</th><th>Total</th></tr></thead>
<tbody>{rows}</tbody></table><nav aria-label="Order pages">{links}</nav>
<panel><strong>Boundary regression</strong><p>At 15 orders per page: page 1 ends with #1015; page 2 begins with #1016.</p>
<a href="/api/regression">See the executable regression audit</a></panel></main></html>"""


WORKFLOW = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Bug triage workflow</title>
<style>body{font:18px system-ui;max-width:800px;margin:3rem auto;padding:1rem;line-height:1.6}li{margin:1rem 0}code{background:#eef2f8;padding:.2rem}</style>
<a href="/">← Orders</a><h1>One thread, two separate workspaces</h1>
<p>This is a workflow guide, not a recording of real agent execution.</p>
<ol><li>A teammate reports the duplicate #1015 boundary in one private room thread.</li>
<li><strong>claude-fixer</strong> reproduces it in its checkout, adds a regression test, fixes a branch and runs the suite.</li>
<li>The fixer hands the branch SHA and test output to <strong>codex-reviewer</strong> in that same thread.</li>
<li>The reviewer fetches that branch in a separate checkout, reviews the diff and runs tests. It reports findings without editing.</li>
<li>The human reviews the local preview and authorizes any release.</li></ol>
<p><code>switch-room.template.yaml</code> provisions the two roles and private room when manually imported into a compatible Switch instance. It contains no kickoff message.</p>
<p>The reviewer's no-edit instruction is a convention, not a sandbox. No Slack connection, provider login or agent invocation occurs in this app.</p>
<p><a href="https://github.com/sandbox-quantum/switch">Upstream Switch</a></p></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlsplit(self.path)
        try:
            if parsed.path in ("/", "/api/orders"):
                query = parse_qs(parsed.query, keep_blank_values=True)
                if set(query) - {"page", "per_page"} or any(len(v) != 1 for v in query.values()):
                    raise ValueError("use one page and one per_page parameter")
                page = int(query.get("page", ["1"])[0])
                per_page = int(query.get("per_page", ["15"])[0])
                data = page_orders(page, per_page)
                body = render_page(data) if parsed.path == "/" else json.dumps(data)
                kind = "text/html" if parsed.path == "/" else "application/json"
            elif parsed.path == "/workflow":
                body, kind = WORKFLOW, "text/html"
            elif parsed.path == "/api/regression":
                body, kind = json.dumps(regression_report()), "application/json"
            elif parsed.path == "/favicon.ico":
                return self.send_body(204, "", "image/x-icon")
            else:
                return self.send_body(404, '{"error":"not found"}', "application/json")
            self.send_body(200, body, kind)
        except ValueError as exc:
            self.send_body(400, json.dumps({"error": str(exc)}), "application/json")

    def send_body(self, status, body, kind):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)


def serve(port=8886):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Tinyshop: http://127.0.0.1:{server.server_port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
