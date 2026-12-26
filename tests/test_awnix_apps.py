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


def test_sunshine_moonlight_bridges_use_awnix_remote_and_awbeam():
    raw = BIN.read_text(encoding="utf-8")
    assert "adk mesh stream" not in raw

    mod = _load_mod()
    for key in ("sunshine", "moonlight"):
        bridges = mod.KNOWN_WEB_APPS[key]["agent_bridges"]
        assert "awnix-remote connect" in bridges
        assert "awbeam toolpack" in bridges


def test_moonlight_install_and_wire_apply_xwayland_override(tmp_path, monkeypatch):
    mod = _load_mod()
    fake_home = tmp_path / "home"
    aither_dir = fake_home / ".aither"
    bridges_dir = aither_dir / "bridges"
    bridges_dir.mkdir(parents=True)

    # Seed a legacy stale bridge config to verify automatic migration
    legacy_bridge = bridges_dir / "sunshine-moonlight.json"
    legacy_bridge.write_text(
        json.dumps(
            {
                "app_id": "com.moonlight_stream.Moonlight",
                "bridge": "sunshine-aithermesh",
                "cli": "adk mesh stream",
                "notes": "Use `adk mesh stream status` and `adk mesh stream connect <peer>` to pair & stream over AitherMesh.",
            }
        ),
        encoding="utf-8",
    )

    # Seed an override file with an extra user key to prove merge preserves it
    override_file = fake_home / ".local" / "share" / "flatpak" / "overrides" / "com.moonlight_stream.Moonlight"
    override_file.parent.mkdir(parents=True)
    override_file.write_text("[Context]\nsockets=wayland;pulseaudio;\n\n[Environment]\nCUSTOM_FLAG=1\n", encoding="utf-8")

    monkeypatch.setattr(mod, "HOME", fake_home)
    monkeypatch.setattr(mod, "AITHER_DIR", aither_dir)
    monkeypatch.setattr(mod, "CACHE_DIR", fake_home / ".cache" / "awnix-apps")
    monkeypatch.setattr(mod, "USER_APPS_DIR", fake_home / ".local" / "share" / "applications")
    monkeypatch.setattr(mod, "ICONS_DIR", fake_home / ".local" / "share" / "icons" / "awnix-apps")
    monkeypatch.setattr(mod, "BRIDGES_DIR", bridges_dir)
    monkeypatch.setattr(mod, "REGISTRY_FILE", aither_dir / "apps-registry.json")
    monkeypatch.setattr(mod, "MANIFEST_FILE", aither_dir / "apps-manifest.json")
    monkeypatch.setattr(mod, "AUDIT_FILE", aither_dir / "apps-audit.jsonl")
    monkeypatch.setattr(mod, "is_flatpak_installed", lambda app_id: app_id == "com.moonlight_stream.Moonlight")
    monkeypatch.setattr(mod, "_probe_tcp_port", lambda host, port, timeout=1.0: (False, "closed"))
    monkeypatch.setattr(mod.shutil, "which", lambda cmd: None)

    wire_res = mod.wire_app("moonlight")
    assert wire_res["ok"] is True
    ov = wire_res["probes"]["sunshine_aithermesh"]["moonlight_xwayland_override"]
    assert ov["ok"] is True and ov["status"] == "updated"

    ov_text = override_file.read_text(encoding="utf-8")
    assert "[Context]" in ov_text
    assert "sockets=!wayland;pulseaudio;x11;" in ov_text
    assert "SDL_VIDEODRIVER=x11" in ov_text
    assert "QT_QPA_PLATFORM=xcb" in ov_text
    assert "CUSTOM_FLAG=1" in ov_text

    migrated = json.loads(legacy_bridge.read_text(encoding="utf-8"))
    assert migrated["cli"] == "awnix-remote connect"
    assert migrated["toolpack"] == "awbeam"
    assert "adk mesh stream" not in migrated["notes"]

    # Fresh install path on clean HOME creates the exact override file
    clean_home = tmp_path / "clean_home"
    clean_aither = clean_home / ".aither"
    monkeypatch.setattr(mod, "HOME", clean_home)
    monkeypatch.setattr(mod, "AITHER_DIR", clean_aither)
    monkeypatch.setattr(mod, "REGISTRY_FILE", clean_aither / "apps-registry.json")
    monkeypatch.setattr(mod, "MANIFEST_FILE", clean_aither / "apps-manifest.json")
    monkeypatch.setattr(mod, "AUDIT_FILE", clean_aither / "apps-audit.jsonl")
    monkeypatch.setattr(mod, "_ensure_flathub_user_remote", lambda: (True, ""))
    monkeypatch.setattr(
        mod,
        "inspect_app",
        lambda _t: {
            "app_id": "com.moonlight_stream.Moonlight",
            "name": "Moonlight",
            "installed": False,
            "verified": True,
            "agent_bridges": mod.KNOWN_WEB_APPS["moonlight"]["agent_bridges"],
            "governance": {"allowed": True, "auto_approve": True, "risk_level": "low"},
        },
    )
    monkeypatch.setattr(
        mod.subprocess,
        "run",
        lambda *a, **kw: subprocess.CompletedProcess(a[0], 0, stdout="ok", stderr=""),
    )

    inst_res = mod.install_app("moonlight", yes=True)
    assert inst_res["ok"] is True
    assert inst_res["xwayland_override"]["status"] == "created"
    clean_ov = clean_home / ".local" / "share" / "flatpak" / "overrides" / "com.moonlight_stream.Moonlight"
    assert clean_ov.read_text(encoding="utf-8") == (
        "[Context]\n"
        "sockets=!wayland;x11;\n\n"
        "[Environment]\n"
        "SDL_VIDEODRIVER=x11\n"
        "QT_QPA_PLATFORM=xcb\n"
    )


