# Publishing AitherOS Plugins to the Google Antigravity Agent Marketplace

This guide documents how the **Google Antigravity Agent Marketplace** works,
what is required to publish `aitheros-apps` (and future AitherOS / AitherMesh
plugins), what is publicly self-serve vs. partner-gated today, and how to
install and verify the plugin locally right now.

---

## (a) How the Antigravity Marketplace Catalog Works

Google Antigravity distributes plugins through **four channels**, spanning
curated Google/partner catalogs and open direct installs:

| Channel | Identifier / Source | Who Publishes | How Users Install |
| :--- | :--- | :--- | :--- |
| **1. Official Google Catalog** | `antigravity-plugins-official` | Google teams (Workspace, Firebase, Flutter, Gemini API, Chrome DevTools, Science) | Antigravity App (**Customizations > Marketplace**), `agy plugin install <name>`, or `antigravity://plugin/<name>` |
| **2. Curated Partner Catalog** | `antigravity-plugins-partners` | Approved external partners (e.g., Figma, Datadog, Linear, Notion, Stripe, Cloudflare, Canva, Atlassian) | Antigravity App (**Customizations > Marketplace**), `agy plugin install <name>@antigravity-plugins-partners`, or `antigravity://customizations/marketplaces/antigravity-plugins-partners/plugins/<name>` |
| **3. Direct GitHub / URL Distribution** | `https://github.com/<owner>/<repo>` | Anyone (open-source / community / AitherOS) | `agy plugin install https://github.com/<owner>/<repo>` (works immediately with zero gatekeeping) |
| **4. Local / Workspace Distribution** | `~/.gemini/config/plugins/<dir>/` or `<repo>/.agents/plugins/<dir>/` | Local developers, AitherOS bootc images, or team repos | `agy plugin install ./path`, copy into `~/.gemini/config/plugins/`, or commit under `.agents/plugins/` |

### Key Catalog Mechanics
- **Cross-surface sync**: Plugins installed in the Antigravity App automatically
  sync with the Antigravity CLI (`agy`) and IDE extensions, staged under
  `~/.gemini/config/plugins/<plugin-dir>/`.
- **Global namespace**: Plugin `name` values share a single global namespace; if
  two plugins claim the same `name`, the first discovered wins and the second is
  silently dropped.
- **MCP server namespacing**: Bundled MCP servers in `mcp_config.json` are
  namespaced at runtime as `<plugin-name>_<server-key>` (or global server name
  collision avoidance), so prefixing server keys with the plugin name
  (`aitheros-apps`) prevents collisions.
- **Marketplace deep links (once listed)**:
  - Partner detail page:
    `antigravity://customizations/marketplaces/antigravity-plugins-partners/plugins/aitheros-apps`
  - Partner short link:
    `antigravity://plugin/aitheros-apps?marketplace=antigravity-plugins-partners`
  - Web catalog card:
    `https://antigravity.google/docs/marketplace/?plugin=aitheros-apps#browse-marketplace-plugins`

---

## (b) Exact Submission & Publishing Requirements Checklist

Derived from the official Google Antigravity documentation
(`https://antigravity.google/docs/build-plugins`), JSON Schema
(`https://antigravity.google/schemas/v1/plugin.json`), and `agy plugin validate`:

### 1. Manifest (`plugin.json`) Requirements
- [ ] Located at `<plugin-root>/plugin.json` (or `.antigravity-plugin/plugin.json`
  for multi-tool repos that also ship `.claude-plugin/` or `.cursor-plugin/`).
- [ ] `name`: lowercase `kebab-case` (`^[a-z0-9]+(-[a-z0-9]+)*$`), unique, does
  **not** start with `"Antigravity"`, `"Gemini"`, `"Claude"`, or `"Cursor"`.
- [ ] `displayName`: human-readable title (e.g., `"AitherOS Apps"`), no
  `"Plugin"` or `"MCP"` suffix, no forbidden brand prefixes.
- [ ] `description`: concise 1–2 sentences (120–160 chars recommended) used by
  Marketplace search and cards.
- [ ] `version`: Semantic Versioning (`MAJOR.MINOR.PATCH`), incremented on every
  release so clients detect updates.
- [ ] `logo`: relative path to a bundled 1:1 square icon inside the plugin
  (`.svg`, `.png`, `.jpg`, `.jpeg`, or `.webp`), `>= 128x128px`, transparent
  background, ~10% empty margin baked in, legible on both Light and Dark themes.
  External URLs (other than Google-hosted static assets) and absolute paths are
  rejected silently.
