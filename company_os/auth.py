"""Owner authentication for the office and the API.

Browsers send an HttpOnly SameSite=Strict cookie set by POST /login.
Mutating browser requests also send csrf_token. API clients send
Authorization: Bearer, or the historical form field `token` (POST /tick).
"""

from __future__ import annotations

import hashlib
import hmac
import html
from urllib.parse import quote

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from company_os.config import settings

SESSION_COOKIE = "company_os_session"
SESSION_MAX_AGE = 7 * 24 * 60 * 60
_CSRF_MESSAGE = b"company-os-csrf-v1"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def token_matches(candidate: str | None) -> bool:
    """Constant-time compare of SHA-256 digests.

    Hashing first keeps a different length from skipping the secret compare.
    The attacker already chose the candidate length; the digest compare does
    not reveal the stored token.
    """
    presented = "" if candidate is None else candidate.strip()
    got = hashlib.sha256(presented.encode("utf-8")).digest()
    expected = hashlib.sha256(settings.owner_token.encode("utf-8")).digest()
    return hmac.compare_digest(got, expected)


def csrf_token() -> str:
    return hmac.new(settings.owner_token.encode("utf-8"), _CSRF_MESSAGE, hashlib.sha256).hexdigest()


def csrf_matches(candidate: str | None) -> bool:
    presented = "" if candidate is None else candidate.strip()
    got = hashlib.sha256(presented.encode("utf-8")).digest()
    expected = hashlib.sha256(csrf_token().encode("utf-8")).digest()
    return hmac.compare_digest(got, expected)


def safe_next(value: str | None) -> str:
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/"
    if "://" in value:
        return "/"
    return value


def attach_session_cookie(response: Response) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=settings.owner_token,
        max_age=SESSION_MAX_AGE,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


def bearer_token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if len(header) < 7 or header[:7].lower() != "bearer ":
        return None
    return header[7:].strip()


def owner_request_ok(request: Request, body_token: str = "") -> bool:
    """Used by the tool route, which is not behind the page middleware."""
    if body_token and token_matches(body_token):
        return True
    presented = bearer_token(request)
    if presented is not None and token_matches(presented):
        return True
    if token_matches(request.cookies.get(SESSION_COOKIE)):
        return csrf_matches(request.headers.get("x-csrf-token"))
    return False


def _is_public(path: str, method: str) -> bool:
    if path in {"/health", "/login"} or path.startswith("/static/") or path == "/static":
        return True
    # Refusal only. The body is a fixed 403 and does not read the office.
    if path == "/api/governance/financial-rules":
        return True
    # Agent self-modification is rejected with 403 inside the handler.
    if method == "POST" and path.startswith("/api/agents/") and path.endswith("/tools"):
        parts = [part for part in path.split("/") if part]
        return len(parts) == 4 and parts[0] == "api" and parts[1] == "agents" and parts[3] == "tools"
    return False


def _wants_login_redirect(request: Request) -> bool:
    if request.method not in {"GET", "HEAD"}:
        return False
    if request.url.path.startswith("/api/"):
        return False
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return False
    return True


def _denied(request: Request, status: int, detail: str) -> Response:
    if status == 401 and _wants_login_redirect(request):
        target = "/login?next=" + quote(request.url.path, safe="/")
        return RedirectResponse(target, status_code=303)
    accept = request.headers.get("accept", "")
    if request.url.path.startswith("/api/") or ("application/json" in accept and "text/html" not in accept):
        return JSONResponse({"error": detail}, status_code=status)
    escaped = html.escape(detail)
    page = (
        "<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
        f"<title>{status}</title></head><body><h1>{status}</h1><p>{escaped}</p>"
        "<p><a href=\"/login\">Entrar</a></p></body></html>"
    )
    return HTMLResponse(page, status_code=status)


def _as_text(value: object) -> str:
    return value if isinstance(value, str) else ""


async def _body_secrets(request: Request) -> tuple[str, str]:
    ctype = request.headers.get("content-type", "")
    try:
        if "application/json" in ctype:
            payload = await request.json()
            if isinstance(payload, dict):
                return _as_text(payload.get("token")), _as_text(payload.get("csrf_token"))
            return "", ""
        if "application/x-www-form-urlencoded" in ctype or "multipart/form-data" in ctype:
            form = await request.form()
            return _as_text(form.get("token")), _as_text(form.get("csrf_token"))
    except Exception:
        return "", ""
    return "", ""


async def authenticate(request: Request) -> str:
    """Return ok, csrf, or anonymous."""
    presented = bearer_token(request)
    if presented is not None:
        return "ok" if token_matches(presented) else "anonymous"
    form_token = ""
    form_csrf = ""
    if request.method not in _SAFE_METHODS:
        form_token, form_csrf = await _body_secrets(request)
        if form_token:
            return "ok" if token_matches(form_token) else "anonymous"
    if token_matches(request.cookies.get(SESSION_COOKIE)):
        if request.method in _SAFE_METHODS:
            return "ok"
        header_csrf = request.headers.get("x-csrf-token", "")
        if csrf_matches(form_csrf) or csrf_matches(header_csrf):
            return "ok"
        return "csrf"
    return "anonymous"


async def _read_body(receive) -> bytes | None:
    chunks: list[bytes] = []
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return None
        if message["type"] != "http.request":
            continue
        chunks.append(message.get("body", b""))
        if not message.get("more_body", False):
            return b"".join(chunks)


def _replay(body: bytes):
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    return receive


class OwnerAuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        body = await _read_body(receive)
        if body is None:
            return
        request = Request(scope, _replay(body))
        if _is_public(request.url.path, request.method):
            await self.app(scope, _replay(body), send)
            return
        decision = await authenticate(Request(scope, _replay(body)))
        if decision == "ok":
            await self.app(scope, _replay(body), send)
            return
        if decision == "csrf":
            response = _denied(request, 403, "Pedido recusado: falta o token CSRF.")
        else:
            response = _denied(request, 401, "Autenticação do presidente necessária.")
        await response(scope, _replay(body), send)
