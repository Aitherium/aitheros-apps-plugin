"""Standalone unit tests for bundled bin/awnix-apps (zero external deps)."""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin" / "awnix-apps"


def _load_mod():
    loader = importlib.machinery.SourceFileLoader("awnix_apps_bundled", str(BIN))
    spec = importlib.util.spec_from_loader("awnix_apps_bundled", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def test_mcp_stdio_lists_all_9_tools():
    req = (
        '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n'
        '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}\n'
    )
    proc = subprocess.run(
        [sys.executable, str(BIN), "mcp-serve"],
        input=req,
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert lines[0]["result"]["serverInfo"]["name"] == "awnix-apps"
    names = {t["name"] for t in lines[1]["result"]["tools"]}
    assert names == {
        "apps_search",
        "apps_inspect",
        "apps_install",
        "apps_uninstall",
        "apps_launch",
        "apps_list",
        "apps_sync",
        "apps_update",
        "apps_wire",
    }


def test_high_risk_permission_parser():
    mod = _load_mod()
    sample = (
        "[Context]\n"
        "devices=all;\n"
        "filesystems=host;xdg-run/pipewire-0;\n"
        "[Session Bus Policy]\n"
        "org.freedesktop.Flatpak=talk\n"
    )
    res = mod._parse_sandbox_permissions(sample)
    risks = res["high_risk"]
    assert res["risk_level"] == "high"
    assert "filesystem=host" in risks
    assert "device=all" in risks
    assert "talk-name=org.freedesktop.Flatpak" in risks


def test_manifest_sync_dry_run(tmp_path, monkeypatch):
    mod = _load_mod()
    manifest = tmp_path / "apps-manifest.json"
    manifest.write_text(
        json.dumps({"version": 1, "flatpaks": ["com.discordapp.Discord"], "webapps": []}),
        encoding="utf-8",
    )
    monkeypatch.setattr(mod, "MANIFEST_FILE", manifest)
    monkeypatch.setattr(mod, "list_installed_flatpaks", lambda: [])
    res = mod.sync_manifest(dry_run=True)
    assert res["ok"] is True
    assert res["actions"][0]["action"] == "would_install"