def test_beadspace_and_persona_catalog_and_search(tmp_path, monkeypatch):
    mod = _load_mod()
    monkeypatch.setattr(mod, "USER_APPS_DIR", tmp_path / "apps")

    assert "bead-space" in mod.KNOWN_WEB_APPS
    assert "persona" in mod.KNOWN_WEB_APPS
    assert "bead-space toolpack" in mod.KNOWN_WEB_APPS["bead-space"]["agent_bridges"]
    assert "aither://beadspace" in mod.KNOWN_WEB_APPS["bead-space"]["agent_bridges"]
    assert "persona-bridge (http://127.0.0.1:47931)" in mod.KNOWN_WEB_APPS["persona"]["agent_bridges"]
    assert "persona toolpack" in mod.KNOWN_WEB_APPS["persona"]["agent_bridges"]
    assert "aither://persona" in mod.KNOWN_WEB_APPS["persona"]["agent_bridges"]

    bs = mod.search_apps("beadspace", source="web")
    assert any(item["name"] == "BeadSpace" for item in bs["web"])

    fa = mod.search_apps("fairies", source="web")
    assert any("Persona" in item["name"] for item in fa["web"])

    av = mod.search_apps("persona", source="web")
    assert any(item["url"] == "http://127.0.0.1:47931/health" for item in av["web"])


