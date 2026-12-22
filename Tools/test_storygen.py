"""Offline checks for Tools/storygen: provider switch, schema checks and a fake local server.
Run: python -B Tools/test_storygen.py
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "storygen"))
import draft
import providers
import tasks

CASE = {k: "Short line." for k in tasks.CASE_FIELDS}


def check(ok, msg):
    if not ok:
        raise SystemExit("FAIL " + msg)


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        check(body["messages"][0]["role"] == "system" and "Vey" in body["messages"][0]["content"], "lore pack sent")
        reply = "<think>hmm</think>```json\n" + json.dumps(CASE) + "\n```"
        out = json.dumps({"model": "fake", "choices": [{"message": {"content": reply}}], "usage": {"completion_tokens": 9}}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def main():
    os.environ.pop("TORRID_STORY_PROVIDER", None)
    check(providers.choose().name == "authored", "authored stays the default")
    try:
        providers.choose().chat("s", "u")
        check(False, "authored must not draft")
    except providers.AuthoredOnly:
        pass
    for bad in ("http://10.0.0.5:8080/v1", "https://api.example.com/v1"):
        try:
            providers.Local(bad)
            check(False, "local provider must refuse " + bad)
        except ValueError:
            pass
    check(tasks.check_case(CASE) == [], "valid case passes")
    check(tasks.check_case({**CASE, "opt1": "x" * 61}) == ["opt1 over 60 chars"], "choice length cap")
    check(tasks.check_lines({"lines": [{"label": "a", "answer": "b"}]}), "too few lines fails")
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    p = providers.Local(f"http://127.0.0.1:{srv.server_port}/v1")
    r = draft.run("case", p)[0]
    srv.shutdown()
    check(r["ok"] and r["draft"] == CASE, "fenced JSON after thinking is recovered")
    print("PASS storygen: default authored, local-only, schema caps, JSON recovery")


if __name__ == "__main__":
    main()
