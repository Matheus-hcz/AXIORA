"""Testes unitários do envio autenticado (PL-13). O envio real é coberto em `web/app/e2e`."""

import base64
import json
import pathlib
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from posturalab.cli import build_synthetic_payload, main
from posturalab.integration.uploader import (
    PlatformClient,
    Session,
    UploadError,
    build_row,
    parse_assessment_id,
)

ASSESSMENT = "b1f5f5e2-efbb-4c11-9c55-17d315110111"
URL = "https://example.supabase.co"
LOGIN = (200, json.dumps({"access_token": "jwt-123", "user": {"id": "user-1"}}))


class FakeServer:
    """Responde em ordem e guarda os pedidos recebidos."""

    def __init__(self, *responses: tuple[int, str]) -> None:
        self.responses = list(responses)
        self.requests: list = []

    def __call__(self, request, timeout_s):
        self.requests.append(request)
        return self.responses.pop(0)


class TestClient(unittest.TestCase):
    session = Session("jwt-123", "user-1")

    def upload(self, *responses: tuple[int, str]):
        server = FakeServer(*responses)
        client = PlatformClient(URL, "sb_publishable_x", server)
        return client.upload(self.session, ASSESSMENT, build_synthetic_payload("frontal")), server

    def test_links_the_capture_to_the_assessment(self) -> None:
        payload = build_synthetic_payload("frontal")
        self.assertIsNone(payload["assessment_id"])
        row = build_row(payload, ASSESSMENT)
        self.assertEqual(row["payload"]["assessment_id"], ASSESSMENT)
        self.assertEqual(row["client_capture_id"], payload["client_capture_id"])
        self.assertIsNone(payload["assessment_id"])

    def test_tells_new_from_repeated(self) -> None:
        added, server = self.upload((201, '[{"id":"x"}]'))
        self.assertTrue(added)
        self.assertEqual(server.requests[0].get_header("Authorization"), "Bearer jwt-123")
        added, _ = self.upload((200, "[]"))
        self.assertFalse(added)

    def test_explains_refusals(self) -> None:
        for response, text in [
            ((401, "{}"), "expirou"),
            ((403, '{"code":"42501"}'), "não é da sua conta"),
            ((400, '{"code":"23514"}'), "contrato"),
            ((502, "<html>"), "HTTP 502"),
        ]:
            with self.subTest(response), self.assertRaisesRegex(UploadError, text):
                self.upload(response)

    def test_rejects_oversized_capture(self) -> None:
        with self.assertRaisesRegex(UploadError, "limite"):
            build_row({**build_synthetic_payload("frontal"), "x": "y" * 60_000}, ASSESSMENT)

    def test_refuses_plain_http_and_secret_keys(self) -> None:
        claims = base64.urlsafe_b64encode(b'{"role":"service_role"}').decode().rstrip("=")
        for url, key in [
            ("http://example.com", "sb_publishable_x"),
            ("http://localhost.example.com", "sb_publishable_x"),
            ("example.com", "sb_publishable_x"),
            (URL, ""),
            (URL, "sb_secret_x"),
            (URL, f"a.{claims}.c"),
        ]:
            with self.subTest(url=url, key=key), self.assertRaises(UploadError):
                PlatformClient(url, key)
        PlatformClient("http://127.0.0.1:54321", "sb_publishable_x")

    def test_wrong_password(self) -> None:
        server = FakeServer((400, '{"error_code":"invalid_credentials"}'))
        with self.assertRaisesRegex(UploadError, "incorretos"):
            PlatformClient(URL, "sb_publishable_x", server).sign_in("a@example.com", "x")

    def test_accepts_address_or_code(self) -> None:
        for text in (ASSESSMENT, f"https://site.example/app/assessments/{ASSESSMENT}?x=1"):
            self.assertEqual(parse_assessment_id(text), ASSESSMENT)
        with self.assertRaises(UploadError):
            parse_assessment_id("P01")


class TestCommand(unittest.TestCase):
    def run_cli(self, args: list[str], server: FakeServer, env: dict[str, str] | None = None):
        out, err = StringIO(), StringIO()
        env = {"AXIORA_URL": URL, "AXIORA_KEY": "sb_publishable_x"} if env is None else env
        with (
            patch.dict("os.environ", env, clear=True),
            patch("posturalab.integration.uploader._send", server),
            patch("posturalab.cli.getpass.getpass", return_value="senha-teste-1"),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            return main(["upload", *args, "--email", "a@example.com"]), out.getvalue(), err.getvalue()

    def file(self, folder: str, name: str, **changes) -> str:
        path = pathlib.Path(folder) / name
        path.write_text(json.dumps({**build_synthetic_payload("frontal"), **changes}), encoding="utf-8")
        return str(path)

    def test_creates_assessment_and_sends_all_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            files = [self.file(tmp, "a.json"), self.file(tmp, "b.json")]
            server = FakeServer(
                LOGIN, (201, json.dumps([{"id": ASSESSMENT}])), (201, '[{"id":"x"}]'), (200, "[]"), (204, "")
            )
            code, out, _ = self.run_cli([*files, "--new", "P01"], server)
        self.assertEqual(code, 0)
        self.assertIn("a.json: enviada", out)
        self.assertIn("b.json: já estava lá", out)
        self.assertNotIn("senha-teste-1", out)
        self.assertTrue(server.requests[-1].full_url.endswith("/logout?scope=local"))

    def test_checks_every_file_before_signing_in(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            files = [self.file(tmp, "a.json"), self.file(tmp, "foto.json", image_base64="x")]
            server = FakeServer()
            code, _, err = self.run_cli([*files, "--assessment", ASSESSMENT], server)
        self.assertEqual(code, 1)
        self.assertIn("foto.json", err)
        self.assertEqual(server.requests, [])

    def test_one_refusal_does_not_stop_the_others(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            files = [self.file(tmp, "a.json"), self.file(tmp, "b.json")]
            server = FakeServer(LOGIN, (400, '{"code":"23514"}'), (201, '[{"id":"x"}]'), (204, ""))
            code, out, err = self.run_cli([*files, "--assessment", ASSESSMENT], server)
        self.assertEqual(code, 1)
        self.assertIn("a.json: O servidor recusou", err)
        self.assertIn("b.json: enviada", out)

    def test_needs_server_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            args = [self.file(tmp, "a.json"), "--new", "P01"]
            code, _, err = self.run_cli(args, FakeServer(), env={})
        self.assertEqual(code, 2)
        self.assertIn("AXIORA_URL", err)


if __name__ == "__main__":
    unittest.main()