- [ ] `suggestedPrompts`: array of up to **3** actionable starter prompts
  (exactly 3 recommended for UI card layouts).
- [ ] `author`: string or `{"name": "...", "url": "https://..."}` (`https://`
  only).
- [ ] `homepage` / `repository`: public `https://` URLs (note: JSON Schema
  defines `repository` as a string URL).
- [ ] **No unknown top-level fields**: `additionalProperties: false` in the
  schema; unknown keys are silently discarded by the loader and flagged by
  `agy plugin validate`.

### 2. Component & Packaging Requirements
- [ ] **Skills (`skills/<name>/SKILL.md`)**: YAML frontmatter `name` matches
  the parent directory name (`skills/aitheros-apps/SKILL.md` -> `name: aitheros-apps`),
  and `description` states both *what* the skill does and *when* to trigger it.
- [ ] **MCP Servers (`mcp_config.json`)**:
  - Uses standard `mcpServers` schema.
  - Any user-prompted secrets/config use `mcpServers.<server>.variables` (never
    at root of `mcp_config.json`, never hardcoded secrets).
  - Uses `${PLUGIN_ROOT}` and `${PLUGIN_DATA}` instead of hardcoded absolute
    paths (and does not duplicate them in `env`).
- [ ] **Rules (`rules/AGENTS.md` or `rules/<rule>.md`)**: if included, `globs`
  must be a comma-separated string (`"**/*.tf, **/*.yaml"`), not a YAML array.
- [ ] **Hooks (`hooks.json`)**: if included, placed at `<plugin-root>/hooks.json`
  with relative script paths (`./scripts/...`) and `0755` executable scripts in
  `scripts/`.
- [ ] **`README.md`**: present at plugin root; rendered in the Marketplace
  detail view before installation.

### 3. Automated CLI Validation Gate
Run before every release and before Marketplace submission:

```bash
agy plugin validate --strict /path/to/aitheros-marketplace-plugin
```

- Must exit `0` with **0 errors** (and **0 warnings** for standalone Antigravity
  repos).
- You can also validate a published GitHub repo directly without installing it:
  ```bash
  agy plugin validate --strict https://github.com/aitheros/aitheros-marketplace-plugin
  ```

### 4. Important Architecture Note for AitherOS (`stdio` vs. Remote Agents)
- The current `aitheros-apps` plugin uses a local **stdio** MCP server
  (`awnix-apps mcp-serve`), which works seamlessly on **local Linux / AitherOS**
  installs of Antigravity App, CLI, and IDE.
- Google's Marketplace documentation notes that **Antigravity Remote Agents**
  run in isolated headless cloud sandboxes without local binaries or interactive
  browser logins. If AitherOS later wants **Remote Agents** support (or broader
  cross-platform macOS/Windows Marketplace reach), expose `awnix-hub` /
  `awnix-apps` over a **Streamable HTTPS MCP endpoint** (`url` in
  `mcp_config.json`) with either:
  - RFC 7591 Dynamic Client Registration (DCR), or
  - OAuth allowlisting both callback URIs:
    - `https://antigravity.google/oauth-callback` (local surfaces)
    - `https://antigravity.google.com/oauth/callback` (Remote Agents)
  - Or a user-prompted Bearer token via `mcpServers.<server>.variables`.

---

## (c) Publicly Documented vs. Partner-Gated Today

### Publicly Documented & Self-Serve Right Now
1. **Full plugin specification & JSON Schema**:
   - Docs: `https://antigravity.google/docs/plugins` and
     `https://antigravity.google/docs/build-plugins`
   - Schema: `https://antigravity.google/schemas/v1/plugin.json`
2. **Local validation & packaging CLI**:
   - `agy plugin validate [--strict] [--json] <dir|zip|github-url|marketplace.json>`
   - `agy plugin install <dir|github-url>`
   - `agy plugin list [--json]`, `enable`, `disable`, `uninstall`
3. **Direct GitHub distribution**:
   - Any public GitHub repository with a valid `plugin.json` at root (or
     `.antigravity-plugin/plugin.json`) can be installed directly via
     `agy plugin install https://github.com/<owner>/<repo>` with no Google
     approval required.
4. **AitherOS OS-level pre-installation**:
   - AitherOS / `awnix-media` bootc overlays can ship plugins directly into
     `~/.gemini/config/plugins/<name>/` (or workspace `.agents/plugins/<name>/`)
     so every AitherOS node gets `aitheros-apps` out of the box.

