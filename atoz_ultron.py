import os, sys, json, time, shutil, subprocess, urllib.request, urllib.error, urllib.parse, getpass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
PORT = int(os.getenv("PORT", "8000"))
CODE = os.getenv("ACCESS_CODE", "ultron123")
REPO = "https://github.com/codeWithNitish01/OpenUltron.git"
APP = Path("OpenUltron")

def step(n, text):
    print(f"\n[{n}/6] {text}", flush=True)

def ask(q):
    if not KEY:
        return "ERROR: GEMINI_API_KEY missing"
    models = []
    for m in [MODEL, "gemini-3.6-flash", "gemini-2.5-flash"]:
        if m and m not in models:
            models.append(m)
    last = ""
    for model in models:
        print("TRY MODEL:", model, flush=True)
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent"
        config = {"maxOutputTokens": 512}
        if model.startswith("gemini-3"):
            config["thinkingConfig"] = {"thinkingLevel": "low"}
        body = json.dumps({
            "contents": [{"parts": [{"text": "Reply in Hindi in one short line. " + q}]}],
            "generationConfig": config,
        }).encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    d = json.load(r)
                return d["candidates"][0]["content"]["parts"][0]["text"].strip()
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "ignore")[:300]
                last = "ERROR: HTTP " + str(e.code) + " " + detail
                if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                print(model, last, flush=True)
                break
            except Exception as e:
                last = "ERROR: " + model + " " + str(e)[:180]
                print(last, flush=True)
                break
    return last

PAGE = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>
<title>OpenUltron</title><body style='font-family:sans-serif;background:#111;color:#fff;padding:20px'>
<h2>OpenUltron</h2><p id=a>Ready</p>
<input id=q style='width:72%;padding:12px' placeholder='Hindi me pucho'>
<button onclick=go() style='padding:12px'>Ask</button>
<script>
let c = new URLSearchParams(location.search).get('code') || prompt('Access code');
async function go(){a.innerText='Soch raha hai...';
a.innerText = await (await fetch('/chat?code=' + c + '&q=' + encodeURIComponent(q.value))).text();}
</script></body>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p = urllib.parse.parse_qs(u.query)
        if u.path == "/chat":
            out = ask(p.get("q", [""])[0]) if p.get("code", [""])[0] == CODE else "Wrong access code"
            data, typ = out.encode(), "text/plain; charset=utf-8"
        elif u.path == "/health":
            data, typ = b"OK", "text/plain"
        else:
            data, typ = PAGE.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *a):
        pass

def lite():
    step(6, "Lite OpenUltron chala raha hu")
    print("LIVE LINK: http://127.0.0.1:" + str(PORT) + "/?code=" + CODE, flush=True)
    print("ACCESS CODE:", CODE, flush=True)
    HTTPServer(("0.0.0.0", PORT), H).serve_forever()

def run(cmd, cwd=None, timeout=300):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True, timeout=timeout)

def full():
    step(3, "OpenUltron download kar raha hu")
    if not APP.exists():
        run(["git", "clone", "--depth", "1", REPO], timeout=120)
    step(4, "Key laga raha hu, key dikhayi nahi degi")
    home = Path.home() / ".openjarvis"
    home.mkdir(parents=True, exist_ok=True)
    key_file = home / "cloud-keys.env"
    key_file.write_text("ULTRON_PROVIDER=gemini\nGEMINI_API_KEY=" + KEY + "\n")
    try:
        key_file.chmod(0o600)
    except OSError:
        pass
    if not shutil.which("uv"):
        step(4, "uv nahi hai, install kar raha hu")
        run([sys.executable, "-m", "pip", "install", "uv"], timeout=180)
    step(5, "OpenUltron install kar raha hu, time lagega")
    run(["uv", "sync"], cwd=APP, timeout=600)
    front = APP / "frontend"
    if (front / "package.json").exists() and not (front / "node_modules").exists():
        if shutil.which("npm"):
            run(["npm", "install"], cwd=front, timeout=600)
        else:
            print("WARNING: npm nahi hai, full page nahi khul sakta", flush=True)
    step(6, "Full OpenUltron chala raha hu")
    env = dict(os.environ, ULTRON_PROVIDER="gemini", GEMINI_API_KEY=KEY, HOST="0.0.0.0")
    proc = subprocess.Popen(["uv", "run", "ultron", "gui"], cwd=APP, env=env)
    try:
        for _ in range(45):
            time.sleep(2)
            if proc.poll() is not None:
                return False
            for url in ["http://127.0.0.1:5173", "http://127.0.0.1:5173/ultron", "http://127.0.0.1:8000"]:
                try:
                    urllib.request.urlopen(url, timeout=2)
                    print("FULL OPENULTRON LIVE:", url, flush=True)
                    proc.wait()
                    return True
                except Exception:
                    pass
        proc.kill()
        return False
    except KeyboardInterrupt:
        proc.terminate()
        return True

def main():
    global KEY
    step(1, "Key check kar raha hu")
    if not KEY and sys.stdin.isatty():
        KEY = getpass.getpass("Gemini key paste karo, screen pe dikhegi nahi: ").strip()
    if not KEY:
        print("FAILED: GEMINI_API_KEY missing hai. GitHub Secrets me key add karo, chat me mat bhejo.")
        return 1
    step(2, "Ultron ko test sawal bhej raha hu")
    answer = ask("Ultron, tum chal rahe ho kya?")
    print("TEST ANSWER:", answer, flush=True)
    if "--test" in sys.argv:
        if answer.startswith("ERROR"):
            print("TEST FAIL")
            return 1
        print("TEST PASS")
        return 0
    if "--lite" in sys.argv:
        lite()
        return 0
    try:
        if full():
            return 0
        print("Full nahi chala, lite chala raha hu", flush=True)
    except Exception as e:
        print("FULL FAILED:", str(e)[:220], flush=True)
        print("Ab lite chala raha hu", flush=True)
    lite()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
