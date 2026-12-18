# foxx-engine — the Node read plane

> **foxx** is pronounced **"fox"**. It is the index for the playbook of how an AI agent should work.

Read a [foxx](https://github.com/arpitarya/foxx) index from Node. **The command
is `foxx`; the package is `foxx-engine`** — `foxx` was taken on npm in 2016.

## Install it

**`npm install foxx-engine` is the one way to install the Node reader.** The
Python package does not carry it and `foxx setup` does not write it into your
repository. Setups through 4.1.0 vendored a copy into `.foxx/node/` and a
`.foxx/foxx` shim; the next `foxx setup` removes both, and only what it wrote.

```console
$ npm install foxx-engine            # or add "foxx-engine" to your package.json
$ npx foxx find rollback
$ npx foxx ask "how do we roll back a release" --band
$ npx foxx answer "retry policy" --json
```

The package's `bin` is `foxx`, so `npx foxx …` (or `node_modules/.bin/foxx …`)
runs it from anywhere inside a repository that has a foxx index — it finds the
index by walking up from the current directory. **A repository pins it the
way it pins anything else**: list `foxx-engine` in your own `package.json`, or a
workspace member's. Node ≥ 22; one package install, after which it reads the
index offline.

**Without a repository, or to try it:**

```console
$ npx foxx-engine --version
```

**As a library:**

```js
import { open } from 'foxx-engine'
const ix = await open('.')
await ix.find('rollback', { top: 5 })
```

🔴 **`foxx.mjs` is GENERATED. Do not edit it.** It is rebuilt from foxx's sources
at publish time. To see what it does, read `node/foxx.mjs` and `node/src/**` in
the foxx repository at the matching tag — or regenerate it and compare bytes:

```console
$ python -m foxx.store.nodebundle node node/dist
```

## What it is

A foxx index is a small, plain-text index committed to git — statistics about
your documents, never the documents. Python writes it; **Python or Node reads
it, and the two are held byte-equal by a differential law.**

- **Zero dependencies, and no build step *for you*.** There is no
  `dependencies` key in the published `package.json` at all. Foxx's own release
  pipeline has a bundler; nobody installing the package does, and nothing is
  compiled on your machine.
- **One artefact, not a module tree.** What npm installs is one generated
  file, so a tampered reader is detectable by rebuilding it.
- **It never fetches, and it writes one thing: the derived plane.** `foxx
  build` rebuilds the gitignored `.foxx/runtime/` from the committed index,
  byte-identical to Python's build, under the same write lock, and `--fast`
  then answers from it. `ingest`, `add`, `enrich` and every other write verb
  belongs to Python foxx, and typing one here tells you so rather than saying
  *unknown command*.
- **Same answers as Python.** Same ids, same order, same locators, same band;
  scores equal after `round(9)`, which is the sort key's own resolution.
- **Two things it deliberately does not do.** It cannot read a document that
  needs a decoder (a `.pdf`, a `.xlsx`, your own `.foxx/decoders/*.py`), so
  `answer` **declines** to cite one rather than quoting line numbers into text
  the index never held; and it never touches the network.

## Two `foxx` commands on one PATH

Python's `foxx-engine` installs a `foxx` too, with a **different verb set**.
`--version` names the runtime, so no bug report is ever ambiguous:

```console
$ foxx --version
foxx 2.0.0 (node 24.13.0)
```

`foxx doctor` (Python's) reports when a Node `foxx` sits earlier on your PATH.

## Verbs

`find` · `ask` · `answer` · `explain` · `graph` · `path` · `mcp`

`foxx mcp` serves the index over the Model Context Protocol on stdio —
`foxx_search`, `foxx_passage`, `foxx_related` — so an agent can query it with no
glue. `verify`, `--why`, `--receipt` and `--journal` have no Node twin; they are
Python's.
