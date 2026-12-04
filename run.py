# -*- coding: utf-8 -*-
"""ISMS-P 자가진단을 내 PC에서 실행한다 (표준 라이브러리만 사용, 127.0.0.1 전용).

    python run.py                # 브라우저가 열립니다
    python run.py --no-browser
"""
import argparse
import sys
import threading
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# 입력 내용은 브라우저 localStorage 에 "주소(포트 포함)" 단위로 저장되므로 포트를 고정한다.
PORT = 8765
APP_HEADER = "X-Isms-Selfcheck"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/data.json": ("data.json", "application/json; charset=utf-8"),
    "/data.public.json": ("data.public.json", "application/json; charset=utf-8"),
}


def find_file(name):
    frozen = getattr(sys, "frozen", False)
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    places = [base / "site" / name]
    if frozen and name == "data.json":
        # exe 에는 전체 데이터를 넣지 않는다. 직접 만든 data.json 을 exe 옆에 두면 그것을 쓴다.
        places = [Path(sys.executable).resolve().parent / name]
    return next((p for p in places if p.is_file()), None)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        entry = FILES.get(self.path.split("?")[0])
        path = find_file(entry[0]) if entry else None
        if not path:
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", entry[1])
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header(APP_HEADER, "1")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    # Windows 에서 같은 포트를 두 번 여는 것을 막는다
    allow_reuse_address = False


def already_running(url):
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return r.headers.get(APP_HEADER) == "1"
    except OSError:
        return False


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream and hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="ISMS-P 자가진단 (로컬 실행)")
    ap.add_argument("--port", type=int, default=PORT, help="포트를 바꾸면 저장된 입력 내용이 보이지 않습니다")
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()
    url = "http://127.0.0.1:%d/" % args.port

    try:
        server = Server(("127.0.0.1", args.port), Handler)
    except OSError:
        if already_running(url):
            print("이미 실행 중입니다: " + url)
            if not args.no_browser:
                webbrowser.open(url)
            return 0
        print("포트 %d 를 다른 프로그램이 사용 중입니다. 그 프로그램을 끄고 다시 실행하세요." % args.port)
        if getattr(sys, "frozen", False):
            input("Enter 를 누르면 닫힙니다.")
        return 1

    print("ISMS-P 자가진단 실행 중: " + url)
    print("이 창을 닫으면 종료됩니다. 입력 내용은 브라우저에 저장됩니다.", flush=True)
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