def test_wire_persona_and_beadspace_probes_and_scaffolds(tmp_path, monkeypatch):
    mod = _load_mod()
    fake_home = tmp_path / "home"
    aither_dir = fake_home / ".aither"
    bridges_dir = aither_dir / "bridges"
    (aither_dir / "packs" / "persona").mkdir(parents=True)
    (aither_dir / "packs" / "persona" / ".toolpack.yaml").write_text("id: persona\n", encoding="utf-8")
    (aither_dir / "packs" / "bead-space").mkdir(parents=True)
    (aither_dir / "packs" / "bead-space" / ".toolpack.yaml").write_text("id: bead-space\n", encoding="utf-8")

    monkeypatch.setattr(mod, "HOME", fake_home)
    monkeypatch.setattr(mod, "AITHER_DIR", aither_dir)
    monkeypatch.setattr(mod, "CACHE_DIR", fake_home / ".cache" / "awnix-apps")
    monkeypatch.setattr(mod, "USER_APPS_DIR", fake_home / ".local" / "share" / "applications")
    monkeypatch.setattr(mod, "ICONS_DIR", fake_home / ".local" / "share" / "icons" / "awnix-apps")
    monkeypatch.setattr(mod, "BRIDGES_DIR", bridges_dir)
    monkeypatch.setattr(mod, "REGISTRY_FILE", aither_dir / "apps-registry.json")
    monkeypatch.setattr(mod, "MANIFEST_FILE", aither_dir / "apps-manifest.json")
    monkeypatch.setattr(mod, "AUDIT_FILE", aither_dir / "apps-audit.jsonl")
    monkeypatch.delenv("AITHER_PERSONA_URL", raising=False)
    monkeypatch.delenv("AWDESK_URL", raising=False)
    monkeypatch.delenv("AITHER_BEADSPACE_URL", raising=False)

    monkeypatch.setattr(
        mod,
        "_probe_tcp_port",
        lambda host, port, timeout=1.0: (port == 47931, f"tcp://{host}:{port} reachable"),
    )

    def _fake_http(url: str, timeout: float = 1.5):
        if url == "http://127.0.0.1:47931/health":
            return (
                True,
                200,
                {
                    "ok": True,
                    "lastState": {"phase": "active", "activity": "listening", "microphoneMuted": False, "outputMuted": False},
                    "avatar": {"x": 1500, "y": 700, "width": 320, "height": 480},
                    "stage": {"room": True, "onStage": ["aither"]},
                },
                "ok",
            )
        if "/api/beadspace/graph" in url:
            return True, 200, {"nodes": [], "links": [], "meta": {"total_beads": 7}}, "ok"
        return False, 404, None, "HTTP 404"

    monkeypatch.setattr(mod, "_probe_http_json", _fake_http)

    # 1. Persona (via alias "fairies")
    p_res = mod.wire_app("fairies")
    assert p_res["ok"] is True
    assert p_res["name"] == "Persona (Avatars & Fairies)"
    pb = p_res["probes"]["persona_bridge"]
    assert pb["endpoint"] == "http://127.0.0.1:47931"
    assert pb["tcp_reachable"] is True
    assert pb["reachable"] is True
    assert pb["stage_room"] is True
    assert pb["toolpack"] == "persona"
    assert pb["toolpack_installed"] is True
    assert pb["mobile_deep_link"] == "aither://persona"
    p_cfg = json.loads((bridges_dir / "persona-avatar.json").read_text(encoding="utf-8"))
    assert p_cfg["port"] == 47931
    assert p_cfg["enabled"] is True
    assert p_cfg["toolpack"] == "persona"

    # 2. BeadSpace (via alias "beadspace")
    b_res = mod.wire_app("beadspace")
    assert b_res["ok"] is True
    assert b_res["name"] == "BeadSpace"
    bb = b_res["probes"]["bead_space"]
    assert bb["reachable"] is True
    assert bb["total_beads"] == 7
    assert bb["desk_bridge_reachable"] is True
    assert bb["toolpack"] == "bead-space"
    assert bb["toolpack_installed"] is True
    assert bb["mobile_deep_link"] == "aither://beadspace"
    b_cfg = json.loads((bridges_dir / "bead-space.json").read_text(encoding="utf-8"))
    assert b_cfg["enabled"] is True
    assert b_cfg["toolpack"] == "bead-space"

    # 3. Offline Persona probe degrades gracefully without crashing
    monkeypatch.setattr(mod, "_probe_tcp_port", lambda host, port, timeout=1.0: (False, "connection refused"))
    p_off = mod.wire_app("persona")
    assert p_off["ok"] is True
    assert p_off["probes"]["persona_bridge"]["reachable"] is False
    assert p_off["probes"]["persona_bridge"]["tcp_reachable"] is False
