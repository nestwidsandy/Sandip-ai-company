#!/usr/bin/env python3
"""Set up OpenUltron and launch its GUI, with a small Gemini chat fallback."""

from __future__ import annotations

import hmac
import json
import os
import shutil
import site
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OPENULTRON_URL = "https://github.com/codeWithNitish01/OpenUltron.git"
TEST_QUESTION = "Ultron, tum chal rahe ho kya?"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
PORT = int(os.getenv("PORT", "8000"))
ACCESS_CODE = os.getenv("ACCESS_CODE", "ultron123")
KEY = os.getenv("GEMINI_API_KEY", "")


def redact(message: object) -> str:
    text = str(message)
    return text.replace(KEY, "[redacted]") if KEY else text


def ask(question: str) -> str:
    if not KEY:
        return "ERROR: GEMINI_API_KEY missing"
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + urllib.parse.quote(MODEL, safe="-._")
        + ":generateContent"
    )
    body = json.dumps({
        "contents": [{
            "parts": [{
                "text": "Reply in Hindi in one short line. " + question,
            }],
        }],
    }).encode()
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": KEY,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.load(response)
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as exc:
        return "ERROR: " + redact(exc)[:180]


def test_gemini() -> bool:
    answer = ask(TEST_QUESTION)
    print("TEST ANSWER:", answer, flush=True)
    return not answer.startswith("ERROR:")


def save_cloud_key() -> None:
    if "\n" in KEY or "\r" in KEY:
        raise ValueError("GEMINI_API_KEY must not contain newline characters")
    directory = Path.home() / ".openjarvis"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(directory, 0o700)
    target = directory / "cloud-keys.env"
    preserved = []
    if target.exists():
        preserved = [
            line for line in target.read_text(encoding="utf-8").splitlines()
            if line.split("=", 1)[0].strip() not in {
                "ULTRON_PROVIDER",
                "GEMINI_API_KEY",
            }
        ]
    contents = "\n".join([
        *preserved,
        "ULTRON_PROVIDER=gemini",
        "GEMINI_API_KEY=" + KEY,
        "",
    ])
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=directory,
            prefix=".cloud-keys-",
            delete=False,
        ) as temp_file:
            temp_name = temp_file.name
            temp_file.write(contents)
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, target)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)
    os.chmod(target, 0o600)


def ensure_uv() -> str:
    uv = shutil.which("uv")
    if uv:
        return uv
    print("uv not found; installing it with pip.", flush=True)
    pip_args = [sys.executable, "-m", "pip", "install"]
    if sys.prefix == sys.base_prefix:
        pip_args.append("--user")
    subprocess.run([*pip_args, "uv"], check=True, timeout=300)
    scripts_dir = Path(site.getuserbase()) / ("Scripts" if os.name == "nt" else "bin")
    os.environ["PATH"] = str(scripts_dir) + os.pathsep + os.environ.get("PATH", "")
    uv = shutil.which("uv")
    if not uv:
        candidate = scripts_dir / ("uv.exe" if os.name == "nt" else "uv")
        if candidate.is_file():
            uv = str(candidate)
    if not uv:
        raise RuntimeError("uv installation completed but its executable was not found")
    return uv


def prepare_checkout() -> Path:
    checkout = Path(os.getenv("OPENULTRON_DIR", "OpenUltron")).expanduser()
    if not checkout.exists():
        subprocess.run(
            ["git", "clone", "--depth", "1", OPENULTRON_URL, str(checkout)],
            check=True,
            timeout=120,
        )
    if not (checkout / "pyproject.toml").is_file():
        raise RuntimeError(f"{checkout} exists but is not an OpenUltron source checkout")
    return checkout.resolve()


def install_dependencies(checkout: Path, uv: str) -> None:
    subprocess.run(
        [
            uv, "sync",
            "--extra", "desktop",
            "--extra", "voice",
            "--extra", "ultron-desktop",
            "--extra", "browser",
        ],
        cwd=checkout,
        check=True,
        timeout=900,
    )
    frontend = checkout / "frontend"
    if (frontend / "package.json").is_file() and not (frontend / "node_modules").is_dir():
        npm = shutil.which("npm")
        if not npm:
            raise RuntimeError("Node.js/npm is required to install the OpenUltron frontend")
        subprocess.run(
            [npm, "install", "--no-audit", "--no-fund"],
            cwd=frontend,
            check=True,
            timeout=900,
        )


def wait_for_port(process: subprocess.Popen, port: int, timeout: int = 120) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=2):
                return True
        except OSError:
            time.sleep(2)
    return False


def full() -> bool:
    process = None
    try:
        checkout = prepare_checkout()
        save_cloud_key()
        uv = ensure_uv()
        install_dependencies(checkout, uv)
        env = dict(os.environ)
        env.update({
            "ULTRON_PROVIDER": "gemini",
            "GEMINI_API_KEY": KEY,
            "HOST": "0.0.0.0",
        })
        process = subprocess.Popen([uv, "run", "ultron", "gui"], cwd=checkout, env=env)
        if not wait_for_port(process, 5173):
            raise RuntimeError("OpenUltron GUI did not become ready on port 5173")
        print("FULL OPENULTRON LIVE ON PORT 5173", flush=True)
        process.wait()
        if process.returncode != 0:
            print(
                f"FULL OPENULTRON EXITED WITH STATUS {process.returncode}; "
                "STARTING LITE",
                flush=True,
            )
            return False
        return True
    except Exception as exc:
        print("FULL FAILED, STARTING LITE:", redact(exc)[:240], flush=True)
        return False
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


PAGE = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>
<title>OpenUltron Lite</title><body style='font-family:sans-serif;background:#111;color:#fff;padding:20px'>
<h2>OpenUltron Lite</h2><p id=a>Ready</p>
<input id=q style='width:72%;padding:12px' placeholder='Hindi me pucho'>
<button onclick=go() style='padding:12px'>Ask</button>
<script>
let c = new URLSearchParams(location.search).get('code') || prompt('Access code');
async function go(){a.innerText='Soch raha hai...';
a.innerText = await (await fetch('/chat?code=' + encodeURIComponent(c) + '&q=' + encodeURIComponent(q.value))).text();}
</script></body>"""


class LiteHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/chat":
            supplied = params.get("code", [""])[0]
            if not hmac.compare_digest(supplied, ACCESS_CODE):
                status, output = 403, "Wrong access code"
            else:
                output = ask(params.get("q", [""])[0][:4000])
                status = 200
            data = output.encode("utf-8")
            content_type = "text/plain; charset=utf-8"
        else:
            status, data = 200, PAGE.encode("utf-8")
            content_type = "text/html; charset=utf-8"
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, _format: str, *args: object) -> None:
        return


def lite() -> None:
    host = os.getenv("HOST", "127.0.0.1")
    print(f"OPENULTRON LITE LIVE ON {host}:{PORT}", flush=True)
    ThreadingHTTPServer((host, PORT), LiteHandler).serve_forever()


def main() -> int:
    if not KEY:
        print("ERROR: GEMINI_API_KEY missing", file=sys.stderr)
        return 1
    if "--test" in sys.argv:
        return 0 if test_gemini() else 1
    if "--lite" in sys.argv:
        lite()
        return 0
    test_gemini()
    if full():
        return 0
    lite()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
