"""Run the course's local Claude Code viewer against a chosen exercise directory."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit


class Viewer(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            filename, content_type = "lens.html", "text/html; charset=utf-8"
        elif self.path == "/vendor/markdown-it-15.0.3.min.js":
            filename, content_type = "vendor/markdown-it-15.0.3.min.js", "text/javascript; charset=utf-8"
        else:
            self.send_error(404)
            return
        body = (Path(__file__).parent / filename).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        origin = self.headers.get("Origin", "")
        if self.path != "/run" or urlsplit(origin).netloc != self.headers.get("Host") or self.headers.get("Host") not in self.server.hosts:
            self.send_error(403)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 65536:
                raise ValueError("请求过长或为空")
            form = json.loads(self.rfile.read(size))
            directory = (self.server.root / form["directory"]).resolve()
            if not directory.is_relative_to(self.server.root) or not directory.is_dir():
                raise ValueError("工作目录须位于所选练习目录中")
            args = [os.environ.get("CLAUDE_BIN", "claude"), "-p", form["prompt"],
                    "--output-format", "stream-json", "--verbose"]
            if self.server.forward_subagent_text or self.server.reader_demo:
                args.append("--forward-subagent-text")
            if os.environ.get("LENS_MODEL"):
                if not self.server.reader_demo:
                    args.append("--bare")
                args.extend(["--model", os.environ["LENS_MODEL"], "--system-prompt",
                             "You are a coding assistant. Use tools when requested."])
            if self.server.reader_demo:
                reader = {"course-reader": {"description": "Read a named classroom file and report its contents.",
                          "prompt": "Use Read once on the requested file. Report only its identifier.",
                          "tools": ["Read"], "model": "inherit"}}
                args.extend(["--agents", json.dumps(reader), "--tools", "Agent,Read",
                             "--allowedTools", "Agent(course-reader),Read", "--permission-mode", "dontAsk",
                             "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands"])
            else:
                args.extend(["--allowedTools", "Read,Glob,Grep,Edit,Write"])
            if form.get("session"):
                args.extend(["--resume", str(uuid.UUID(form["session"]))])
            process = subprocess.Popen(args, cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except (OSError, ValueError, KeyError, TypeError) as err:
            self.send_error(400, str(err).encode("ascii", "backslashreplace").decode())
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.end_headers()
        try:
            for line in process.stdout:
                self.wfile.write(line)
                self.wfile.flush()
            if process.wait():
                self.wfile.write(b'{"type":"lens_error","message":"Claude Code exited with an error"}\n')
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--forward-subagent-text", action="store_true",
                        help="include nested assistant text from Claude Code versions supporting this flag")
    parser.add_argument("--reader-demo", action="store_true",
                        help="enable the read-only course-reader subagent and forward its events")
    options = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", options.port), Viewer)
    server.root = options.root.resolve(strict=True)
    server.forward_subagent_text = options.forward_subagent_text
    server.reader_demo = options.reader_demo
    server.hosts = {f"localhost:{options.port}", f"127.0.0.1:{options.port}"}
    server.serve_forever()
