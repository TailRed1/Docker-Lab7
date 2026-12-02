import html
import http.server
import os
import socket

VERSION = os.getenv("APP_VERSION", "1.0")
STUDENT_NAME = os.getenv("STUDENT_NAME", "Вкажіть ПІБ")
STUDENT_GROUP = os.getenv("STUDENT_GROUP", "Вкажіть групу")
NODE_NAME = os.getenv("NODE_NAME", socket.gethostname())
PORT = int(os.getenv("PORT", "8080"))
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
HOSTNAME = socket.gethostname()


def incr_hits() -> str:
    try:
        with socket.create_connection((REDIS_HOST, REDIS_PORT), timeout=1.5) as sock:
            sock.sendall(b"*2\r\n$4\r\nINCR\r\n$4\r\nhits\r\n")
            reply = sock.recv(64).decode("utf-8", errors="replace").strip()
            return reply[1:] if reply.startswith(":") else reply
    except OSError:
        return "unavailable"


def render_html(hits: str) -> bytes:
    accent = "#FF6B35" if VERSION != "1.0" else "#2EC4B6"
    ver = html.escape(VERSION)
    student = html.escape(STUDENT_NAME)
    group = html.escape(STUDENT_GROUP)
    node = html.escape(NODE_NAME)
    container = html.escape(HOSTNAME)
    hits_esc = html.escape(hits)
    page = f"""<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="icon" href="data:,">
  <title>Docker Swarm Lab 7 · v{ver}</title>
  <style>
    body {{
      margin: 0; font-family: system-ui, -apple-system, Segoe UI, sans-serif;
      background: #14161B; color: #F8FAFC; min-height: 100vh;
      display: grid; place-items: center; padding: 24px;
    }}
    .card {{
      width: min(700px, 100%); background: #1E2129; border: 1px solid #2D3340;
      border-top: 6px solid {accent}; border-radius: 12px; padding: 32px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35);
    }}
    .top-bar {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }}
    .badge {{
      display: inline-block; padding: 6px 14px; border-radius: 999px;
      background: {accent}; color: #14161B; font-weight: 700; font-size: 16px;
    }}
    .student {{
      padding: 6px 14px; border-radius: 8px;
      background: #10141C; border: 1px solid #2D3340;
      font-size: 14px; color: #E5E7EB;
    }}
    .student strong {{ color: {accent}; }}
    h1 {{ margin: 18px 0 24px; font-size: 28px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    .item {{
      background: #10141C; border: 1px solid #2D3340; border-radius: 8px; padding: 16px;
    }}
    .label {{ color: #9CA3AF; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; }}
    .val {{ margin-top: 8px; font-family: ui-monospace, Consolas, monospace; font-size: 20px; color: {accent}; word-break: break-all; }}
    .hits {{ grid-column: 1 / -1; display: flex; justify-content: space-between; align-items: center; gap: 16px; }}
    .hits .val {{ font-size: 32px; margin: 0; }}
    .actions {{ margin-top: 24px; display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }}
    button {{
      background: {accent}; color: #14161B; border: 0; border-radius: 8px;
      padding: 10px 18px; font-size: 15px; font-weight: 700; cursor: pointer;
    }}
    button.secondary {{
      background: #10141C; color: #F8FAFC; border: 1px solid #2D3340;
    }}
    .hint {{ color: #9CA3AF; font-size: 13px; margin-left: auto; }}
    pre.probe {{
      display: none; margin: 18px 0 0; padding: 14px; border-radius: 8px;
      background: #10141C; border: 1px solid #2D3340; color: #E5E7EB;
      font-family: ui-monospace, Consolas, monospace; font-size: 14px; line-height: 1.5;
      white-space: pre-wrap;
    }}
  </style>
</head>
<body>
  <main class="card">
    <div class="top-bar">
      <span class="badge">Версія {ver}</span>
      <span class="student"><strong>{student}</strong> · {group}</span>
    </div>
    <h1>Кластер Docker Swarm · AWS EC2</h1>
    <section class="grid">
      <div class="item">
        <div class="label">Вузол (EC2 Node)</div>
        <div class="val">{node}</div>
      </div>
      <div class="item">
        <div class="label">Контейнер (Task)</div>
        <div class="val">{container}</div>
      </div>
      <div class="item hits">
        <div>
          <div class="label">Спільний лічильник у Redis</div>
          <div class="hint">Зберігається у мережі overlay (redis:6379)</div>
        </div>
        <div class="val">{hits_esc}</div>
      </div>
    </section>
    <div class="actions">
      <button type="button" onclick="location.reload()">Оновити запит (F5)</button>
      <button type="button" class="secondary" onclick="runProbe()">Перевірити баланс (6 запитів)</button>
      <span class="hint">Connection: close</span>
    </div>
    <pre id="probe" class="probe"></pre>
  </main>
  <script>
    async function runProbe() {{
      const out = document.getElementById('probe');
      out.style.display = 'block';
      out.textContent = 'Надсилаємо 6 послідовних запитів до /api...\\n';
      for (let i = 1; i <= 6; i++) {{
        const res = await fetch('/api?n=' + i + '&t=' + Date.now(), {{ cache: 'no-store' }});
        const line = (await res.text()).trim();
        out.textContent += i + '. ' + line + '\\n';
      }}
    }}
  </script>
</body>
</html>
"""
    return page.encode("utf-8")


class Handler(http.server.BaseHTTPRequestHandler):
    def send_payload(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # Закриваємо TCP-з'єднання, щоб кожен запит проходив балансування наново
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self.send_payload(200, "text/plain; charset=utf-8", b"ok\n")
            return
        if path == "/favicon.ico":
            self.send_payload(204, "text/plain", b"")
            return
        hits = incr_hits()
        accept = self.headers.get("Accept", "")
        if path != "/api" and "text/html" in accept:
            self.send_payload(200, "text/html; charset=utf-8", render_html(hits))
            return
        body = (
            f"version={VERSION} node={NODE_NAME} container={HOSTNAME} "
            f"hits={hits} student={STUDENT_NAME} group={STUDENT_GROUP}\n"
        ).encode("utf-8")
        self.send_payload(200, "text/plain; charset=utf-8", body)

    def log_message(self, fmt: str, *args) -> None:
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
