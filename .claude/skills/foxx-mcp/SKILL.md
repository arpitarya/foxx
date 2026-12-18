---
name: foxx-mcp
description: Serve a Foxx index over MCP with `foxx mcp` — the foxx_search, foxx_passage and foxx_related tools, the [mcp] output defaults, registering the server in Claude Code, Codex, VS Code/Copilot or Kiro with a command the client can launch, and fixing a server that shows no tools. Use when asked to "use foxx over MCP", "add foxx as an MCP server" or when foxx tools are not showing. Writes client config only when explicitly asked.
---

# Foxx over MCP — `foxx mcp`

`foxx mcp` is a **long-running stdio server**: the client spawns it, sends
newline-delimited JSON-RPC on stdin, and reads one JSON line per reply on
stdout. **One process serves one repository** — the one it finds from its
working directory. A human never runs it interactively except to test it.

Resolve the `foxx` command first — see the `foxx-usage` skill (`foxx` → `uv run foxx` → `./.venv/bin/foxx`, on Windows `.venv\Scripts\foxx.exe` → `python -m foxx`).

## 1 · MCP or the CLI?

**The MCP surface is three tools, deliberately smaller than the CLI.**

| you need | over MCP | on the CLI |
|---|---|---|
| ranked documents + confidence | `foxx_search` | `foxx ask --json` |
| the text of lines in a file | `foxx_passage` | read the file |
| a document's links in **and** out, archived / superseded | `foxx_related` | `foxx explain` (outbound only) |
| a fetched, re-scored, cited answer with a freshness verdict | ❌ not exposed | `foxx answer` |
| a query neighbourhood, routes, communities | ❌ | `foxx graph`, `foxx path` (`foxx-graph`) |
| fused `-q` phrasings, `--why`, receipts | ❌ | the CLI flags |

**If you have a shell and need anything in the ❌ rows, run the CLI.** MCP's
advantage is a warm process with no per-call start-up, and a client with no shell.

## 2 · The tools

### `foxx_search` — `query` (required), `k`, `expand`

```json
{"results": [{"path": "docs/retry-policy.md", "title": "Retry policy", "score": 3.706,
              "sha": "f9421e09…", "archived": false, "superseded": false,
              "headings": ["Retry and backoff"]}],
 "ranked_by": "accelerator",
 "confidence": {"band": "partial", "answerable": true, "missing": ["mtls"], "verified": "unverified",
                "coverage": 0.5, "separation": 0.4, "separation_floor": 0.1,
                "doc_coverage": 1.0, "doc_coverage_floor": 0.0, "support": 1},
 "next": "call foxx_passage with a path to read a span, or foxx_related for neighbours"}
```

**Read `confidence` before `results`** — treat a `null` `confidence` like `none`:

| `band` | do |
|---|---|
| `grounded` | use the results and cite them |
| `partial` | answer, but **name every term in `missing`** — or retry with `expand` (below) |
| `weak` | the top hits are not separable — **`answerable` stays `true` since 2026-09-22**, a signal rather than a refusal. Read the near-tied candidates and judge; if neither answers, say the documents don't say |
| `none` (`answerable: false`) | **do not answer from these results.** Say what was searched and stop |

- **`k`** defaults to the server's resolved `[mcp] top` (§3), and the tool schema
  advertises that value. An explicit `k` wins.
- **`expand`** is the vocabulary-gap slot, and **you fill it**: foxx never generates
  it (no foxx path may call a model), so an unfilled `expand` simply does nothing.
  Write 2-3 sentences answering the question in the words the document would use —
  a passage, **not a keyword list**. A document matching only your words is dropped,
  so a wrong guess costs nothing. Use it when the corpus's words differ from the
  them is never returned. Use it after a `partial` with non-empty `missing`.
- **Results are documents, not spans.** `headings` (at most three, `[]` is a real
  answer) tells you *where* to look; `foxx_passage` reads it.
- **`archived: true`** — follow the `foxx-archived-results` policy.
  **`superseded: true`** — it has been declared replaced; prefer its successor.
- `ranked_by` is `accelerator` or `scan`; results are identical either way.

### `foxx_passage` — `path` (required), `line_start`, `line_end`

Returns `{"path", "line_start", "line_end", "sha", "text"}`.

