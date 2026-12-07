# AitherOS Apps — Antigravity Plugin

Manage third-party desktop applications and Web Apps on **AitherOS** directly
from Google Antigravity (App, CLI, and IDE). This plugin bundles the
`aitheros-apps` agent skill and wires the `awnix-apps` Model Context Protocol
(MCP) broker so agents can safely discover, audit, govern, install, wire,
update, and fleet-sync apps across bootc-based AitherMesh nodes.

## Capabilities

- **Unified Discovery (`apps_search`)**: Search locally installed apps, Flathub
  (with verified publisher badges), and AitherOS Web Apps.
- **Pre-Install Sandbox & Governance Audit (`apps_inspect`)**: Inspect Flathub
  publisher verification and pre-install Flatpak sandbox permissions
  (`filesystem=host`, `device=all`, D-Bus portals, etc.) before anything is
  installed, with `awdecide` confirmation gates for unverified or high-risk
  apps.
- **Bootc-Safe Installation (`apps_install`)**: Install user-scoped Flatpaks
  (`flatpak install --user`) or standalone Web Apps with cached favicons and
  optional hotbar pinning (`--pin`).
- **Agentic Bridge Wiring (`apps_wire`)**: Probe and scaffold post-install
  automation bridges (MPRIS D-Bus, OBS WebSocket `:4455`, Discord MCP/webhook
  configs under `~/.aither/bridges/`).
- **Lifecycle & Fleet Sync (`apps_update`, `apps_list`, `apps_launch`,
  `apps_uninstall`, `apps_sync`)**: Keep user Flatpaks updated and reconcile
  `~/.aither/apps-manifest.json` idempotently across AitherMesh nodes.

## Prerequisites

- **AitherOS / Linux** host with `awnix-apps` available on `PATH` (default:
  `~/.local/bin/awnix-apps`).
- User-scoped `flatpak` with the `flathub` user remote configured for native
  app installs.

## Installation

### Local Install (Available Immediately)

Using the Antigravity CLI (`agy`):

```bash
agy plugin validate --strict .
agy plugin install .
agy plugin list
```

Or copy the plugin directory directly into your Antigravity profile:

```bash
cp -r . ~/.gemini/config/plugins/aitheros-apps
```

### Direct GitHub Install

Once published to a public GitHub repository:

```bash
agy plugin install https://github.com/aitheros/aitheros-marketplace-plugin
```

### Antigravity Marketplace (Once Partner-Listed)

```bash
agy plugin install aitheros-apps@antigravity-plugins-partners
```

## Bundled Components

| Component | Path | Details |
| :--- | :--- | :--- |
| Manifest | `plugin.json` | Plugin metadata, logo, and 3 starter prompts |
| Skill | `skills/aitheros-apps/SKILL.md` | Agent runbook for app discovery, governance, installation, bridge wiring, and fleet sync |
| MCP Server | `mcp_config.json` | Namespaced `aitheros-apps` stdio server running `awnix-apps mcp-serve` |
| Logo | `assets/logo.svg` | 128x128 square SVG icon with ~10% transparent margin |

## Example Prompts

- *"Search Flathub and installed apps for a video editor and inspect its sandbox permissions"*
- *"Install OBS Studio on AitherOS and wire its WebSocket bridge"*
- *"Dry-run a fleet sync of `~/.aither/apps-manifest.json` on this node"*

## Publishing & Maintainer Guide

See [MARKETPLACE_SUBMISSION.md](./MARKETPLACE_SUBMISSION.md) for the complete
Google Antigravity Agent Marketplace architecture, submission checklist, and
local verification steps.
