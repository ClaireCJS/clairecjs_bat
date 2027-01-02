"""Unit tests for google_home_cli (offline, mocked Google API calls)."""

from __future__ import annotations

from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from google_home_cli.assistant import (
    AssistantError,
    AssistantResult,
    extract_text_from_html,
    send_command,
)
from google_home_cli.auth import AuthError, load_credentials
from google_home_cli.cli import main
from google_home_cli.logging_utils import (
    append_log_entry,
    monthly_log_path,
    monthly_text_log_path,
)


class LoggingTests(unittest.TestCase):
    def test_error_entry_writes_to_text_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            when = datetime(2027, 1, 2, 8, 10, tzinfo=timezone.utc)
            append_log_entry(
                log_dir,
                {
                    "query": "turn on lights",
                    "status": "error",
                    "exit_code": 1,
                    "duration_ms": 42,
                    "response_text": None,
                    "error": "line1\nline2",
                    "lang": "en-US",
                },
                when=when,
            )
            text_content = monthly_text_log_path(log_dir, when).read_text(encoding="utf-8")
            self.assertIn("ERROR (exit=1, 42ms, lang=en-US)", text_content)
            self.assertIn("Error:\n  line1\n  line2", text_content)

    def test_monthly_log_path_format(self) -> None:
        when = datetime(2027, 1, 2, 5, 50, tzinfo=timezone.utc)
        path = monthly_log_path(Path(r"C:\logs\google_home_cli"), when)
        self.assertEqual(path.name, "google_home_cli_2027-01.jsonl")

    def test_append_creates_directory_and_writes_utf8_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "nested" / "logs"
            when = datetime(2027, 1, 2, 5, 50, tzinfo=timezone.utc)
            out = append_log_entry(
                log_dir,
                {"query": "turn on café lights", "status": "ok", "response_text": "Sure!"},
                when=when,
            )
            append_log_entry(
                log_dir,
                {"query": "turn off café lights", "status": "ok", "response_text": "Done."},
                when=when,
            )
            lines = out.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            first = json.loads(lines[0])
            self.assertEqual(first["query"], "turn on café lights")
            self.assertEqual(first["status"], "ok")
            self.assertIn("timestamp", first)

            text_log = monthly_text_log_path(log_dir, when)
            self.assertTrue(text_log.exists())
            text_content = text_log.read_text(encoding="utf-8")
            self.assertIn("OK", text_content)
            self.assertIn("Query: turn on café lights", text_content)
            self.assertIn("Sure!", text_content)
            self.assertIn("Done.", text_content)


