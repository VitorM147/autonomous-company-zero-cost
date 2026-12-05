"""Plugin manifests. Installing a plugin never grants a red action."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
from sqlalchemy.orm import Session

from company_os.engine import EngineError
from company_os.models import PluginRecord
from company_os.policy import RED_ACTIONS

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "plugin-manifest.schema.json"


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def validate_manifest(manifest: dict) -> None:
    jsonschema.validate(manifest, load_schema())
    requested = set(manifest.get("permissions") or [])
    blocked = requested & set(RED_ACTIONS)
    if blocked:
        raise EngineError(
            "plugin pede permissão vermelha, que só o presidente concede por aprovação: "
            + ", ".join(sorted(blocked))
        )


def install_plugin(session: Session, manifest: dict, *, actor: str) -> PluginRecord:
    if not actor.startswith("owner"):
        raise EngineError("só o presidente instala plugin")
    validate_manifest(manifest)
    identity = manifest["identity"]
    record = session.get(PluginRecord, identity)
    if record is None:
        record = PluginRecord(id=identity, version=manifest["version"], manifest=manifest, installed=True)
        session.add(record)
    else:
        record.version = manifest["version"]
        record.manifest = manifest
        record.installed = True
    return record


def remove_plugin(session: Session, plugin_id: str, *, actor: str) -> None:
    if not actor.startswith("owner"):
        raise EngineError("só o presidente remove plugin")
    record = session.get(PluginRecord, plugin_id)
    if record is None:
        raise EngineError("plugin não instalado")
    record.installed = False
