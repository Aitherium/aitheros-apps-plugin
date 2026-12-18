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


def test_mcp_stdio_lists_all_10_tools():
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
        "apps_orphans",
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


def test_orphans_and_trash_prune(tmp_path, monkeypatch):
    mod = _load_mod()
    fake_home = tmp_path / "home"
    fp_data = fake_home / ".var" / "app" / "org.stale.OrphanApp"
    fp_data.mkdir(parents=True)
    (fp_data / "cache.dat").write_bytes(b"123456")
    icon_dir = fake_home / ".local" / "share" / "icons" / "awnix-apps"
    icon_dir.mkdir(parents=True)
    stale_icon = icon_dir / "awnix-webapp-stale.png"
    stale_icon.write_bytes(b"PNG")
    # Symlink trap must be refused, never followed
    victim = tmp_path / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    link_icon = icon_dir / "awnix-webapp-link.png"
    link_icon.symlink_to(victim)
    apps_dir = fake_home / ".local" / "share" / "applications"
    trash_root = fake_home / ".local" / "share" / "Trash"

    monkeypatch.setattr(mod, "HOME", fake_home)
    monkeypatch.setattr(mod, "ICONS_DIR", icon_dir)
    monkeypatch.setattr(mod, "USER_APPS_DIR", apps_dir)
    monkeypatch.setattr(mod, "_list_all_installed_flatpak_ids", lambda: set())
    monkeypatch.setenv("XDG_DATA_HOME", str(fake_home / ".local" / "share"))

    scan = mod.find_orphans(
        var_app_dir=fake_home / ".var" / "app",
        icons_dir=icon_dir,
        apps_dir=apps_dir,
        installed_ids=set(),
        include_runtimes=False,
    )
    assert scan["ok"] is True
    assert scan["orphan_count"] == 2
    assert any(o["app_id"] == "org.stale.OrphanApp" for o in scan["flatpak_data_orphans"])
    assert any("awnix-webapp-stale.png" in o["path"] for o in scan["webapp_icon_orphans"])
    assert not any("awnix-webapp-link.png" in o["path"] for o in scan["webapp_icon_orphans"])

    dry = mod.prune_orphans(
        dry_run=True,
        yes=False,
        var_app_dir=fake_home / ".var" / "app",
        icons_dir=icon_dir,
        apps_dir=apps_dir,
        installed_ids=set(),
        trash_root=trash_root,
    )
    assert dry["ok"] is True
    assert fp_data.exists() and stale_icon.exists()

    pruned = mod.prune_orphans(
        dry_run=False,
        yes=True,
        permanent=False,
        var_app_dir=fake_home / ".var" / "app",
        icons_dir=icon_dir,
        apps_dir=apps_dir,
        installed_ids=set(),
        trash_root=trash_root,
    )
    assert pruned["ok"] is True
    assert len(pruned["removed"]) == 2
    assert not fp_data.exists()
    assert not stale_icon.exists()
    assert victim.exists()
    assert list((trash_root / "info").glob("*.trashinfo"))