### Partner-Gated (Requires Google Review & Onboarding)
1. **Listing in `antigravity-plugins-partners` (in-app Marketplace Browse tab)**:
   - There is **no public self-serve GitHub PR repo** for submitting directly to
     `antigravity-plugins-partners` today.
   - Submissions go through the official **Antigravity Marketplace Partner
     Intake Form**: `https://forms.gle/2EX5RFYPoJe1UgxR9` (linked directly from
     `https://antigravity.google/docs/build-plugins#publish-to-the-antigravity-marketplace`).
   - Google reviews the plugin manifest, security/OAuth posture, branding, logo,
     and `README.md`, then packages and hosts the bundle in
     `antigravity-plugins-partners`.
2. **Confidential OAuth client credentials for Remote Agents**:
   - Never commit a `clientSecret` in `mcp_config.json`; confidential OAuth
     clients for Remote Agents are provisioned through the same partner intake
     form or a Google partner contact.
3. **Recommended Phased Rollout for AitherOS**:
   - **Phase 1 (Immediate)**: Ship locally via `~/.gemini/config/plugins/aitheros-apps`
     in AitherOS / `aither-mediahub-bootstrap` and publish the repo publicly on
     GitHub for `agy plugin install https://github.com/aitheros/aitheros-marketplace-plugin`.
   - **Phase 2 (Marketplace Partner Submission)**: Tag `v1.0.0`, ensure
     `agy plugin validate --strict` passes cleanly on the public GitHub URL, and
     submit via `https://forms.gle/2EX5RFYPoJe1UgxR9` to request inclusion in
     `antigravity-plugins-partners`.

---

## (d) Install & Test Locally Right Now

### 1. Validate the Bundle
```bash
agy plugin validate --strict /home/wzns/.gemini/antigravity/scratch/aitheros-marketplace-plugin
```

### 2. Install into `~/.gemini/config/plugins/aitheros-apps`
Copy the plugin files (excluding repo-only maintainer docs if desired, or the
full directory — keeping `MARKETPLACE_SUBMISSION.md` is harmless, though a clean
install only needs `plugin.json`, `README.md`, `mcp_config.json`, `assets/`, and
`skills/`):

```bash
mkdir -p ~/.gemini/config/plugins/aitheros-apps
cp -r /home/wzns/.gemini/antigravity/scratch/aitheros-marketplace-plugin/{plugin.json,README.md,mcp_config.json,assets,skills} \
  ~/.gemini/config/plugins/aitheros-apps/
```

> **Important**: Never hand-edit `~/.gemini/config/config.json` to enable or
> disable a plugin. Antigravity discovers `~/.gemini/config/plugins/aitheros-apps`
> automatically in an enabled state, and you can toggle or uninstall it live via
> `[aitheros-apps](customization://aitheros-apps)` in the Antigravity UI or
> `agy plugin enable|disable aitheros-apps` in the CLI.

### 3. Verify via Antigravity Language Server (`GetAllPlugins`)
```bash
cat > /tmp/lsrpc.sh <<'EOF'
: "${ANTIGRAVITY_LS_ADDRESS:=localhost:5387}"
lsrpc() {
  curl -sS -X POST \
    "http://${ANTIGRAVITY_LS_ADDRESS}/exa.language_server_pb.LanguageServerService/$1" \
    -H "Content-Type: application/json" \
    -H "x-codeium-csrf-token: ${ANTIGRAVITY_CSRF_TOKEN}" \
    -d "$2"
}
EOF

source /tmp/lsrpc.sh && lsrpc GetAllPlugins '{}' | jq '[.plugins[] | {
  name,
  dir: (.path | split("/") | last),
  disabled: (.disabled // false),
  isGlobal,
  skills: [.skills[]?.name],
  agents: [.agents[]?.agent.name],
  rules: [.rules[]?.absolutePath],
  hooks: ((.hooksJson // "") | length > 0),
  mcp: [.mcpServers[]?.name]
}]'
```

Expected entry in the JSON output:
- `"name": "aitheros-apps"`
- `"dir": "aitheros-apps"`
- `"disabled": false`
- `"isGlobal": true`
- `"skills": ["aitheros-apps"]`
- `"mcp": ["aitheros-apps"]`

You can also confirm with the CLI:
```bash
agy plugin list --json
```