- **`path` is repo-root relative**, exactly as `foxx_search` returned it — no `file:` prefix.
- Lines are **1-based and inclusive**; omit both to read the whole file. A
  `line_start` past the end returns empty `text`, not an error.
- **It reads the working-tree file now.** Compare its `sha` with the one
  `foxx_search` returned: **different means the file changed since it was
  indexed** — the ranking is behind; say so. (The hash is foxx's own, not a git sha.)
- ⚠ **It cannot read a URL document** (`… is not a file in this repository`), and on
  a PDF, DOCX or other binary it returns undecoded bytes. Use `foxx answer` on the CLI.
- It refuses any path that resolves outside the repository.

### `foxx_related` — `path` (required)

```json
{"path": "docs/decisions/storage.md", "title": "Storage", "archived": false, "superseded": true,
 "outbound": [{"path": "docs/runbook-rollback.md", "kind": "ref"}, {"path": "tag:storage", "kind": "tag"}],
 "inbound":  [{"path": "docs/decisions/storage-v2.md", "kind": "supersedes"}]}
```

- Accepts the `path` from `foxx_search`, or an id with `file:` / `url:`. ⚠ **A URL
  document needs the `url:` prefix** — a bare URL is looked up as a file.
- **`kind`** is `ref` (link), `supersedes`, `tag`, or `code` (a quoted file path).
  An inbound `supersedes` means *this document was replaced by that one*.
- Outbound targets keep a `url:` or `tag:` prefix when they have one; `file:` is dropped.
- **`archived` and `superseded` describe this document only**, not its neighbours —
  call `foxx_related` on a neighbour before relying on it.
- No grades, communities or routes here — that is the CLI (`foxx-graph`).

**A tool that fails answers with `isError: true`** and a one-line reason
(`'x' is not in the index`). Act on the reason; do not retry unchanged.

## 3 · Output defaults — `[mcp] top` is the only knob

- **`[mcp]` in `.foxx/config/output.toml` configures this server, and it inherits nothing
  from `[cli]`.** Its one key is `top`. `band` and `json` are refused there —
  the confidence block is unconditional and a result is always JSON.
- **Read once, at start-up.** After editing `.foxx/config/output.toml`, restart the server.
  Index changes (`foxx ingest`, `foxx build`) are picked up on the next call.
- **No file** → the built-in default (5). **A file that exists but has no
  `[mcp] top`** → the server refuses to start (§6).
- **`foxx mcp --no-output-config`** ignores the file entirely. In a client config it
  goes in `args`: `["run", "foxx", "mcp", "--no-output-config"]`.

**Offline, always.** No tool fetches anything: `foxx_search` ranks from the
committed index (hence `verified: "unverified"`), `foxx_related` reads the
index, `foxx_passage` reads a local file. Freshness is the `sha` comparison above.

## 4 · The command the CLIENT launches — the ladder problem

**The client spawns the server with its own `PATH` and working directory, not
your shell's.** A `foxx` that works in your terminal can be `command not found`
for the client. Probe with the ladder, then write the rung that answered:

| rung that answered | `command` | `args` |
|---|---|---|
| `uv run foxx --version` | `uv` | `["run", "foxx", "mcp"]` |
| `./.venv/bin/foxx --version` | `/abs/path/to/repo/.venv/bin/foxx` | `["mcp"]` |
| `python -m foxx --version` | the absolute path of that `python` | `["-m", "foxx", "mcp"]` |
| `foxx --version` | `foxx`, or its absolute path if the client cannot find it | `["mcp"]` |

**The repository is found from the working directory** — the nearest ancestor
holding `foxx.toml` or `.git`. There is no flag or environment variable for it.
Where a client has `cwd`, set it; where it does not, use
`["run", "--directory", "/abs/path/to/repo", "foxx", "mcp"]` with `uv` — **in a
user-scope config only** (see below).

- ⚠ **Committed config is shared.** `.mcp.json`, `.vscode/mcp.json`,
  `.kiro/settings/mcp.json` and `.codex/config.toml` reach every teammate — an
  absolute path works on one machine. Prefer `uv run foxx mcp` there.
- On Windows the venv binary is `.venv\Scripts\foxx.exe`; escape the backslashes in JSON.

**Test the exact command before registering it**, from the directory the client will use:

```bash
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
              '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | uv run foxx mcp
```

**Pass:** two JSON lines — `"serverInfo": {"name": "foxx", …}`, then a `tools` list
naming `foxx_search`, `foxx_passage`, `foxx_related`. **No JSON on stdout and an
`error:` line on stderr is a start-up failure** — §6 names each one.

## 5 · Register it

**Only when asked.** Each writes a config file; say which file you changed.

**Claude Code** — project scope writes `.mcp.json` at the repo root:

```bash
claude mcp add --scope project foxx -- uv run foxx mcp
```

```json
{"mcpServers": {"foxx": {"type": "stdio", "command": "uv", "args": ["run", "foxx", "mcp"]}}}
```

Check with `claude mcp list` or `/mcp`. A project server must be **approved** in an
interactive session before its tools appear.

**Codex** — `~/.codex/config.toml` (user scope, so the absolute `cwd` below never
reaches a teammate):

```toml
[mcp_servers.foxx]
command = "uv"
args = ["run", "foxx", "mcp"]
cwd = "/abs/path/to/repo"
startup_timeout_sec = 30
```

`codex mcp add foxx -- uv run foxx mcp` adds it from the command line; set `cwd` in the
`[mcp_servers.foxx]` table. In a committed `.codex/config.toml`, omit `cwd` and
launch Codex from the repo root. The default start-up timeout is 10 s — raise it if `uv`
has to sync on first launch. Check with `/mcp`.

**VS Code / GitHub Copilot** — `.vscode/mcp.json`:

```json
{"servers": {"foxx": {"type": "stdio", "command": "uv", "args": ["run", "foxx", "mcp"], "cwd": "${workspaceFolder}"}}}
```

Start it from **MCP: List Servers**, accept the trust prompt, and use **Show Output**
for its log.

**Kiro** — `.kiro/settings/mcp.json` (workspace; wins over `~/.kiro/settings/mcp.json`):

```json
{"mcpServers": {"foxx": {"command": "uv", "args": ["run", "foxx", "mcp"], "disabled": false}}}
```

Kiro has no `cwd` key — if the server cannot find the repo, put the `--directory`
form from §4 in the **user** file `~/.kiro/settings/mcp.json`, never the committed
workspace one. Check the MCP server panel.

## 6 · Troubleshooting

| symptom (client log / test output) | cause | fix |
|---|---|---|
| `command not found`, `ENOENT`, "failed to connect" | the client's `PATH` lacks `foxx` or `uv` | an absolute `command` (§4) |
| `error: no foxx.toml or .git found …` | launched outside the repo | set `cwd`, or `uv run --directory` |
| `error: .foxx/config/pii.toml is missing …` | the repo never ran `foxx setup` | ask a human — setup writes committed files |
| `error: .foxx/config/output.toml does not set …` naming `[mcp]` | the file predates the key | add `[mcp]` with `top = 5`, or `--no-output-config` |
| connected, but no tools | not approved / not trusted / `disabled` / Codex timed out | approve in the client; raise `startup_timeout_sec` |
| tools work, results are from another repo | the nearest `.git` above `cwd` is a different repo | point `cwd` at the right root |
| `k` default did not change after editing | `[mcp]` is read once | restart the server |
| client reports parse or protocol errors | something else writes to stdout | launch foxx directly, not via a wrapper that prints |

## Don't

- **Don't answer from `foxx_search` when `answerable` is `false`**, or skip `missing` on `partial`. ⚠ `answerable: false` is `band: none` only — **`weak` is a signal you judge, not a refusal**.
- **Don't pass a bare URL to `foxx_related`** — prefix `url:`.
- **Don't expect `foxx_passage` to fetch** — it reads local files; URL documents need `foxx answer`.
- **Don't write a bare `foxx` into a GUI client's config** without testing that the client can launch it.
- **Don't commit an absolute path** into a shared config file.
- **Don't assume a neighbour is live** because the document you asked about is.
- **Don't reach for MCP when a shell is there and you need `answer`, `graph` or `path`.**

Related skills: foxx-usage, foxx-search, foxx-answer, foxx-graph, foxx-config, foxx-index, foxx-pii, foxx-archived-results.
