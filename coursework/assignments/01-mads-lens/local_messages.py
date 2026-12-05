"""Adapt Claude Code's multiple system text blocks to the local Qwen chat template."""
import argparse
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from urllib.parse import urlsplit


def normalize_system(payload):
    def text_blocks(value):
        if isinstance(value, str):
            return [value]
        if isinstance(value, list) and all(isinstance(item, dict) and item.get("type") == "text"
                                           and isinstance(item.get("text"), str) for item in value):
            return [item["text"] for item in value]
        raise ValueError("Expected text-only system instructions")

    instructions = text_blocks(payload.get("system", []))
    messages = []
    for message in payload["messages"]:
        if message["role"] in {"developer", "system"}:
            instructions.extend(text_blocks(message["content"]))
        else:
            messages.append(message)
    if instructions:
        payload["system"] = "\n\n".join(instructions)
    payload["messages"] = messages


class LocalMessages(BaseHTTPRequestHandler):
    def do_POST(self):
        if urlsplit(self.path).path not in {"/v1/messages", "/v1/messages/count_tokens"}:
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 32 * 1024 * 1024:
                raise ValueError("Invalid request size")
            payload = json.loads(self.rfile.read(size))
            normalize_system(payload)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            self.send_error(400, str(error))
            return
        upstream = HTTPConnection("127.0.0.1", self.server.model_port, timeout=180)
        started = False
        try:
            headers = {"Content-Type": "application/json", "x-api-key": "local-only",
                       "anthropic-version": self.headers.get("anthropic-version", "2023-06-01")}
            if self.headers.get("anthropic-beta"):
                headers["anthropic-beta"] = self.headers["anthropic-beta"]
            upstream.request("POST", self.path, json.dumps(payload).encode(), headers)
            response = upstream.getresponse()
            self.send_response(response.status)
            self.send_header("Content-Type", response.getheader("Content-Type", "application/json"))
            self.end_headers()
            started = True
            while chunk := response.read1(65536):
                self.wfile.write(chunk)
                self.wfile.flush()
        except OSError:
            if not started:
                self.send_error(502, "Local model unavailable")
        finally:
            upstream.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18790)
    parser.add_argument("--model-port", type=int, default=18309)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), LocalMessages)
    server.model_port = args.model_port
    server.serve_forever()
