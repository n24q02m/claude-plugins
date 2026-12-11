# WET (Web Extended Toolkit) -- Agent Setup Guide

Give this file to your AI agent so it can set up wet for you. wet is a self-hosted MCP server that speaks stdio (`wet mcp`) and Streamable HTTP (a single `/mcp` endpoint; `wet mcp --http` or `wet server start`); there is no hosted public instance. The Claude Code plugin registers an HTTP entry, so the agent starts an HTTP instance, then registers its URL with your client. A client that prefers stdio can launch `wet mcp` itself (see the end of Step 3); under a `uvx` stdio tool environment SearXNG cannot run locally, which the default `tavily,duckduckgo` search chain does not need.

## Step 1: Check for a running instance

```bash
uvx --python 3.13 --from n24q02m-wet wet server status
```

It reports the pid, the lock, and whether HTTP is up on the configured port (default 8000). If HTTP is up, note the endpoint (`http://127.0.0.1:8000/mcp` for the default port) and skip to Step 3.

## Step 2: Start an instance

Python 3.11.5–3.14 is supported (`>=3.11.5,<3.15`; `uvx --python 3.13` recommended).

**Local, no-auth (loopback only):**

```bash
uvx --python 3.13 --from n24q02m-wet wet server start
```

This detaches and binds `127.0.0.1:8000` with `auth = "no-auth"`, which refuses any non-loopback bind. Use `--foreground` to keep it attached. Search works without configuration: the default `SEARCH_BACKENDS` chain is `tavily,duckduckgo`, Tavily is used only when `TAVILY_API_KEY` is set, and DuckDuckGo is credential-free. To change the chain, set `SEARCH_BACKENDS` on the host before starting.

**Always-on, token auth (docker compose):**

1. In a clone of `n24q02m/wet`, run `cp docker-config/config.example.toml docker-config/config.toml`.
2. Mint a token and hash it: `openssl rand -hex 32`, then pipe it on stdin to `uvx --python 3.13 --from n24q02m-wet wet token hash` (or run that command without a pipe and enter the token at the hidden prompt; it refuses a token passed as an argument).
3. Put only the printed `scrypt$...` value in `token_hash` in `docker-config/config.toml`. Never write the plaintext token into a file that could be committed; hand it to the user or the client config only.
4. Run `docker compose up --build -d`. The endpoint is `http://127.0.0.1:8000/mcp` (change the host port with `WET_PORT`).

**Provider cells:** embedding, reranking, and LLM tasks use `[models.*]` cells in `~/.n24q02m/wet/config.toml`. Ask the user which models and keys to use; do not pick a paid provider on their behalf. With no embed/rerank key, wet uses local ONNX models; with no chat key, the LLM-backed features are off.

## Step 3: Register the instance with the client

**Claude Code plugin:**

```bash
/plugin marketplace add n24q02m/claude-plugins
/plugin install wet@n24q02m-plugins
```

The plugin installs six skills, a SessionStart hook, and an HTTP MCP entry that connects to `WET_URL` (default `http://127.0.0.1:8000/mcp`; set `WET_TOKEN` for a token-auth instance). The plugin's MCP entry is HTTP, so the plugin never launches a server: complete Step 2 first, otherwise `/mcp` shows `plugin:wet:wet` as failed (connection refused). If the instance listens on another port, set `WET_URL` accordingly. Do not also register the same URL with `claude mcp add`.

**Claude Code without the plugin:**

```bash
claude mcp add --transport http wet http://127.0.0.1:8000/mcp
# token-auth instance: add --header "Authorization: Bearer <token>"
```

**Other clients (Codex, Gemini CLI, Cursor, Windsurf):** register the same URL in the client's MCP settings:

```json
{
  "mcpServers": {
    "wet": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

Drop `headers` for a `no-auth` instance. For a remote host behind TLS, use `https://<your-host>/mcp`.

**Stdio instead of a running instance (no plugin, one client):** the client launches the server itself, so Steps 1 and 2 are not needed:

```bash
claude mcp add wet -- uvx --python 3.13 --from n24q02m-wet wet mcp
```

Other clients take the same command in their stdio MCP settings. Do not combine it with the plugin or an HTTP entry for the same instance.

## Step 4: Verify

Restart the client, confirm `wet` appears in `/mcp`, then call:

```
search(action="search", query="test query", max_results=3)
config(action="status")
```

`search` should return results with a `search_backend` trace; `config(action="status")` shows the auth mode and bind, docs database, embedding and reranker backends, cache, runtime settings, and search metrics.

## Optional settings

- `wet warmup` or `config(action="warmup")` runs first-run setup (Playwright browsers; SearXNG only with `WET_AUTO_SEARXNG=true`) and pre-downloads local models when no cloud model cell is ready, so the first call is not slow.
- Search chain, browser backends, cache, and other server-host settings are environment variables on the host: see [Environment variables](/servers/wet/setup/#environment-variables).
