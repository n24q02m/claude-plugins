# Mnemo MCP -- Manual Setup Guide

mnemo is a self-hosted memory server. It speaks **stdio** (`n24q02m-mnemo mcp`, launched by the MCP client) and **Streamable HTTP** on a single `/mcp` endpoint (`n24q02m-mnemo mcp --http`, or a bare `n24q02m-mnemo`); there is no hosted public instance. The plugin and the URL-based methods below connect to a running HTTP instance (locally or on a host you control); a single client can instead launch the stdio server itself (Method 2).

The repo is `n24q02m/mnemo`; the PyPI package is `n24q02m-mnemo` (the separate `mnemo-mcp` PyPI package is a transitional stub that installs it). It ships the server plus the `mnemo` memory CLI:

- `n24q02m-mnemo` (also installed as `mnemo-mcp`, a legacy alias for `uvx mnemo-mcp` configs) -- `mcp` serves stdio and `mcp --http` (optionally with `--host` / `--port`) serves Streamable HTTP; a bare invocation starts the HTTP server; `token-hash`, `token-verify`, `warmup`, `config-init` and `config` run one operator action and exit. `config` covers `init`, `path`, `show`, `get <key>` and `set <key> <value>` on `~/.n24q02m/mnemo/config.toml`.
- `mnemo` (also installed as `mnemo-pilot`) -- a CLI over the memory database (`capture`, `recall`, `reflect`, `fetch`, `standing-*`, each taking `--db <path>`). It never starts a server.

## Method overview

| Method | What runs where | Best for |
|---|---|---|
| **1. Plugin + running instance** | Claude Code plugin (skills + hooks) connects to your instance via `MNEMO_URL` | Claude Code users who want the skills and hooks |
| **2. Local server + `claude mcp add`** | `uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo` on your machine (HTTP), or the same command with `mcp` appended, launched by the client (stdio) | Any MCP client, no plugin |
| **3. docker compose (token auth)** | Always-on container, published on loopback | One instance shared across sessions and clients |
| **4. Remote host** | Your instance behind a TLS proxy at `https://<your-host>/mcp` | Multi-device, claude.ai web (conditions below), team use |

Methods 1, 3, and 4 need a running HTTP instance -- Method 1 only changes how Claude Code connects to it. Method 2 can run either transport.

> **Pick one registration per client.** Claude Code matches MCP servers by **endpoint** (URL), not by name. If you install the plugin (Method 1) *and* `claude mcp add` an entry for the same instance, both load and `/mcp` shows duplicates. With the plugin installed, set `MNEMO_URL` instead of adding a manual entry.

## Prerequisites

