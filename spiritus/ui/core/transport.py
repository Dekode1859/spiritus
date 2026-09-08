"""Framework-neutral local HTTP transport for HTML/CSS/JavaScript bridges."""
from __future__ import annotations

import email
import http.server
import json
import tempfile
import threading
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from ..api.bridge import BridgeError


def parse_multipart_files(body: bytes, content_type: str) -> list[tuple[str, bytes]]:
    """Extract ``files`` parts from a multipart upload."""
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode()
    try:
        message = email.message_from_bytes(header + body)
    except Exception:
        return []
    if not message.is_multipart():
        return []

    result: list[tuple[str, bytes]] = []
    for part in message.get_payload():
        if part.get_param("name", header="content-disposition") != "files":
            continue
        result.append((part.get_filename() or "", part.get_payload(decode=True) or b""))
    return result


def _error_payload(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, BridgeError):
        return exc.to_payload()
    return {"ok": False, "error": str(exc), "error_code": "bridge_error"}


def make_ui_handler(ui_dir: str, bridge: Any):
    """Create an HTTP handler for static assets and bridge calls."""

    class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=ui_dir, **kwargs)

        def end_headers(self):
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            super().end_headers()

        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/api/health":
                return self._write_json({"ok": True})
            if self.path.startswith("/api/events"):
                return self._handle_event_stream()
            return super().do_GET()

        def do_POST(self):
            if self.path.startswith("/api/bridge/"):
                return self._handle_bridge_call()
            if self.path.startswith("/api/upload/"):
                return self._handle_file_upload()
            self.send_error(404)

        def _handle_bridge_call(self):
            method = self.path.split("/api/bridge/", 1)[1].split("?", 1)[0]
            target = self._resolve_method(method)
            if target is None:
                return self._write_json(
                    {
                        "ok": False,
                        "error": f"Unknown bridge method: {method}",
                        "error_code": "bridge_method_not_found",
                    },
                    status=404,
                )

            try:
                payload = self._read_json()
                result = target(*(payload.get("args", [])))
                return self._write_json(result)
            except Exception as exc:
                return self._write_json(_error_payload(exc), status=getattr(exc, "status", 500))

        def _handle_file_upload(self):
            method = self.path.split("/api/upload/", 1)[1].split("?", 1)[0]
            target = self._resolve_method(method)
            if target is None:
                return self._write_json(
                    {
                        "ok": False,
                        "error": f"Unknown upload method: {method}",
                        "error_code": "bridge_method_not_found",
                    },
                    status=404,
                )

            content_type = self.headers.get("content-type", "")
            if "multipart/form-data" not in content_type:
                return self._write_json(
                    {"ok": False, "error": "Expected multipart/form-data", "error_code": "invalid_upload"},
                    status=400,
                )

            try:
                length = int(self.headers.get("content-length") or 0)
            except ValueError:
                return self._write_json(
                    {"ok": False, "error": "Invalid Content-Length", "error_code": "invalid_upload"},
                    status=400,
                )

            uploads = parse_multipart_files(
                self.rfile.read(length) if length > 0 else b"", content_type
            )
            if not uploads:
                return self._write_json(
                    {"ok": False, "error": "No files uploaded", "error_code": "invalid_upload"},
                    status=400,
                )

            with tempfile.TemporaryDirectory(prefix="spiritus-upload-") as tmpdir:
                paths_to_import: list[str] = []
                for index, (raw_name, content) in enumerate(uploads):
                    filename = Path(raw_name or f"upload-{index}").name or f"upload-{index}"
                    destination = Path(tmpdir) / filename
                    destination.write_bytes(content)
                    paths_to_import.append(str(destination))
                try:
                    result = target(paths_to_import)
                except Exception as exc:
                    return self._write_json(_error_payload(exc), status=getattr(exc, "status", 500))
            return self._write_json(result)

        def _handle_event_stream(self):
            target = self._resolve_method("session_events")
            query = parse_qs(urlparse(self.path).query)
            session_id = (query.get("session_id") or [""])[0]
            if target is None or not session_id:
                return self._write_json(
                    {"ok": False, "error": "session_id is required", "error_code": "invalid_request"},
                    status=400,
                )

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                for event in target(session_id):
                    body = json.dumps(event, separators=(",", ":")).encode("utf-8")
                    self.wfile.write(b"data: " + body + b"\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _resolve_method(self, name: str):
            if not bridge or not name or name.startswith("_"):
                return None
            candidate = getattr(bridge, name, None)
            return candidate if callable(candidate) else None

        def _read_json(self) -> dict:
            length = int(self.headers.get("content-length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length)
            return json.loads(raw.decode("utf-8")) if raw else {}

        def _write_json(self, payload: dict | list, status: int = 200):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return NoCacheHandler


class UiServer:
    """Handle for the local UI HTTP server."""

    def __init__(self, server: http.server.ThreadingHTTPServer, thread: threading.Thread):
        self.server = server
        self.thread = thread
        self.port = server.server_address[1]
        self._stopped = False
        self._lock = threading.Lock()

    def stop(self) -> None:
        with self._lock:
            if self._stopped:
                return
            self._stopped = True
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def start_ui_server(ui_dir: str, bridge: Any) -> UiServer:
    """Serve the UI over localhost without delegating HTTP ownership to the frontend."""
    handler = make_ui_handler(ui_dir, bridge)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return UiServer(server, thread)


__all__ = [
    "UiServer",
    "make_ui_handler",
    "parse_multipart_files",
    "start_ui_server",
]
