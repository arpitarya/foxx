# Foxx for VS Code

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

Your repository's [foxx](https://github.com/arpitarya/foxx) index, in the editor.
It works in every workspace folder that has a committed `.foxx/index/`.

## What it adds

| feature | what you get |
|---|---|
| **MCP for agent mode** | `foxx mcp` is registered automatically. Copilot agent mode, and any other MCP client in VS Code, gets `foxx_search`, `foxx_passage` and `foxx_related`. No `.vscode/mcp.json` needed. |
| **Foxx: Search the index** | Ask a question and get the ranked documents. Picking one opens it at the heading that matched. |
| **Go to Symbol in Workspace** (`Ctrl+T`) | The same search, through the language server. VS Code filters this list by the result's title, so the command above is the better search. |
| **Hover on a link** | The linked document's title, whether it is archived or superseded, its commit date, and how many documents link to it. |
| **Find All References** (`Shift+F12`) | Backlinks: every document that links to this one, at the line where the link is. |
| **Warnings** | A link to an archived or superseded document is flagged as you type. |

## Install

Download `foxx-<version>.vsix` from the
[GitHub release](https://github.com/arpitarya/foxx/releases), then:

```console
code --install-extension foxx-<version>.vsix
```

## Requirements

- VS Code 1.101 or later.
- `foxx` on your `PATH`: `pip install foxx-engine`. If it lives somewhere else, set `foxx.command` to its full path.
- A repository with a foxx index. Run `foxx setup` and then `foxx ingest` once.

The extension runs `foxx mcp` and `foxx lsp`. It has no index logic of its own,
and it reads nothing over the network.

## Settings

| setting | default | |
|---|---|---|
| `foxx.command` | `foxx` | the foxx executable |
| `foxx.mcp.enable` | `true` | register the MCP server |
| `foxx.lsp.enable` | `true` | run the language server |
| `foxx.search.debounceMs` | `200` | how long the search waits after a keystroke |

## Other editors

`foxx lsp` is a standard stdio language server, so any LSP client can run it.
In Neovim, for example:

```lua
vim.lsp.start({ name = "foxx", cmd = { "foxx", "lsp" }, root_dir = vim.fs.root(0, ".foxx") })
```
