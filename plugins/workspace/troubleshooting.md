# Workspace MCP -- Troubleshooting

Common issues specific to workspace. For problems shared across the stack, see the [general troubleshooting guide](/get-started/troubleshooting/).

## "Access blocked: This app is not verified"

Your OAuth consent screen is still unpublished. Add your Google account as a test user in the Cloud Console (APIs & Services > OAuth consent screen > Test users), or publish the consent screen.

## `redirect_uri_mismatch`

Google binds redirect URIs to the OAuth client **type**. Stdio needs a **Desktop app** client, because consent returns to a loopback address. HTTP needs a **Web application** client. Do not point one machine's stdio and HTTP deploys at the same client. If the type is right, check the Web client's authorized redirect URIs against the one named in Google's error page, matching scheme and path exactly.

## No browser opens on first run

The server never opens a browser itself. On the first stdio run it prints `Google authorization required. Open <url> in a browser to continue.` on stderr and waits for the consent before it serves MCP. Open that URL on the same machine, because the consent server listens on `127.0.0.1`. A container cannot complete this flow: authorize once via a plugin/`npx` install outside Docker and mount the resulting `~/.workspace` directory into the container (the stored refresh token is reused afterwards), or run HTTP mode and consent with `workspace auth --user <namespace>` on the server host.

## A Workspace API returns 403

The API is most likely not enabled on your Cloud project -- enable it under APIs & Services > Library and retry.

If the API *is* enabled and the error reads `Request had insufficient authentication scopes`, the grant is the next suspect: Google never widens a token it has already issued, and a user may withhold individual restricted scopes at the consent screen. Re-authorize that account with `config(action="account_add")`, signing in as the same account; the record is replaced in place.

## Calls act on the wrong account

Pass `account="<email>"` explicitly on the call. `config(action="account_list")` shows every configured account and which is primary; `config(action="account_set_default", account="<email>")` changes it.

Naming an account that is not configured returns an error naming it -- the call is never rerouted to the primary, so a wrong-account result means the wrong `account` was passed or omitted.

## `config(action="status")` still says `awaiting_setup`

The consent never completed. In stdio, restart the server (while no account is configured it starts the consent flow on startup) or run `workspace auth` on the host; `config(action="setup_start")` returns the same instruction. In HTTP, consent is not served over the endpoint: run `workspace auth --user <namespace>` on the server host for that user. If consent completed but the state did not move, call `config(action="setup_complete")` to re-check.

## Docker container starts in HTTP mode when you wanted stdio

Published images are built from the last Dockerfile stage, `http`, so `MCP_TRANSPORT=http` and `PORT=8080` are baked in, and there is no separate `:stdio` tag. Override it on the run: `docker run -i --rm -e MCP_TRANSPORT=stdio n24q02m/workspace:<version>`. See [setup](/servers/workspace/setup/).

## HTTP requests are rejected with 401

In HTTP mode every request must carry `Authorization: Bearer <your-token>`, and the token must match a `token_hash` in the users file (`WORKSPACE_USERS_FILE`, default `~/.hull/users.toml`). A 401 on the endpoint means the header is missing or malformed, or the token matches no user in that file. A 403 means the matching user has `enabled = false`, and a 429 means the user is over their `rpm` limit. Credentials for a user are isolated per namespace, so a valid token with no consent yet reports `awaiting_setup` instead; run `workspace auth --user <namespace>` on the host.

## HTTP server refuses to start

HTTP startup fails when `CREDENTIAL_SECRET` is missing, because each user's credential store derives its encryption key from it. Keep it stable across restarts: changing it makes previously stored credentials unreadable. Set the Web client pair (`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`) as well; adding an account with `workspace auth --user` fails without it.

## Adding questions to a form does nothing

`forms(action="create")` takes only a `title` (and an optional `documentTitle`). Questions are added afterwards with `forms(action="batchUpdate")`. Responses are read-only -- the Forms API cannot create one -- and listing or deleting forms goes through `drive`, not `forms`.

## Writing to a spreadsheet fails

`sheets` supports both read (`getText`, `getRange`, `getMetadata`) and write (`create`, `updateRange`, `appendRows`, `clearRange`, `addSheet`) actions; `drive` handles deleting or trashing entire spreadsheet files.

## Transport mismatch / duplicate entries in `/mcp`

Claude Code matches MCP servers by **endpoint**, not by name. Installing the plugin *and* adding a Docker or HTTP override loads both. Pick one method and uninstall the other. See [setup](/servers/workspace/setup/).

## Filing a bug

Open an issue on [n24q02m/workspace](https://github.com/n24q02m/workspace) with your OS, server version, transport mode, and the last 50 lines of stderr.
