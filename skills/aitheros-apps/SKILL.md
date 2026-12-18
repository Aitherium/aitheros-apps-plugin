---
name: aitheros-apps
description: >-
  Discover, inspect, govern, install, wire, update, and fleet-sync third-party
  Flatpak and Web Apps on AitherOS using the awnix-apps agentic app broker.
  Use when the user asks to find, audit, install, pin, connect, update, remove,
  or synchronize desktop applications or web apps across AitherOS / AitherMesh
  nodes.
---

# AitherOS Apps (`awnix-apps`)

Use this skill to manage third-party desktop applications and Web Apps on
AitherOS via the bundled `aitheros-apps` MCP server (`awnix-apps mcp-serve`) or
the `awnix-apps` CLI when running shell commands directly.

## Core Principles

1. **Always inspect before installing.** Never install a third-party app without
   first checking its Flathub publisher verification badge, Flatpak sandbox
   permissions, and AitherOS governance status.
2. **Respect governance gates.** Unverified Flatpaks or apps requesting
   high-risk permissions (such as `filesystem=host`, `filesystem=home`,
   `device=all`, or `talk-name=org.freedesktop.Flatpak`) trigger an `awdecide`
   governance check and return `needs_confirmation`. Present the exact risky
   permissions and verification status to the user and wait for explicit
   confirmation before retrying with `yes: true` / `--yes`.
3. **Stay bootc-safe.** All Flatpak installs are user-scoped (`--user`) so they
   never mutate the immutable `/usr` bootc image. Web Apps generate user-local
   `.desktop` entries with cached favicons under `~/.local/share/icons/awnix-apps/`.
4. **Keep the fleet declarative.** Installs and uninstalls update
   `~/.aither/apps-manifest.json`, which can be reconciled idempotently across
   AitherMesh nodes (`awnix0`, `garg-media0`, `garg-desktop`).

## Tool & CLI Reference

Prefer the MCP tools exposed by the `aitheros-apps` server. Fall back to the
equivalent `awnix-apps` CLI subcommand when flags like `--pin` or `--json` are
needed directly.

| Workflow | MCP Tool | CLI Equivalent |
| :--- | :--- | :--- |
| Search apps | `apps_search` | `awnix-apps search <query> [--source all\|installed\|flathub\|web]` |
| Inspect & audit | `apps_inspect` | `awnix-apps inspect <app>` |
| Install app | `apps_install` | `awnix-apps install <app> [--mode auto\|flatpak\|webapp] [--url <url>] [--pin] [--launch] [--yes]` |
| Wire agentic bridges | `apps_wire` | `awnix-apps wire <app_id>` |
| Update apps | `apps_update` | `awnix-apps update [--json]` |
| List installed | `apps_list` | `awnix-apps list` |
| Launch app | `apps_launch` | `awnix-apps launch <app>` |
| Uninstall app | `apps_uninstall` | `awnix-apps uninstall <app_id> [--purge-data] [--permanent]` |
| Scan/prune orphans | `apps_orphans` | `awnix-apps orphans [--prune --yes --unused-runtimes --dry-run --json]` |
| Fleet manifest sync | `apps_sync` | `awnix-apps sync [--dry-run]` |

## Step-by-Step Workflows

### 1. Discover & Inspect

1. Call `apps_search` with the user's query (name or category, e.g., `"obs"`,
   `"discord"`, `"video editor"`). Check `installed`, `flathub`, and `web`
   matches.
2. Call `apps_inspect` on the candidate app ID or name. Review:
   - **Verification**: whether the Flathub publisher is verified.
   - **Sandbox permissions**: pre-install Flatpak permissions and any flagged
     high-risk grants (`filesystem=host`, `device=all`, etc.).
   - **Governance policy**: whether the install is auto-approved or requires
     explicit user confirmation.
   - **Known agentic bridges**: MPRIS D-Bus, OBS WebSocket (`:4455`), or
     Discord MCP/webhook integration support.

### 2. Govern & Install

1. Call `apps_install` with `yes: false` (default) first.
2. If the response returns `needs_confirmation`, summarize the unverified
   status and/or high-risk permissions for the user and ask for explicit
   approval before calling `apps_install` again with `yes: true`.
3. For browser-based services without a native Flatpak (or when the user
   prefers a lightweight app), set `mode: "webapp"` and pass `url` if needed.
4. If the user asks to pin the app to the AitherOS hotbar (`awnix-mmo-hotbar`),
   run `awnix-apps install <app> --pin` (or pass the pin option if supported).

### 3. Wire Post-Install Agentic Bridges

After installing an app with known automation hooks (e.g., OBS Studio, media
players with MPRIS, Discord):

1. Run `apps_wire` (or `awnix-apps wire <app_id>`).
2. Report which bridges were detected, verified, or scaffolded under
   `~/.aither/bridges/` (for example, OBS WebSocket `:4455` reachability,
   MPRIS D-Bus session bus presence, or Discord webhook/MCP config scaffold).
3. Tell the user any remaining one-time action inside the app (such as enabling
   OBS WebSocket Server or pasting a Discord webhook URL).

### 4. Update & Fleet Sync

- **Update local apps**: Run `apps_update` (or `awnix-apps update --json`) to
  update user-scoped Flatpaks cleanly.
- **Reconcile fleet manifest**:
  1. Always run `apps_sync` with `dry_run: true` (`awnix-apps sync --dry-run`)
     first to preview drift against `~/.aither/apps-manifest.json`.
  2. Confirm the diff, then run `apps_sync` with `dry_run: false` to install
     missing declarative apps on the target node.
