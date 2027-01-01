"""Envio autenticado de capturas para a plataforma web (PL-13).

- Usa só a chave pública e a sessão da própria pessoa; o banco aplica as regras de acesso.
- A senha é pedida no terminal e, como a sessão, fica só na memória.
- Só sai o JSON do contrato, que não tem campo para imagem nem vídeo.
- Reenviar a mesma captura para a mesma avaliação não duplica.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

# Abaixo dos 64 KiB do banco, que mede o texto do jsonb com espaços. Igual ao site.
MAX_PAYLOAD_BYTES = 56 * 1024
TIMEOUT_S = 15.0
UUID_RE = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.IGNORECASE)

Transport = Callable[[urllib.request.Request, float], tuple[int, str]]


class UploadError(RuntimeError):
    """Falha com mensagem pronta para mostrar à pessoa."""


@dataclass(frozen=True)
class Session:
    access_token: str
    user_id: str


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Seguir um redirecionamento poderia levar a sessão para outro endereço."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def _send(request: urllib.request.Request, timeout_s: float) -> tuple[int, str]:
    try:
        with urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout_s) as response:
            return int(response.status), response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read().decode("utf-8", errors="replace")
    except OSError as exc:
        raise UploadError("Não foi possível falar com o servidor. Confira a internet e o endereço.") from exc


def _is_secret_key(key: str) -> bool:
    if key.startswith("sb_secret_"):
        return True
    parts = key.split(".")
    if len(parts) != 3:
        return False
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except (binascii.Error, ValueError):
        return False
    return isinstance(claims, dict) and claims.get("role") == "service_role"


def parse_assessment_id(text: str) -> str:
    """Aceita o código da avaliação ou o endereço dela no site."""
    found = UUID_RE.findall(text)
    if len(found) != 1:
        raise UploadError("Avaliação inválida: cole o endereço dela no site ou o código.")
    return found[0].lower()


def build_row(payload: Mapping[str, Any], assessment_id: str) -> dict[str, Any]:
    """Liga a captura à avaliação. `payload` já deve ter passado no contrato."""
    linked = {**payload, "assessment_id": assessment_id}
    size = len(json.dumps(linked, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    if size > MAX_PAYLOAD_BYTES:
        raise UploadError("A captura é maior que o limite aceito.")
    columns = ("client_capture_id", "view_type", "captured_at", "schema_version", "protocol_version")
    return {"assessment_id": assessment_id, **{c: linked[c] for c in columns}, "payload": linked}


class PlatformClient:
    def __init__(self, url: str, publishable_key: str, transport: Transport = _send) -> None:
        parts = urllib.parse.urlsplit(url.strip())
        local = parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
        if not parts.hostname or not (parts.scheme == "https" or local):
            raise UploadError("O endereço do servidor deve começar com https://.")
        if not publishable_key:
            raise UploadError("Falta a chave pública do servidor.")
        if _is_secret_key(publishable_key):
            raise UploadError("Essa é uma chave secreta. Use a chave pública (sb_publishable_...).")
        self._base = f"{parts.scheme}://{parts.netloc}"
        self._key = publishable_key
        self._transport = transport

    def _post(
        self, path: str, body: Any, session: Session | None = None, prefer: str | None = None
    ) -> tuple[int, Any]:
        headers = {"Content-Type": "application/json", "apikey": self._key}
        if session:
            headers["Authorization"] = f"Bearer {session.access_token}"
        if prefer:
            headers["Prefer"] = prefer
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(self._base + path, data=data, method="POST", headers=headers)
        status, text = self._transport(request, TIMEOUT_S)
        try:
            return status, json.loads(text) if text else None
        except ValueError:
            return status, None

    def sign_in(self, email: str, password: str) -> Session:
        status, data = self._post(
            "/auth/v1/token?grant_type=password", {"email": email, "password": password}
        )
        data = data if isinstance(data, dict) else {}
        if status == 200:
            try:
                return Session(data["access_token"], data["user"]["id"])
            except (KeyError, TypeError) as exc:
                raise UploadError("O servidor respondeu de um jeito inesperado ao login.") from exc
        code = data.get("error_code")
        if code == "invalid_credentials":
            raise UploadError("E-mail ou senha incorretos.")
        if code == "email_not_confirmed":
            raise UploadError("Confirme o e-mail pelo link que enviamos antes de entrar.")
        if status == 429:
            raise UploadError("Muitas tentativas. Espere alguns minutos e tente de novo.")
        raise UploadError(f"Não foi possível entrar (HTTP {status}).")

    def sign_out(self, session: Session) -> None:
        """Encerra esta sessão. Se falhar, ela expira sozinha."""
        try:
            self._post("/auth/v1/logout?scope=local", {}, session)
        except UploadError:
            pass

    def create_assessment(self, session: Session, label: str) -> str:
        status, data = self._post(
            "/rest/v1/assessments?select=id",
            {"user_id": session.user_id, "label": label},
            session,
            "return=representation",
        )
        if status == 201 and isinstance(data, list) and len(data) == 1:
            return str(data[0]["id"])
        raise UploadError(_refusal(status, data))

    def upload(self, session: Session, assessment_id: str, payload: Mapping[str, Any]) -> bool:
        """Devolve `False` se a captura já estava na avaliação."""
        status, data = self._post(
            "/rest/v1/assessment_views?on_conflict=assessment_id,client_capture_id&select=id",
            build_row(payload, assessment_id),
            session,
            # Com `ignore-duplicates`, a repetida volta como lista vazia, não como erro 409.
            "resolution=ignore-duplicates,return=representation",
        )
        if status in (200, 201) and isinstance(data, list):
            return len(data) == 1
        raise UploadError(_refusal(status, data))


def _refusal(status: int, data: Any) -> str:
    code = data.get("code") if isinstance(data, dict) else None
    if status == 401:
        return "A sessão expirou. Rode o comando de novo."
    if status == 403 or code == "42501":
        return "Essa avaliação não existe ou não é da sua conta."
    if code == "23514":
        return "O servidor recusou a captura por não seguir o contrato."
    return f"O servidor recusou o envio (HTTP {status})."
