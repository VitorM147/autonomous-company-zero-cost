from fastapi.testclient import TestClient

from company_os.app import app
from company_os.plugins import EngineError, install_plugin, validate_manifest


def test_health_office_and_approval_gate(db):
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["ok"] is True
        office = client.get("/api/office")
        assert office.status_code == 200
        assert len(office.json()["agents"]) == 13
        assert all(card["last_run"] is None for card in office.json()["agents"])
        page = client.get("/")
        assert page.status_code == 200
        assert "sem execução registrada" in page.text
        assert "sem animação" in page.text.lower() or "Sem animação" in page.text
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
        rules = client.post("/api/governance/financial-rules")
        assert rules.status_code == 403
        forbidden = client.post(
            "/api/agents/ceo/tools",
            json={"actor": "agent:ceo", "tools": ["spend"]},
        )
        assert forbidden.status_code == 403
        approvals = client.get("/approvals")
        assert approvals.status_code == 200
        assert "spending" in approvals.text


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
