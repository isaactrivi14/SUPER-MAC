#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A fake OpenAI-compatible model server, for Uriel's tests.

It answers like Ollama's /v1 endpoints: GET /v1/models and streamed
POST /v1/chat/completions. It needs no model and costs nothing. Each chat
request is logged as one JSON line, without the text of the messages.

    fake_openai.py --port 0 --port-file /tmp/port --log /tmp/requests.jsonl
"""

import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=0, help="0 picks a free port")
    parser.add_argument("--port-file", help="write the port here once listening")
    parser.add_argument("--log", help="append one JSON line per chat request")
    parser.add_argument(
        "--models",
        default="lucius-test:1b,otro:7b",
        help="comma-separated model names that GET /v1/models lists",
    )
    parser.add_argument("--reply", default="Hola desde el servidor de prueba.")
    parser.add_argument(
        "--delay", type=float, default=0.0, help="seconds between streamed words"
    )
    return parser.parse_args(argv)


class Handler(BaseHTTPRequestHandler):
    server_version = "fake-openai/1"
    protocol_version = "HTTP/1.0"

    def log_message(self, format, *args):  # noqa: A002 - signature of the base class
        pass

    def send_json(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802 - name of the base class
        if self.path != "/v1/models":
            self.send_json(404, {"error": {"message": "not found"}})
            return
        data = [
            {"id": name, "object": "model", "owned_by": "lucius-test"}
            for name in self.server.models
        ]
        self.send_json(200, {"object": "list", "data": data})

    def do_POST(self):  # noqa: N802 - name of the base class
        if self.path != "/v1/chat/completions":
            self.send_json(404, {"error": {"message": "not found"}})
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self.send_json(400, {"error": {"message": "invalid JSON"}})
            return
        model = body.get("model", "")
        self.server.log_request(
            {
                "path": self.path,
                "model": model,
                "stream": body.get("stream"),
                "max_tokens": body.get("max_tokens"),
                "reasoning_effort": body.get("reasoning_effort"),
                "stream_options": body.get("stream_options"),
                "roles": [m.get("role") for m in body.get("messages", [])],
            }
        )
        if model not in self.server.models:
            message = f'model "{model}" not found, try pulling it first'
            self.send_json(404, {"error": {"message": message}})
            return

        words = self.server.reply.split(" ")
        max_tokens = body.get("max_tokens") or len(words)
        pieces = [w if i == 0 else " " + w for i, w in enumerate(words)][:max_tokens]
        finish = "length" if len(pieces) < len(words) else "stop"
        prompt_tokens = sum(len(str(m.get("content", "")).split()) for m in body.get("messages", []))
        created = int(time.time())

        if not body.get("stream"):
            self.send_json(
                200,
                {
                    "id": "chatcmpl-test",
                    "object": "chat.completion",
                    "created": created,
                    "model": model,
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": "".join(pieces)},
                            "finish_reason": finish,
                        }
                    ],
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": len(pieces),
                        "total_tokens": prompt_tokens + len(pieces),
                    },
                },
            )
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

        def chunk(delta, finish_reason=None):
            return {
                "id": "chatcmpl-test",
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
            }

        events = [chunk({"role": "assistant", "content": ""})]
        events += [chunk({"content": piece}) for piece in pieces]
        events.append(chunk({}, finish))
        if (body.get("stream_options") or {}).get("include_usage"):
            usage = {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": len(pieces),
                "total_tokens": prompt_tokens + len(pieces),
            }
            events.append({"id": "chatcmpl-test", "object": "chat.completion.chunk", "choices": [], "usage": usage})
        try:
            for event in events:
                self.wfile.write(b"data: " + json.dumps(event).encode() + b"\n\n")
                self.wfile.flush()
                if self.server.delay:
                    time.sleep(self.server.delay)
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, args):
        super().__init__(address, Handler)
        self.models = [name.strip() for name in args.models.split(",") if name.strip()]
        self.reply = args.reply
        self.delay = args.delay
        self.log_path = args.log
        self.lock = threading.Lock()

    def log_request(self, entry):
        if not self.log_path:
            return
        with self.lock, open(self.log_path, "a", encoding="utf-8") as log:
            log.write(json.dumps(entry) + "\n")


def main(argv):
    args = parse_args(argv)
    server = Server((args.host, args.port), args)
    port = server.server_address[1]
    if args.port_file:
        with open(args.port_file + ".tmp", "w", encoding="utf-8") as out:
            out.write(f"{port}\n")
        os.replace(args.port_file + ".tmp", args.port_file)
    print(f"fake-openai listening on {args.host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