class AuthTests(unittest.TestCase):
    def test_missing_credentials_raises_auth_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does_not_exist.json"
            with self.assertRaises(AuthError) as ctx:
                load_credentials(missing)
            self.assertIn("--auth", str(ctx.exception))

    def test_expired_credentials_refresh_and_save(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            creds_path = Path(tmp) / "credentials.json"
            creds_path.write_text(
                json.dumps(
                    {
                        "token": "old",
                        "refresh_token": "r123",
                        "client_id": "cid",
                        "client_secret": "csec",
                        "token_uri": "https://oauth2.googleapis.com/token",
                    }
                ),
                encoding="utf-8",
            )
            fake_creds = mock.Mock()
            fake_creds.valid = False
            fake_creds.refresh_token = "r123"
            fake_creds.to_json.return_value = json.dumps({"token": "new", "refresh_token": "r123"})

            with mock.patch(
                "google.oauth2.credentials.Credentials.from_authorized_user_info",
                return_value=fake_creds,
            ):
                result = load_credentials(creds_path)

            self.assertIs(result, fake_creds)
            fake_creds.refresh.assert_called_once()
            saved = json.loads(creds_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["token"], "new")


class AssistantTests(unittest.TestCase):
    def test_send_command_decodes_html_and_passes_options(self) -> None:
        fake_assistant = mock.MagicMock()
        fake_assistant.__enter__.return_value = fake_assistant
        fake_assistant.assist.return_value = ("Sure, turning on two lights.", b"<html>ok</html>", b"")

        fake_cls = mock.MagicMock(return_value=fake_assistant)
        fake_gassist = SimpleNamespace(TextAssistant=fake_cls)
        fake_grpc = SimpleNamespace(RpcError=type("FakeRpcError", (Exception,), {}))

        with mock.patch.dict(sys.modules, {"gassist_text": fake_gassist, "grpc": fake_grpc}):
            result = send_command(
                object(),
                "turn on the bedroom lights",
                language_code="en-US",
                device_model_id="my-model",
                device_id="my-device",
            )

        fake_cls.assert_called_once()
        _, kwargs = fake_cls.call_args
        self.assertEqual(kwargs["language_code"], "en-US")
        self.assertEqual(kwargs["device_model_id"], "my-model")
        self.assertEqual(kwargs["device_id"], "my-device")
        self.assertTrue(kwargs["display"])
        self.assertFalse(kwargs["audio_out"])
        self.assertEqual(result.text, "Sure, turning on two lights.")
        self.assertEqual(result.html, "<html>ok</html>")
        self.assertEqual(result.audio_bytes, 0)

    def test_extract_text_from_html_strips_style_and_script(self) -> None:
        html = (
            "<html><head><style>.a{color:red}</style></head>"
            "<script>var x=1;</script>"
            "<body><div>Lincolnia, VA / Local Time</div>"
            "<div>6:17\u202fAM</div>"
            "<div>Saturday, January 2, 2027</div></body></html>"
        )
        self.assertEqual(
            extract_text_from_html(html),
            "Lincolnia, VA / Local Time\n6:17 AM\nSaturday, January 2, 2027",
        )

    def test_send_command_falls_back_to_html_text_when_supplemental_text_empty(self) -> None:
        fake_assistant = mock.MagicMock()
        fake_assistant.__enter__.return_value = fake_assistant
        fake_assistant.assist.return_value = (None, b"<html><style>x{}</style><div>Lights on</div></html>", b"")

        fake_gassist = SimpleNamespace(TextAssistant=mock.MagicMock(return_value=fake_assistant))
        fake_grpc = SimpleNamespace(RpcError=type("FakeRpcError", (Exception,), {}))

        with mock.patch.dict(sys.modules, {"gassist_text": fake_gassist, "grpc": fake_grpc}):
            result = send_command(object(), "turn on lights")

        self.assertEqual(result.text, "Lights on")

    def test_send_command_wraps_grpc_error(self) -> None:
        class FakeRpcError(Exception):
            def code(self) -> str:
                return "UNAVAILABLE"

            def details(self) -> str:
                return "backend down"

        fake_assistant = mock.MagicMock()
        fake_assistant.__enter__.return_value = fake_assistant
        fake_assistant.assist.side_effect = FakeRpcError("boom")

        fake_gassist = SimpleNamespace(TextAssistant=mock.MagicMock(return_value=fake_assistant))
        fake_grpc = SimpleNamespace(RpcError=FakeRpcError)

        with mock.patch.dict(sys.modules, {"gassist_text": fake_gassist, "grpc": fake_grpc}):
            with self.assertRaises(AssistantError) as ctx:
                send_command(object(), "turn on lights")
            self.assertIn("UNAVAILABLE", str(ctx.exception))


class CliTests(unittest.TestCase):
    def test_dry_run_joins_unquoted_words_without_logging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            stdout = io.StringIO()
            with mock.patch("sys.stdout", stdout):
                rc = main(["--dry-run", "--log-dir", str(log_dir), "turn", "on", "the", "bedroom", "lights"])
            self.assertEqual(rc, 0)
            self.assertIn("turn on the bedroom lights", stdout.getvalue())
            self.assertFalse(log_dir.exists())

    def test_missing_query_returns_exit_2(self) -> None:
        stderr = io.StringIO()
        with mock.patch("sys.stderr", stderr):
            rc = main([])
        self.assertEqual(rc, 2)
        self.assertIn("provide a command", stderr.getvalue())

    def test_success_prints_response_and_logs_monthly_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            stdout = io.StringIO()
            with (
                mock.patch("google_home_cli.cli.load_credentials", return_value=object()),
                mock.patch(
                    "google_home_cli.cli.send_command",
                    return_value=AssistantResult(text="Lights are on.", html="<b>ok</b>", audio_bytes=0),
                ),
                mock.patch("sys.stdout", stdout),
            ):
                rc = main(["--log-dir", str(log_dir), "turn", "on", "lights"])

            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "Lights are on.")
            files = list(log_dir.glob("google_home_cli_*.jsonl"))
            self.assertEqual(len(files), 1)
            entry = json.loads(files[0].read_text(encoding="utf-8").strip())
            self.assertEqual(entry["status"], "ok")
            self.assertEqual(entry["exit_code"], 0)
            self.assertEqual(entry["query"], "turn on lights")
            self.assertEqual(entry["response_text"], "Lights are on.")
            self.assertEqual(entry["response_html_bytes"], len(b"<b>ok</b>"))
            self.assertNotIn("response_html", entry)

    def test_empty_response_prints_fallback_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            stdout = io.StringIO()
            with (
                mock.patch("google_home_cli.cli.load_credentials", return_value=object()),
                mock.patch(
                    "google_home_cli.cli.send_command",
                    return_value=AssistantResult(text=None, html=None, audio_bytes=0),
                ),
                mock.patch("sys.stdout", stdout),
            ):
                rc = main(["--log-dir", str(log_dir), "turn", "off", "lights"])

            self.assertEqual(rc, 0)
            self.assertEqual(stdout.getvalue().strip(), "[ok - no text response returned]")

    def test_assistant_error_logs_and_returns_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp) / "logs"
            stderr = io.StringIO()
            with (
                mock.patch("google_home_cli.cli.load_credentials", return_value=object()),
                mock.patch(
                    "google_home_cli.cli.send_command",
                    side_effect=AssistantError("boom"),
                ),
                mock.patch("sys.stderr", stderr),
            ):
                rc = main(["--log-dir", str(log_dir), "turn", "on", "lights"])

            self.assertEqual(rc, 1)
            self.assertIn("boom", stderr.getvalue())
            files = list(log_dir.glob("google_home_cli_*.jsonl"))
            self.assertEqual(len(files), 1)
            entry = json.loads(files[0].read_text(encoding="utf-8").strip())
            self.assertEqual(entry["status"], "error")
            self.assertEqual(entry["exit_code"], 1)
            self.assertEqual(entry["error"], "boom")


if __name__ == "__main__":
    unittest.main()
