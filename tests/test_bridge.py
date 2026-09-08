"""Tests for the Spiritus JS-to-Python bridge contract.

The workspace is redirected to a temporary directory, so no real user data is
touched. Run with ``uv run pytest tests/test_bridge.py -v``.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from spiritus.agents.adapters.opencode import bridge as opencode_bridge_mod  # noqa: E402
from spiritus.agents.core.tracing import FailureKind, RunStatus  # noqa: E402
from spiritus.ui.api.config import AppConfig, WorkspaceFolder  # noqa: E402
from spiritus.ui.core.bridge import Bridge  # noqa: E402
from spiritus.ui.webview import native_bridge as native_bridge_mod  # noqa: E402


class FakeServer:
    """Stand-in for OpenCodeServer: records lifecycle calls, hands out ports."""
    def __init__(self):
        self.port = 4096
        self.home_dir = Path(tempfile.mkdtemp(prefix="fake-home-"))
        self.stops = 0
        self.starts = 0

    def stop(self):
        self.stops += 1

    def start(self):
        self.starts += 1
        self.port += 1          # restart yields a new port, like the real server
        return self.port


def make_bridge(tmp: Path) -> tuple[Bridge, FakeServer]:
    import os
    os.environ["WORKSPACE_PATH"] = str(tmp / "workspace")
    cfg = AppConfig(
        app_id="test-app",
        app_title="Test App",
        app_root=tmp,
        workspace_dirname="workspace",
        workspace_folders=(
            WorkspaceFolder("documents", "inbox", "Documents"),
            WorkspaceFolder("jobs", "briefcase", "Jobs"),
        ),
    )
    server = FakeServer()
    return Bridge(
        cfg,
        opencode_bridge_mod.OpenCodeBridgeAdapter(server, tmp),
        native=native_bridge_mod.PyWebViewBridgeService(cfg),
    ), server


class BridgeTestBase(unittest.TestCase):
    def setUp(self):
        self._client_cls = opencode_bridge_mod.OpenCodeClient
        self._provider_hooks = {
            name: getattr(opencode_bridge_mod.providers, name)
            for name in ("save_key", "remove_key", "set_default_model")
        }
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.bridge, self.server = make_bridge(self.tmp)
        self.workspace = self.bridge.workspace.workspace_root

    def tearDown(self):
        import os
        opencode_bridge_mod.OpenCodeClient = self._client_cls
        for name, function in self._provider_hooks.items():
            setattr(opencode_bridge_mod.providers, name, function)
        os.environ.pop("WORKSPACE_PATH", None)
        self._tmpdir.cleanup()


class FakeOpenCodeClient:
    def __init__(self, port):
        self.port = port
        self.async_calls = []
        self.deleted = []
        self.messages_calls = 0
        self.completed_structured = None
        self.history_error = False

    def agents(self):
        return [
            {"name": "declared", "model": {"providerID": "opencode", "modelID": "test"}},
            {"name": "internal"},
        ]

    def sessions(self):
        return [{"id": "ses_1", "title": "One"}]

    def create_session(self, body):
        return {"id": "ses_2", "title": body.get("title", "")}

    def messages(self, session_id):
        self.messages_calls += 1
        if self.history_error:
            raise RuntimeError("OutputFormatJsonSchema history defect")
        return [{
            "info": {"id": "msg_1", "sessionID": session_id, "role": "assistant"},
            "parts": [{"type": "text", "text": "hello"}],
        }]

    def delete_session(self, session_id):
        self.deleted.append(session_id)

    def prompt_async(self, session_id, body):
        self.async_calls.append((session_id, body))

    def reply_permission(self, request_id, reply, *, message=None):
        self.permission_reply = (request_id, reply, message)

    def events(self):
        yield {
            "payload": {
                "type": "session.status",
                "properties": {"sessionID": "ses_1", "status": {"type": "busy"}},
            }
        }
        if self.completed_structured is not None:
            yield {
                "payload": {
                    "type": "message.updated",
                    "properties": {
                        "info": {
                            "id": "msg_1",
                            "sessionID": "ses_1",
                            "role": "assistant",
                            "time": {"completed": 1},
                            "structured": self.completed_structured,
                        }
                    },
                }
            }
        yield {
            "payload": {
                "type": "session.idle",
                "properties": {"sessionID": "ses_1"},
            }
        }


class TestAgentSessions(BridgeTestBase):
    def setUp(self):
        super().setUp()
        (self.tmp / "opencode.json").write_text(
            json.dumps({"agent": {"declared": {"description": "Public"}}}),
            encoding="utf-8",
        )
        self.client = FakeOpenCodeClient(self.server.port)
        opencode_bridge_mod.OpenCodeClient = lambda port, **kwargs: self.client

    def test_agents_are_live_but_restricted_to_app_declarations(self):
        self.assertEqual([item["name"] for item in self.bridge.list_agents()], ["declared"])

    def test_session_crud_uses_the_spiritus_adapter(self):
        self.assertEqual(self.bridge.list_sessions()[0]["id"], "ses_1")
        self.assertEqual(self.bridge.create_session("Named")["title"], "Named")
        self.assertEqual(
            self.bridge.session_history("ses_1")[0]["parts"][0]["text"], "hello"
        )
        self.assertEqual(self.bridge.delete_session("ses_1"), {"ok": True})
        self.assertEqual(self.client.deleted, ["ses_1"])

    def test_prompt_omits_unspecified_model_instead_of_sending_null(self):
        result = self.bridge.send_message("ses_1", "declared", None, " hello ")
        self.assertEqual(result["ok"], True)
        self.assertEqual(result["session_id"], "ses_1")
        self.assertTrue(result["run_id"].startswith("run_"))
        _, body = self.client.async_calls[0]
        self.assertNotIn("model", body)
        self.assertEqual(body["parts"][0]["text"], "hello")

    def test_event_stream_is_normalized_and_finishes_at_idle(self):
        self.assertEqual(
            list(self.bridge.session_events("ses_1")),
            [
                {"type": "run.started", "session_id": "ses_1"},
                {"type": "run.idle", "session_id": "ses_1"},
            ],
        )

    def test_bridge_operation_creates_a_failed_contract_record(self):
        started = self.bridge.agent_run(
            "ses_1",
            "declared",
            None,
            "extract the profile",
            operation="profile.import",
            output_schema={"type": "object"},
        )

        events = list(self.bridge.session_events("ses_1"))
        record = self.bridge.agent._runs.get(started["run_id"])
        self.assertEqual(events[0]["run_id"], started["run_id"])
        self.assertEqual(record.status, RunStatus.FAILED)
        self.assertEqual(record.failure.kind, FailureKind.OUTPUT_PARSE_FAILED)
        self.assertEqual(record.failure.owner, "application_contract")

    def test_bridge_uses_structured_completion_without_history_recovery(self):
        self.client.completed_structured = {"status": "ok"}
        self.client.history_error = True
        started = self.bridge.agent_run(
            "ses_1",
            "declared",
            None,
            "extract the profile",
            operation="profile.import",
            output_schema={
                "type": "object",
                "properties": {"status": {"const": "ok"}},
                "required": ["status"],
                "additionalProperties": False,
            },
        )

        events = list(self.bridge.session_events("ses_1"))
        record = self.bridge.agent._runs.get(started["run_id"])
        self.assertEqual(events[-1]["type"], "run.idle")
        self.assertEqual(record.status, RunStatus.COMPLETED)
        self.assertEqual(self.client.messages_calls, 0)
        self.assertEqual(
            self.bridge.agent._runs.artifact(started["run_id"], "agent.output"),
            '{"status": "ok"}',
        )
        history = self.bridge.session_history("ses_1")
        self.assertEqual(history[-1]["info"]["structured"], {"status": "ok"})
        self.assertEqual(self.client.messages_calls, 1)

    def test_permission_reply_is_validated_and_relayed(self):
        self.assertEqual(
            self.bridge.reply_permission("per_1", "once"),
            {"ok": True},
        )
        self.assertEqual(self.client.permission_reply, ("per_1", "once", None))
        with self.assertRaises(ValueError):
            self.bridge.reply_permission("per_1", "maybe")


class TestBrowserAgentScript(unittest.TestCase):
    def test_browser_agent_is_valid_python(self):
        # Guards the planned extract-to-file refactor: the script must keep parsing.
        compile(native_bridge_mod._BROWSER_AGENT, "<browser_agent>", "exec")

    def test_browser_agent_declares_control_endpoints(self):
        for ep in ("/navigate", "/focus", "/detect-fields", "/scrape",
                   "/check-google-login", "/stop"):
            self.assertIn(ep, native_bridge_mod._BROWSER_AGENT, ep)


class TestStorage(BridgeTestBase):
    def test_write_read_roundtrip(self):
        res = self.bridge.workspace_write("profile/profile.json", '{"x":1}')
        self.assertTrue(res["ok"])
        got = self.bridge.workspace_read("profile/profile.json")
        self.assertEqual(got["content"], '{"x":1}')

    def test_read_missing_returns_error(self):
        got = self.bridge.workspace_read("profile/nope.json")
        self.assertIn("error", got)
        self.assertNotIn("content", got)

    def test_delete(self):
        self.bridge.workspace_write("jobs/jobs.json", "[]")
        self.assertTrue(self.bridge.workspace_delete("jobs/jobs.json")["ok"])
        self.assertIn("error", self.bridge.workspace_read("jobs/jobs.json"))

    def test_list_dir_only_surfaces_text_files(self):
        self.bridge.workspace_write("documents/a.md", "hi")
        self.bridge.workspace_write("documents/b.txt", "yo")
        self.bridge.workspace_write("documents/c.json", "{}")
        names = {f["name"] for f in self.bridge.workspace_list("documents")}
        self.assertEqual(names, {"a.md", "b.txt", "c.json"})

    def test_traversal_blocked(self):
        with self.assertRaises(ValueError):
            self.bridge.workspace_write("../escape.txt", "x")


class TestBrowserProfileStatus(BridgeTestBase):
    def _meta_path(self) -> Path:
        return self.workspace / "browser-profile" / "profile-meta.json"

    def test_absent_profile(self):
        self.assertEqual(self.bridge.browser_get_profile_status(), {"exists": False})

    def test_valid_profile(self):
        self._meta_path().parent.mkdir(parents=True, exist_ok=True)
        self._meta_path().write_text(
            json.dumps({"google_email": "a@b.com", "setup_date": "2026-01-01"}),
            encoding="utf-8",
        )
        st = self.bridge.browser_get_profile_status()
        self.assertEqual(st["exists"], True)
        self.assertEqual(st["google_email"], "a@b.com")
        self.assertEqual(st["setup_date"], "2026-01-01")

    def test_corrupt_profile_reports_absent(self):
        # Current behavior: unreadable meta is swallowed and treated as absent.
        self._meta_path().parent.mkdir(parents=True, exist_ok=True)
        self._meta_path().write_text("{not json", encoding="utf-8")
        self.assertEqual(self.bridge.browser_get_profile_status(), {"exists": False})


class TestBrowserReset(BridgeTestBase):
    def test_reset_recreates_dir_with_gitkeep(self):
        pdir = self.workspace / "browser-profile"
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / "profile-meta.json").write_text("{}", encoding="utf-8")
        (pdir / "Cookies").write_text("secret", encoding="utf-8")
        res = self.bridge.browser_reset_profile()
        self.assertTrue(res["ok"])
        self.assertTrue(pdir.is_dir())
        self.assertTrue((pdir / ".gitkeep").exists())
        self.assertFalse((pdir / "profile-meta.json").exists())
        self.assertFalse((pdir / "Cookies").exists())


class TestBrowserGuards(BridgeTestBase):
    def test_detect_fields_without_browser(self):
        res = self.bridge.browser_detect_fields()
        self.assertFalse(res["ok"])
        self.assertIn("not open", res["error"].lower())

    def test_check_google_login_without_browser(self):
        res = self.bridge.browser_check_google_login()
        self.assertFalse(res["ok"])
        self.assertIn("not open", res["error"].lower())

    def test_scrape_empty_url_is_rejected(self):
        # Guards the cheap path: no URL must fail fast without spawning Chromium.
        res = self.bridge.browser_scrape("   ")
        self.assertFalse(res["ok"])
        self.assertIn("no url", res["error"].lower())


class TestServerRestartMethods(BridgeTestBase):
    """The three provider methods share a stop/start/new-port pattern (refactor #2)."""

    def test_save_provider_key_restarts_and_returns_port(self):
        opencode_bridge_mod.providers.save_key = lambda home, pid, key: None
        before = self.server.port
        res = self.bridge.save_provider_key("anthropic", "sk-test")
        self.assertTrue(res["ok"])
        self.assertEqual(self.server.stops, 1)
        self.assertEqual(self.server.starts, 1)
        self.assertEqual(res["port"], before + 1)

    def test_remove_provider_key_restarts(self):
        opencode_bridge_mod.providers.remove_key = lambda home, pid: None
        res = self.bridge.remove_provider_key("anthropic")
        self.assertTrue(res["ok"])
        self.assertEqual((self.server.stops, self.server.starts), (1, 1))

    def test_set_default_model_returns_model_and_port(self):
        opencode_bridge_mod.providers.set_default_model = lambda root, pid, mid: {"model": f"{pid}/{mid}"}
        res = self.bridge.set_default_model("anthropic", "claude")
        self.assertTrue(res["ok"])
        self.assertEqual(res["model"], "anthropic/claude")
        self.assertEqual(res["port"], self.server.port)

    def test_save_provider_key_error_is_reported(self):
        def boom(*a, **k):
            raise RuntimeError("disk full")
        opencode_bridge_mod.providers.save_key = boom
        res = self.bridge.save_provider_key("anthropic", "sk")
        self.assertFalse(res["ok"])
        self.assertIn("disk full", res["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
