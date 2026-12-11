# WET (Web Extended Toolkit) -- Overview

wet is an open-source, self-hosted MCP server for AI agents: web search, content extraction, and library documentation lookup. It runs as a process on a machine you control (stdio or Streamable HTTP) and exposes five tools to any MCP client.

## What it does

- **Search** -- web search through a configurable backend chain (default `tavily,duckduckgo`; keyed providers, credential-free DuckDuckGo/Startpage, or an opt-in SearXNG), academic search, and library documentation search with a local, version-aware docs index.
- **Extract** -- clean content from URLs (single, batch, crawl, site map), local file conversion (PDF, DOCX, PPTX, XLSX, and more), LLM-backed structured extraction, page interaction, and change tracking between fetches.
- **Media** -- list and download images, videos, and audio from a page.
- **Config** -- inspect status, change a few runtime settings, clear the cache, re-index a library, and warm up local resources.

Results from `search`, `extract`, and `media` carry an XPIA safety marker because they return externally fetched web content.

## Tools

Five tools: `search`, `extract`, `media`, `config`, `help`. See the [tools reference](/servers/wet/tools/).

## Deployment

wet speaks two transports: **stdio** (`wet mcp`, launched by the MCP client itself) and **Streamable HTTP** on a single `/mcp` endpoint (`wet mcp --http`, or the detached `wet server start`). There is no hosted public instance. The Claude Code plugin registers an HTTP entry, so you run one HTTP instance and point it at that URL. A server started from a `uvx` stdio tool environment cannot run a local SearXNG; see the "Search under `uvx`" note in [setup](/servers/wet/setup/).

- **Local**: `uvx --python 3.13 --from n24q02m-wet wet server start` runs a loopback `no-auth` instance on `http://127.0.0.1:8000/mcp`.
- **docker compose**: build from the source repo and publish on loopback with token auth.
- **Your own host**: run the instance behind a TLS proxy you control and use `auth = "token"` or `"multi"`.

Clients: Claude Code (with the plugin, or `claude mcp add --transport http`), Codex, Gemini CLI, Cursor, Windsurf, and claude.ai web as a custom connector for a remote instance hosted on the internet, when your organization has request-header authentication (beta; see [setup](/servers/wet/setup/)). The Claude Code plugin adds six skills, a SessionStart hook, and an HTTP MCP entry that connects to `WET_URL` (default `http://127.0.0.1:8000/mcp`); start the instance with `wet server start` first.

## Configuration

Auth, bind address, and provider settings live in the host-owned `~/.n24q02m/wet/config.toml` (create it with `wet config init`). Embedding, reranking, and LLM tasks use independent `[models.*]` cells over OpenAI-compatible HTTP; with no embed/rerank cell, wet falls back to local ONNX models. Search and browser backends are chosen with environment variables on the server host. MCP clients never see this file.

## Next steps

- [Setup](/servers/wet/setup/) -- start an instance and register it with a client
- [Tools reference](/servers/wet/tools/) -- every tool and action
- [Troubleshooting](/servers/wet/troubleshooting/) -- common problems
