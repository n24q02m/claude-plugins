---
name: wet
description: "Vận hành wet — MCP server hỗ trợ cả stdio (`wet mcp`) lẫn Streamable HTTP (`wet server start` / `wet mcp --http`) qua CLI control plane `wet`: start/stop/status/doctor, fetch docs web & library docs (web scraping, library-docs, crawl4ai, searxng), warmup cache. Không có auth/logout."
---

# wet — MCP server (stdio & HTTP) + control-plane CLI

wet hỗ trợ cả **stdio** (`wet mcp`, để MCP client tự spawn một tiến trình) lẫn **Streamable HTTP** (`wet server start` hoặc `wet mcp --http` tại `http://127.0.0.1:8000/mcp`). Plugin Claude Code dùng entry HTTP kết nối tới `WET_URL`. Chạy `wet` không subcommand chỉ in usage (rc 0).

## Lệnh chính
- `wet --help` — xem toàn bộ subcommands; `wet -V` — in phiên bản
- `wet mcp` / `wet mcp --http [--host H] [--port P]` — chạy MCP server trực tiếp qua stdio hoặc Streamable HTTP (foreground)
- `wet server start|stop|status` — vòng đời server HTTP (`start`: detached, `--foreground` để giữ tiến trình; `status`: pid/lock/HTTP liveness)
- `wet doctor [--json]` — chẩn đoán cấu hình, store và backend cục bộ
- `wet config init|path|show|get|set` — cấu hình `~/.n24q02m/wet/config.toml` (`get`/`set` dùng key dạng `server.port`)
- `printf '%s' "$TOKEN" | wet token hash` — đọc token từ stdin (hoặc prompt ẩn khi chạy trên terminal; token đưa qua argv bị từ chối vì sẽ nằm trong shell history) rồi in scrypt hash để dán vào `[server] token_hash` (mode `token`) hoặc `token_hash` của user trong `users.toml` (mode `multi`)
- `wet users path` — in đường dẫn `users.toml`
- `wet docs list|reindex|import|reembed` — bảo trì docs store, chạy trực tiếp trên SQLite (không cần server)
- `wet docs import-source <source>` — index docs từ git repo (URL hoặc clone local, `#ref`), thư mục local hoặc spec OpenAPI/Swagger (không cần server); qua MCP là tool riêng `docs_import_source` (tool ghi, thay chunk của `library`/`version`; bị tắt khi server chạy `auth = "multi"`), không phải action của `search`
- `wet manifest show|verify` — in tool manifest MCP dạng canonical (bytes để ký) hoặc kiểm tra nó với Sigstore bundle
- `wet search "<query>"` — gọi server đang chạy qua MCP; server down thì in hint và exit 2
- `wet warmup` — auto-setup (browser lần đầu; SearXNG chỉ khi bật `WET_AUTO_SEARXNG`), rồi kiểm tra cell model cloud hoặc pre-download model local để tránh chậm lần đầu

## Ghi chú
- Repo + CLI: `wet`; distribution PyPI là `n24q02m-wet` (`uvx --python 3.13 --from n24q02m-wet wet …`). Console scripts: `n24q02m-wet`, `wet`, `wet-mcp` (legacy alias) — cả ba chạy cùng một CLI.
- Data/config dir: `~/.n24q02m/wet` (tự migrate một lần từ `~/.wet`: `config.toml`, `docs.db`, cache).
- Lệnh `auth`/`logout` không tồn tại trong CLI (`wet doctor` kiểm tra sức khỏe cấu hình/backend; `wet server status` kiểm tra HTTP server; `wet warmup` chuẩn bị backend). Google Drive sync thuộc về better-drive, không thuộc wet.
