from fastapi.testclient import TestClient

from company_os.app import app
from company_os.auth import csrf_token, token_matches
from company_os.plugins import EngineError, install_plugin, validate_manifest

PAGES = ("/", "/tasks", "/approvals", "/pipeline", "/audit", "/usage")


def test_token_compare_does_not_depend_on_length():
    assert token_matches("x") is False
    assert token_matches("test-owner-token") is True
    assert token_matches("test-owner-token ") is True
    assert token_matches("test-owner-token-extra") is False


def test_health_is_public_and_internal_views_require_auth(db):
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["ok"] is True
        assert health.json()["provider_mode"] == "mock"
        assert health.json()["simulated"] is True
        assert health.json()["worker_enabled"] is False
        assert "entrega comercial" in health.json()["provider_notice"]
        assert client.get("/static/office.css").status_code == 200

        assert client.get("/api/office").status_code == 401
        assert client.get("/api/office?token=test-owner-token").status_code == 401
        for path in PAGES:
            page = client.get(path, follow_redirects=False)
            assert page.status_code == 303, path
            assert page.headers["location"].startswith("/login")

        created = client.post(
            "/tasks",
            data={
                "token": "test-owner-token",
                "title": "Gasto bloqueado",
                "body": "não pagar",
                "action_type": "spending",
                "assignee_id": "cfo",
                "project_key": "finance",
            },
            follow_redirects=False,
        )
        assert created.status_code == 303
        denied = client.post("/tick", data={"token": "wrong"}, follow_redirects=False)
        assert denied.status_code == 401
        ticked = client.post("/tick", data={"token": "test-owner-token"}, follow_redirects=False)
        assert ticked.status_code == 303
        bearer = client.post(
            "/tick",
            headers={"Authorization": "Bearer test-owner-token"},
            follow_redirects=False,
        )
        assert bearer.status_code == 303
        rules = client.post("/api/governance/financial-rules")
        assert rules.status_code == 403
        forbidden = client.post(
            "/api/agents/ceo/tools",
            json={"actor": "agent:ceo", "tools": ["spend"]},
        )
        assert forbidden.status_code == 403

        logged = client.post(
            "/login",
            data={"token": "test-owner-token", "next": "/approvals"},
            follow_redirects=False,
        )
        assert logged.status_code == 303
        assert logged.headers["location"] == "/approvals"
        cookie = logged.headers["set-cookie"].lower()
        assert "company_os_session=" in cookie
        assert "httponly" in cookie
        assert "samesite=strict" in cookie

        approvals = client.get("/approvals")
        assert approvals.status_code == 200
        assert "spending" in approvals.text
        office = client.get("/api/office")
        assert office.status_code == 200
        assert len(office.json()["agents"]) == 13
        page = client.get("/")
        assert page.status_code == 200
        assert "sem execução registrada" in page.text
        assert "entrega comercial" in page.text
        assert "simulado" in page.text.lower()
        assert "sem animação" in page.text.lower() or "Sem animação" in page.text

        missing_csrf = client.post("/tick", follow_redirects=False)
        assert missing_csrf.status_code == 403
        with_csrf = client.post("/tick", data={"csrf_token": csrf_token()}, follow_redirects=False)
        assert with_csrf.status_code == 303

        hijack = client.post(
            "/login",
            data={"token": "test-owner-token", "next": "https://example.invalid/phish"},
            follow_redirects=False,
        )
        assert hijack.headers["location"] == "/"


def test_bearer_reads_the_office(db):
    with TestClient(app) as client:
        denied = client.get("/api/office", headers={"Authorization": "Bearer wrong"})
        assert denied.status_code == 401
        allowed = client.get("/api/office", headers={"Authorization": "Bearer test-owner-token"})
        assert allowed.status_code == 200
        assert allowed.json()["provider_mode"] == "mock"


def test_logout_clears_the_cookie(db):
    with TestClient(app) as client:
        client.post("/login", data={"token": "test-owner-token"}, follow_redirects=False)
        left = client.post("/logout", data={"csrf_token": csrf_token()}, follow_redirects=False)
        assert left.status_code == 303
        assert "company_os_session=" in left.headers["set-cookie"].lower()
        assert client.get("/", follow_redirects=False).status_code == 303


def test_plugin_rejects_red_permission():
    bad = {
        "identity": "spend",
        "version": "0.0.1",
        "dependencies": [],
        "permissions": ["spending"],
        "tools": [],
        "events": [],
        "limits": {"max_runtime_seconds": 10, "network": "none"},
        "costs": {"brl_per_run": "0", "billing": "forbidden"},
        "install": {"summary": "não", "runs_commands": False},
        "remove": {"summary": "não"},
        "security": {
            "may_read_secrets": False,
            "may_change_policy": False,
            "treats_web_as_untrusted": True,
        },
    }
    try:
        validate_manifest(bad)
        raised = False
    except EngineError:
        raised = True
    assert raised


def test_owner_installs_safe_plugin(db):
    manifest = {
        "identity": "notes",
        "version": "0.1.0",
        "dependencies": [],
        "permissions": ["docs"],
        "tools": ["read_knowledge"],
        "events": ["task_done"],
        "limits": {"max_runtime_seconds": 15, "network": "none"},
        "costs": {"brl_per_run": "0", "billing": "none"},
        "install": {"summary": "só registra", "runs_commands": False},
        "remove": {"summary": "desmarca"},
        "security": {
            "may_read_secrets": False,
            "may_change_policy": False,
            "treats_web_as_untrusted": True,
        },
    }
    record = install_plugin(db, manifest, actor="owner")
    assert record.installed is True
    try:
        install_plugin(db, manifest, actor="agent:ceo")
        raised = False
    except EngineError:
        raised = True
    assert raised