- **Python 3.11.5–3.14** (`requires-python = ">=3.11.5,<3.15"`; `uvx --python 3.13` recommended) and [`uv`](https://docs.astral.sh/uv/getting-started/installation/), for Methods 1, 2, and 4
- Docker with Compose, for Method 3

## Start an instance

### Dev: `uvx` (no-auth, loopback only)

```bash
uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo
# MCP endpoint: http://127.0.0.1:8000/mcp
```

With no config file the server binds `127.0.0.1:8000` with `auth = "no-auth"`. `no-auth` refuses any non-loopback bind, so this instance is localhost-only by construction. Override the bind with `MNEMO_HOST` / `MNEMO_PORT`.

To write a real config to edit:

```bash
uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo config-init   # writes ~/.n24q02m/mnemo/config.toml; --force overwrites
```

### Always-on: docker compose

Public container images are no longer published; build from source. In a clone of `n24q02m/mnemo`:

```bash
cp mnemo-config/config.example.toml mnemo-config/config.toml   # then edit, see "Instance config"
docker compose -f docker-compose.http.yml up --build -d
# MCP endpoint: http://127.0.0.1:8771/mcp   (change the host port with MNEMO_PORT=9000)
```

`docker-compose.http.yml` publishes only on `127.0.0.1`, keeps all state in the `mnemo-data` volume, and mounts `mnemo-config/config.toml` read-only. Inside the container the server binds `0.0.0.0`, so the config **must** use `auth = "token"` or `"multi"` -- `no-auth` refuses that bind. For `auth = "multi"`, also mount `users.toml` (the commented line in the compose file).

To build the image without Compose: `docker build --target http .`

## Instance config (`~/.n24q02m/mnemo/config.toml`)

All auth and provider settings live in this host-owned file. MCP clients never see it.

### `[server]` -- bind and auth

| Key | Meaning |
|---|---|
| `host`, `port` | Bind address. `MNEMO_HOST` / `MNEMO_PORT` override them. |
| `auth` | `no-auth` (loopback only), `token` (one shared Bearer token), or `multi` (per-user tokens and namespaces via `users.toml`) |
| `token_hash` | `scrypt$...` hash of the shared token. There is no plaintext token field. |
| `rpm` | Optional rate limit for shared mode |

| `auth` | Bind allowed | Storage | Who can read the data |
|---|---|---|---|
| `no-auth` (default) | loopback only | `~/.n24q02m/mnemo/memories.db` | Only your OS user |
| `token` | any | same, one shared namespace | Anyone holding the shared token |
| `multi` | any | per-namespace `~/.n24q02m/mnemo/subs/<ns>/memories.db` | Each token holder sees only their own namespace |

### Token setup (`auth = "token"`)

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"   # 1. mint a token
MNEMO_AUTH_TOKEN=<token> uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo token-hash   # 2. print the scrypt$ hash
```

3. Paste the printed `scrypt$...` value into `token_hash` and restart the server.
4. Give clients the **plaintext** token; they send it as `Authorization: Bearer <token>`. In a source checkout, `uv run n24q02m-mnemo token-hash` works the same way.

`n24q02m-mnemo token-verify <token> <scrypt$...>` checks a token against a stored hash.

### `[models.*]` -- provider cells

Each task has its own independent cell with `base_url`, `api_key`, and `model`, spoken over OpenAI-compatible HTTP:

| Cell | Used for |
|---|---|
| `[models.embed]` | Embedding vectors for semantic search |
| `[models.rerank]` | Cross-encoder reranking of search results |
| `[models.chat]` | LLM features: compression, consolidation, importance scoring |
| `[models.jev_score]` | LLM-based scoring |

- OpenRouter is pre-wired as the default `base_url`. Any OpenAI-compatible endpoint works, cloud or local, and the cells can be mixed (for example a cloud `chat` cell with local `embed`/`rerank`).
- `mnemo-config/config.example.toml` in the repo shows a complete set of example cells. Choose the models yourself; the example values are not a recommendation.
- `api_key` may be left empty in the file and supplied by env instead: `HULL_EMBED_API_KEY`, `HULL_RERANK_API_KEY`, `HULL_CHAT_API_KEY`, `HULL_JEV_SCORE_API_KEY`. These are host-only.
- With no `embed`/`rerank` cell, mnemo falls back to the local Fastretrieval ONNX models (downloaded on first use, ~570 MB). An unconfigured cell never silently selects a paid provider. `consolidate_memories` returns an error naming the missing cell when `[models.chat]` is not configured.

### Changing the embedding model

Vectors from one embedding model cannot be searched with another. After changing the `[models.embed]` model, start the server once with `REINDEX_ON_MODEL_CHANGE=true` to rebuild the vectors, then run `config(action="backfill_embeddings")` for any memory still missing one.

## Method 1: Claude Code plugin

The plugin installs the mnemo skills (`recall-context`, `memory-commit`, `knowledge-audit`, `session-handoff`, `temporal-query`) and hooks, and registers an HTTP MCP entry pointing at your instance.

1. Start an instance (see above) and note its endpoint.
2. Install the plugin:
   ```bash
   /plugin marketplace add n24q02m/claude-plugins
   /plugin install mnemo@n24q02m-plugins
   ```
3. Answer the install prompts (stored by Claude Code; sensitive values go to the system keychain and persist across `/plugin update`):

   | Field | Required | Value |
   |---|---|---|
   | `MNEMO_URL` | Optional | Streamable HTTP endpoint of your instance, e.g. `http://127.0.0.1:8000/mcp` (uvx) or `http://127.0.0.1:8771/mcp` (compose) |
   | `MNEMO_TOKEN` | Optional | The plaintext token for `auth = "token"` / `"multi"`; leave empty for a loopback `no-auth` instance |

   Without `MNEMO_URL` the skills and hooks still install, but the MCP entry has no endpoint and its tools do not connect.
4. Restart Claude Code and check `/mcp`.

Hooks: a SessionStart hook nudges `recall-context` on every session. The PostToolUse hook that hints `memory-commit` after edits to `CLAUDE.md` / `AGENTS.md` / docs is opt-in via `CAPTURE_AUTO_ENABLED=true`.

## Method 2: local server + `claude mcp add`

```bash
uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo
claude mcp add --transport http mnemo http://127.0.0.1:8000/mcp
```

For a token-auth instance, add `--header "Authorization: Bearer <token>"`. Other clients (Codex, Gemini CLI, Cursor, Windsurf) register the same URL in their MCP settings:

```json
{
  "mcpServers": {
    "mnemo": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

Drop `headers` for a `no-auth` instance.

To let one client launch the server over stdio instead of connecting to a running instance, register the `mcp` subcommand:

```bash
claude mcp add mnemo -- uvx --python 3.13 --from n24q02m-mnemo n24q02m-mnemo mcp
```

Other clients take the same command in their stdio MCP settings (`command` `uvx`, `args` `--python 3.13 --from n24q02m-mnemo n24q02m-mnemo mcp`). Pick one registration per client: do not combine it with the plugin or an HTTP entry for the same instance.

## Method 3: docker compose

Start the compose stack (see "Always-on" above), then register `http://127.0.0.1:8771/mcp` with the Bearer header -- through the plugin's `MNEMO_URL` / `MNEMO_TOKEN`, or with `claude mcp add` as in Method 2.

## Method 4: remote host

Run the instance on a reachable host with `auth = "token"` or `"multi"`, and front it with a TLS proxy of your choice (the server itself serves plain HTTP). Clients use `https://<your-host>/mcp`:

```bash
claude mcp add --transport http mnemo https://<your-host>/mcp --header "Authorization: Bearer <token>"
```

Other remote clients connect the same way. claude.ai web adds the instance as a custom connector by its HTTPS URL. A connector added by URL is meant for a server hosted on the internet; for a server inside a private network, claude.ai needs an MCP tunnel, a research preview available to Claude Enterprise organizations by request (see [MCP tunnels](https://claude.com/docs/connectors/mcp-tunnels/overview)). To send the bearer token, choose **No sign-in** and add a request header `Authorization` with the value `Bearer <your-token>`. Request-header authentication is in beta and available to a limited set of organizations: if the connector dialog has no **Request headers** section, claude.ai cannot send the token, so it cannot use this server. See [Add a connector that isn't in the directory](https://claude.com/docs/connectors/custom/add-unlisted).

## Backup and migration

All state is one SQLite (WAL) database plus `config.toml` under `~/.n24q02m/mnemo/` (under `/data/.n24q02m/mnemo/` or legacy `/data/.mnemo/` in the container). The server has no embedded sync; back up or move the directory with `rclone` or any file tool while the server is stopped, or use `export_memories` / `import_memories`.

## Environment variables

Most settings live in `config.toml`. The server also reads:

| Variable | Default | Description |
|---|---|---|
| `MNEMO_HOST` / `MNEMO_PORT` | from `[server]` | Override the bind address |
| `MNEMO_AUTH_TOKEN` | -- | Token read by `n24q02m-mnemo token-hash` |
| `HULL_EMBED_API_KEY` / `HULL_RERANK_API_KEY` / `HULL_CHAT_API_KEY` / `HULL_JEV_SCORE_API_KEY` | -- | `api_key` for the matching `[models.*]` cell |
| `DB_PATH` / `MNEMO_DB_PATH` | `~/.n24q02m/mnemo/memories.db` | Database location |
| `REINDEX_ON_MODEL_CHANGE` | `false` | One-shot vector rebuild after changing the embedding model |
| `RERANK_ENABLED` | `true` | Toggle reranking |
| `RERANK_TOP_N` | `10` | Results kept after reranking |
| `DEDUP_THRESHOLD` | `0.9` | Similarity above which a capture is treated as a duplicate |
| `DEDUP_WARN_THRESHOLD` | `0.7` | Similarity above which a capture warns about a near-duplicate |
| `RECENCY_HALF_LIFE_DAYS` | `7` | Half-life for temporal decay in search scoring |
| `ARCHIVE_ENABLED` | `true` | Auto-archive old, low-importance memories |
| `ARCHIVE_AFTER_DAYS` | `90` | Age before a memory is eligible for auto-archive |
| `ARCHIVE_IMPORTANCE_THRESHOLD` | `0.3` | Memories below this importance are auto-archived |
| `ARCHIVE_TRIGGER_EVERY` | `100` | Run the archive sweep every N captures |
| `COMPRESSION_ENABLED` | `true` | LLM compression on capture (needs `[models.chat]`) |
| `KG_AUTO_ENABLED` | `false` | Auto-extract entities into the knowledge graph on capture |
| `LOG_LEVEL` | `INFO` | Logging level |

`CAPTURE_AUTO_ENABLED=true` is read by the plugin's PostToolUse hook, not by the server.

## Troubleshooting

See the [troubleshooting page](/servers/mnemo/troubleshooting/).
