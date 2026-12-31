# Supermemory Setup Guide: Claude Code & Codex (Local + Cloud)

This guide covers how to set up **Supermemory** across **Claude Code** and **Codex** for both **local CLI** sessions and **cloud/web** sandboxes—including how to restrict it to **a single test repository** so your other repos stay untouched.

---

## 1. Local CLI Setup (Claude Code & Codex)

### Quick Unified Install
Run Supermemory's unified installer (requires Node.js 18+ on your `PATH`):

```bash
npx supermemory plugin --only claude,codex
```

* **What it does for Claude Code:** Installs the `supermemory` plugin from `supermemoryai/claude-supermemory` and wires up automatic session-start context, prompt recall, and end-of-turn capture.
* **What it does for Codex CLI:** Copies hook scripts and an MCP proxy to `~/.codex/supermemory/`, registers the MCP server in `~/.codex/config.toml`, adds lifecycle hooks to `~/.codex/hooks.json`, and installs the `$supermemory-status` and `$supermemory-index` skills.

### Authentication (Browser OAuth or WSL API Keys)
* **Standard OAuth:** Start a Claude Code or Codex session and complete the browser login prompt.
* **Headless / WSL Fallback:** If browser OAuth doesn't launch cleanly in WSL, generate an API key in the Supermemory Console and add both variables to `~/.bashrc` or `~/.zshrc`:

```bash
export SUPERMEMORY_CC_API_KEY="sm_..."
export SUPERMEMORY_CODEX_API_KEY="sm_..."
```

---

## 2. How to Isolate Supermemory to a Single Test Repository

By default, the unified installer enables Supermemory **globally** across every repository on your machine. To test it on **one repository only**, scope the configurations to that repo instead of `~/.claude/` and `~/.codex/`.

### A. Claude Code: Single-Repo Isolation
1. **Disable the plugin globally** in `~/.claude/settings.json` (or run `claude plugin disable supermemory@supermemory-plugins --scope user`):

```json
{
  "enabledPlugins": {
    "supermemory@supermemory-plugins": false
  }
}
```

2. **Enable it only inside your test repository** by creating `<your-test-repo>/.claude/settings.local.json` (automatically gitignored by Claude Code) or `.claude/settings.json`:

```json
{
  "enabledPlugins": {
    "supermemory@supermemory-plugins": true
  }
}
```

*Note: Every repo automatically gets its own isolated remote container (`repo_<project-name>__<remote-hash>`), so even when enabled on multiple repos later, memories never bleed across projects.*

### B. Codex CLI: Single-Repo Isolation
The `codex-supermemory` installer writes globally to `~/.codex/config.toml` and `~/.codex/hooks.json`. Move those entries out of `~/.codex/` and into your test repo's `.codex/` folder instead:

1. **Keep the bundled scripts** in `~/.codex/supermemory/` (they don't run unless referenced by hooks or MCP config).
2. **Remove** the `[mcp_servers.supermemory]` block from `~/.codex/config.toml` and **remove** the Supermemory hooks from `~/.codex/hooks.json`.
3. **Add them only to your test repository:**
   * Create `<your-test-repo>/.codex/config.toml` and paste the `[mcp_servers.supermemory]` section that was generated in your global config.
   * Create `<your-test-repo>/.codex/hooks.json` and paste the `SessionStart`, `UserPromptSubmit`, `PreToolUse`, and `Stop` hook definitions that were generated in your global hooks file.
   * *(Optional)* Add `.codex/` to `.git/info/exclude` or `.gitignore` while testing so you don't commit local machine paths.

### C. Cloud / Web Isolation (Single-Repo)
Account-level Connectors in Claude.ai and ChatGPT apply to all web sessions once connected. To restrict usage to a single repository in the cloud:

1. **Only add the memory instructions** (Section 4 below) to `CLAUDE.md` and `AGENTS.md` inside your **single test repository**.
2. **Claude Code on the web:** You can also disable the Supermemory connector per session from the prompt input menu (`+` / Connectors toggle) whenever working on other repos.
3. **Codex in the cloud:** Only enable outbound internet access (`mcp.supermemory.ai` / `api.supermemory.ai`) in the Codex Cloud **Environment** tied to your test repository; leave internet access off on your other repo environments.

---

## 3. Cloud / Web Setup (Claude Code & Codex)

Cloud sandboxes cannot reach local `stdio` plugins, so connect them to Supermemory's hosted streamable HTTP MCP endpoint:

```text
https://mcp.supermemory.ai/mcp
```

### Claude Code on the Web
1. Open **claude.ai -> Settings -> Connectors** (or **Customize -> Connectors**).
2. Click **+ Add -> Add custom connector**.
3. Name it `Supermemory` and enter URL: `https://mcp.supermemory.ai/mcp`.
4. Click **Sign in now** and complete OAuth.
5. Any new Claude Code web session automatically inherits your connected account connectors.

### Codex in the Cloud (ChatGPT Web / App)
1. Open **ChatGPT -> Settings -> Apps & Connectors** (or Developer / MCP settings) and add a custom MCP connector for `https://mcp.supermemory.ai/mcp`.
2. Complete the OAuth sign-in flow.
3. In your **Codex Cloud Environment** settings for your test repo, enable **Internet Access** (or allowlist `mcp.supermemory.ai` and `api.supermemory.ai`) so the container can reach Supermemory during task execution.

---

## 4. Agent Instructions for Cloud & Cross-Tool Consistency

Local CLI sessions capture turns automatically via lifecycle hooks, whereas cloud sessions call Supermemory MCP tools (`search_memory`, `add_memory`) on demand. Add this snippet to `CLAUDE.md` and `AGENTS.md` **only in your test repository**:

```markdown
## Persistent Memory (Supermemory)
- **At the start of a task:** Search Supermemory (`search_memory`) for existing architectural decisions, conventions, and prior context for this repository before exploring files.
- **Before finishing a task:** Save any non-obvious bug fixes, architectural decisions, or workflow conventions to Supermemory (`add_memory`) so future local and cloud sessions (Claude Code and Codex) have up-to-date context.
```
