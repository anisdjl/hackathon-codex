"""Small local SSE server for the Archon progress monitor."""

from __future__ import annotations

import json
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from archon.trace import stream_trace


def _monitor_html() -> Path:
    return Path(__file__).resolve().parents[2] / "slides" / "live-monitor.html"


def _event_payload(event: dict[str, Any]) -> bytes:
    return f"event: progress\ndata: {json.dumps(event, ensure_ascii=False)}\n\n".encode(
        "utf-8"
    )


def _handler(repo: Path, pace_ms: int) -> type[BaseHTTPRequestHandler]:
    class MonitorHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - stdlib hook name
            parsed = urlparse(self.path)
            if parsed.path in {"/", "/index.html"}:
                page = _monitor_html()
                if not page.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND, "live-monitor.html is missing")
                    return
                body = page.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("content-type", "text/html; charset=utf-8")
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if parsed.path != "/events":
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            query = parse_qs(parsed.query)
            problem = (query.get("problem") or [""])[0].strip()
            if not problem:
                self.send_error(HTTPStatus.BAD_REQUEST, "problem is required")
                return

            artifact_dir = repo / ".archon"
            artifact_dir.mkdir(parents=True, exist_ok=True)
            self.send_response(HTTPStatus.OK)
            self.send_header("content-type", "text/event-stream; charset=utf-8")
            self.send_header("cache-control", "no-cache")
            self.send_header("connection", "keep-alive")
            self.end_headers()

            try:
                for event in stream_trace(
                    problem,
                    repo=repo,
                    output_json=artifact_dir / "archon_contract.json",
                    output_md=artifact_dir / "codex_prompt.md",
                ):
                    self.wfile.write(_event_payload(event))
                    self.wfile.flush()
                    if pace_ms > 0:
                        time.sleep(pace_ms / 1000)
                self.close_connection = True
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception as exc:  # pragma: no cover - defensive SSE boundary
                self.wfile.write(
                    _event_payload(
                        {
                            "type": "run_error",
                            "stage": "error",
                            "status": "fail",
                            "detail": str(exc),
                        }
                    )
                )
                self.wfile.flush()
                self.close_connection = True

        def log_message(self, _format: str, *_args: object) -> None:
            """Keep the monitor terminal focused on the server URL."""

    return MonitorHandler


def serve_monitor(
    *,
    repo: str | Path = ".",
    host: str = "127.0.0.1",
    port: int = 8765,
    pace_ms: int = 350,
) -> None:
    """Serve the monitor for one selected target repository."""
    root = Path(repo).resolve()
    if not root.is_dir():
        raise ValueError(f"repository path does not exist: {root}")
    server = ThreadingHTTPServer((host, port), _handler(root, pace_ms))
    print(f"Archon monitor: http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
