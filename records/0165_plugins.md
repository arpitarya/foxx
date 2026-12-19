---
type: Standing Record
kind: component
name: SR-PLUGINS
title: "SR-PLUGINS (0165) — plugin packages: declared, pinned, refused loudly"
description: "Only the engine is mandatory. Every decoder, fetcher and extension package is declared per repository in a committed `.foxx/config/plugins.toml`, pinned to a version and digest, loaded by one fixed import name, and refused loudly when missing or drifted — so two machines on one repository can never build different indexes."
status: accepted
date: 2026-10-19
amended: 2026-10-24
feature: plugin packages — the declaration, its verification, the loader and the scan that proposes it
owns: [src/foxx/plugins.py@c6fb5c05f8cf, .foxx/config/plugins.toml@dfcc0bc35391, tests/test_plugins.py@c4f60f6c927c, tests/test_plugin_fence.py@4d9525f3a1d3, tests/test_plugin_packages.py@6780a24dd0a8, tests/test_plugin_registry.py@ffb42f855e3a]
laws: [L2, L4, L5, L12]
timestamp: 2026-10-19T00:00:00Z
content_sha: f74950b9e164d0d549ac1d55b966eacc2c89ef78f1c6301d6a482b8ceaa135ba
ratifies: "Arpit, 2026-10-19 (Cowork), on W-289: 'maybe we can build out a mechanism of extensions, decoders, plugins, and fetchers as separate packages that can be plugged into Fox' -> 'I want to go with the third option' (C: declared, pinned, committed) -> 'i like the recommendation now create a list what are mandatory and what are optional. because we dont need all' -> 'foxx-decoder-json and config should also be optional only use if needed' -> 'okay file a work item for this', given in reply to confirming the SR-LAW-2 wording"
---

<!-- COMPONENTS-START — GENERATED from records/README.md's OWNERSHIP and DESCRIBES tables by scripts/gen-components.py. Do not edit by hand: change the table, then run `python scripts/gen-components.py --write`. -->

**Owns** — the components this record decides:

- [`.foxx/config/plugins.toml`](../.foxx/config/plugins.toml) · file
- [`src/foxx/plugins.py`](../src/foxx/plugins.py) · file
- [`tests/test_plugin_fence.py`](../tests/test_plugin_fence.py) · file
- [`tests/test_plugin_packages.py`](../tests/test_plugin_packages.py) · file
- [`tests/test_plugin_registry.py`](../tests/test_plugin_registry.py) · file
- [`tests/test_plugins.py`](../tests/test_plugins.py) · file

<!-- COMPONENTS-END -->

# SR-PLUGINS — plugin packages: declared, pinned, refused loudly

## §1 — For humans

**foxx-engine reads Markdown and prose on its own. Everything else is a package your
repository declares.** A PDF reader, an Office reader, the two URL fetchers — each is
a separately published package (`foxx-decoder-pdf`, `foxx-fetcher-cdp`, …), and a
repository runs one only when its committed `.foxx/config/plugins.toml` names it, at exactly
one version and digest.

**The point is that two machines cannot disagree.** A package somebody happened to
install and nobody declared never runs. A declared package that is missing, or
installed at a different version, or whose files differ from the pin, stops foxx with
the one line that fixes it. `foxx setup` scans your sources, writes the declaration,
and prints that line; it installs nothing.

**Your own file still wins.** A `.foxx/fetchers/http.py` or `.foxx/decoders/pdf.py` in
your repository overrides the package of the same name.

```mermaid
flowchart LR
    S["foxx setup<br/>scans the sources"] --> T[".foxx/config/plugins.toml<br/>(committed: name · version · digest)"]
    T --> V{"installed, and equal<br/>to the pin?"}
    V -->|no| E["hard error<br/>+ the pip install line"]
    V -->|yes| L["load by its ONE import name<br/>foxx_&lt;kind&gt;_&lt;subject&gt;"]
    O[".foxx/fetchers/&lt;name&gt;.py<br/>.foxx/decoders/&lt;name&gt;.py"] -->|overrides| L
    U["installed, NOT declared"] -.->|never consulted| L
```

<details>
<summary><b>ASCII twin</b> — the same diagram, for terminals, diffs, and any reader without a Mermaid renderer</summary>

```text
  foxx setup (scans the sources)
        |
        v
  .foxx/config/plugins.toml   (committed: name, version, digest per package)
        |
        v
  installed, and equal to the pin? --no--> hard error + the pip install line
        | yes
        v
  load by its ONE import name: foxx_<kind>_<subject>   <-- .foxx/fetchers/<name>.py
        ^                                                  .foxx/decoders/<name>.py
        :                                                  (your file overrides)
  installed but NOT declared  .....never consulted.....
```

</details>

### Examples

This repository's own declaration, written by `foxx setup` from its sources (trimmed):

```console
$ foxx doctor | grep plugins
[OK] plugins declared: 12 package(s) declared (12 first-party, 0 third-party): foxx-decoder-config, foxx-decoder-html, foxx-decoder-image, foxx-decoder-json, foxx-decoder-mail, foxx-decoder-office, foxx-decoder-pdf, foxx-decoder-sheet, foxx-decoder-svg, foxx-extension-table, foxx-fetcher-cdp, foxx-fetcher-http
[OK] plugins installed: 12 declared package(s), each installed at its pin
[OK] plugins cover sources: every format in the sources has a declared package
```

---

## §2 — For agents

### Context

[SR-LAW-2](0004_LAW-2-zero-cost.md)'s old form refused anything optional: one install
carried all seventeen decoders and both fetchers, so two clones could never differ by
what they had installed. It also meant every repository carried code for formats it
never held, and that `foxx setup` seeded copies of decoders and fetchers into the
consumer's tree — copies an engine fix could never reach again.

Arpit's ruling of 2026-10-19 (W-289) chose option **C — declared, pinned, committed**
over **A** (repository-local files only, no packages) and **B** (packages discovered
through entry points). B fails L4: what ran would be a function of what the machine
had installed. SR-LAW-2 was amended in the same ruling: *a capability may be opt-in
only when the committed repository chooses it; no capability may depend on what a
machine happens to have installed.* This record is the mechanism that makes that
sentence true.

### Decision

**P2. The declaration is `.foxx/config/plugins.toml`, committed.** One `[[package]]` row per
package: `name`, `version`, `digest`, and — for a third-party decoder only —
`suffixes`. A first-party row may not restate its suffixes: the first-party table is
`src/foxx/constants.toml [plugins.packages]`, fixed identity a repository cannot
redefine. A row with an unknown key, a duplicate name, or two packages claiming one
suffix is refused by name. The file is parsed once per process while it is
unchanged, before any package runs — the cache is keyed on its stat, as
`decode.registry()`'s is on `.foxx/config/formats.toml`, so a long-lived `foxx mcp` or
daemon sees an edited declaration (phase 2) ([SR-DOTFOXX](0102_foxx-directory.md)
declares the child).

**A row with `kind = "index"` is an index pin, not a package that runs** (W-299,
2026-10-25): a package that ships a foxx index segment — data, never code. Its keys,
its refusals and its runtime are [SR-PKG-INDEX](0166_pkg-index.md)'s (decisions 2,
7 and 8); this record contributes the file, the RECORD-line digest form P4 uses,
and P4's verb-wide refusal, which `plugins.require` applies to index rows too. A
`kind` with any other value is refused: a decoder, fetcher or extension package's
kind is its name.

**P3. Declared, never detected.** A package runs only when declared. An installed
package nobody declared is never consulted — there is no fallback to *"whatever is
installed"*. The decoder registry imports a module only from a declared package
(`decode._packaged_decoders`), and the type allowlist in force is *prose plus every
suffix a declared package claims* ([SR-TYPES](0128_types-list.md) decision 1). **No
`.foxx/config/plugins.toml` at all means prose only — not an error**: `foxx ingest` and `foxx
doctor` say so in one line with `foxx setup` as the lever (W-289's first hazard; Arpit's
call in the phase-2 brief). A `.foxx/config/formats.toml` binding to a first-party module whose
package is undeclared reads nothing and is not an error either
([SR-DECODE](0139_decode.md) decision 25).

**P4. Missing or drifted is a hard error.** A declared package that is not installed,
installed at a version other than the pin, pinned without a digest, or whose files
hash to another digest, is a `FoxxError` naming the package, the expected version and
digest, and the install line. A first-party package must be pinned at foxx's own
version. A declared package whose dependency is undeclared is the same error. `foxx
doctor` and `foxx setup` still run, and report it; every other verb that needs the
package refuses. **Built verb-wide in phase 2**: `cli._require_plugins` runs
`plugins.require(root)` beside the PII gate, before any handler reads the repository,
for every verb except `PLUGINS_EXEMPT` — `setup`, `doctor`, `tune`, `output`, `hooks`
and `daemon`, which neither read the index nor decode (a daemon's re-index is an
`ingest`, and refuses). The registry calls `require` too, once per build, so a library
caller that skips the CLI meets the same refusal before a decoder runs. The `plugins
declared` row stays a **warning** when the file is missing — prose only is a legal
state — rather than the error phase 1 anticipated.

**The digest** is `sha256:` over the import package's files in the line format the
wheel's `RECORD` uses — `<path>,sha256=<urlsafe base64>` — sorted, with CRLF read as
LF. It is computed from the files `importlib.util.find_spec` locates, **never by
importing the package**, and it is **not** the hash of the `RECORD` file itself, which
also lists `INSTALLER` and `direct_url.json` and so differs between pip, uv and an
editable checkout of the same release.

**P5. Never silent.** A suffix present in the configured sources that a first-party
package reads and no declared package does is reported with its count and the package
that reads it: by `foxx doctor` (the `plugins cover sources` row) and by `foxx ingest`
on stderr, one line per suffix with the count and the package, every run
(`plugins.notes`; [SR-INGEST](0106_ingest.md) decision 4b). A consumer file in
`.foxx/decoders/` that reads the suffix silences it. **Such a file is not a skip** —
a skip is written into `.foxx/.foxxignore`, and a generated line there would keep the
file out after the package is declared. A corpus that loses its PDFs looks exactly
like one that never had any.

**P6. `foxx setup` scans and proposes; it installs nothing.** It walks the paths
`.foxx/sources.yaml` lists — the same roots and hand-written `.foxxignore` lines
ingest honours, **pruning an ignored directory rather than entering it** — reads the
`fetch` and `decoder` of each URL entry there, adds the HTML decoder for any fetcher, closes
over dependencies, writes the declaration and prints **one** install line. On a later
run it adds a row the sources now need, pins a row that has no digest once its package
is installed, and removes nothing. **`foxx setup --pin`** re-pins every row from what is
installed — the one deliberate act after an upgrade, never implicit. No network from
foxx (L5). **It never proposes an index row** (SR-PKG-INDEX d2): no source names an
index nobody declared, so `foxx setup --index <pypi name>` writes one only when told.

**P7. Discovery by one fixed import name.** A package named `foxx-<kind>-<subject>` is
imported as `foxx_<kind>_<subject>` and by nothing else. **No entry-point scan**, so an
installed package foxx was not told about has no way in. A fetcher is loaded as a fresh
module per call, never registered in `sys.modules`, because its `configure()` writes
module globals. **A decoder module is imported normally** (`plugins.load_decoder`,
`<import name>.<module>`, phase 2), after `verify`: decoders are functions of
`(raw, rel_path)`, and their siblings import each other by name —
`foxx_decoder_config.toml` imports `foxx_decoder_json.json`. P4's closure check is what
keeps that graph inside the declaration.

**P8. Precedence: the consumer's file, then the declared package, then nothing.**
`.foxx/fetchers/<name>.py` beats the package declaring `fetch=<name>`;
`.foxx/decoders/<module>.py` beats the declared package carrying that module, and the
package is then not imported for that module at all. Both halves are built; the
decoder half is `decode.registry()` and `decode.decoder_named()` (phase 2).

**P10. A fetcher package stays import-isolated.** It imports nothing from `foxx` and
depends on nothing ([SR-FETCHER](0117_fetcher.md) decision 1); foxx executes one only
when a URL line names it, through `plugins.load`, on a fenced path. **No offline path
reaches one** — `foxx ingest --no-fetch` and `foxx doctor` locate and hash a declared
fetcher and never run it — which is how [SR-CDP-FETCHER](0118_cdp-fetcher.md) decision
9 stays true with the WebSocket code in a separate distribution. A declared fetcher
without a declared `foxx-decoder-html` is a `foxx doctor` error: every fetcher emits HTML.

**P11. Lockstep.** Every first-party package is released on foxx's own version, built
from this one tree, and published by the same workflow
([SR-WORK-RELEASE](0063_WORK-release.md) decision 15: six names become twenty-one).
Independent versions would need a compatibility matrix; refused.

**P12. The register names the distribution.** REGISTER's `decoder` column gains the
package — `pkg:foxx-decoder-pdf@4.2.0/pdf@3`, then W-288's extension tail
(`+limits@1`) — so a committed row says which distribution read it
([SR-INGEST](0106_ingest.md) decision 22). **The package version names; it does not
key** (Arpit, 2026-10-20, ruling 1): the reuse key is the column's string without its
`pkg:<dist>@<version>/` head — `<module>@<VERSION>+<ext tail>` — so a lockstep release
re-extracts nothing ([SR-DECODE](0139_decode.md) decision 25). Both come from one
`decoderdigest.of`, so the module and tail they name cannot disagree.

**P13. The L4 gate.** Two environments on one repository, one with an extra undeclared
package installed, build byte-identical indexes; one with a declared package at a
different version refuses and writes no index. **Held in REAL virtual environments**
by `tests_e2e/test_plugin_l4_gate.py` (phase 2): wheels built from this tree, two
venvs — one with `foxx-decoder-json`, one with it and an undeclared `foxx-decoder-pdf` —
ingest one repository to byte-identical `.foxx/index/` trees; the installed
`foxx_decoder_json` edited in place, and a row pinned at another version, each stop
`foxx ingest` with no index written.

**The fifteen first-party packages**, by `constants.toml [plugins.packages]`:

| package | reads | depends on |
|---|---|---|
| `foxx-decoder-json` | `.json` `.jsonl` | — |
| `foxx-decoder-config` | `.toml` `.yaml` `.yml` `.ini` `.cfg` `.properties` | `foxx-decoder-json` |
| `foxx-decoder-html` | `.html` `.htm` `.xhtml` | `foxx-extension-table` |
| `foxx-decoder-sheet` | `.xlsx` `.xlsm` `.csv` `.tsv` | `foxx-extension-table` |
| `foxx-decoder-office` | `.docx` `.docm` `.pptx` `.pptm` | `foxx-extension-table` |
| `foxx-decoder-xml` | `.xml` | `foxx-decoder-json` |
| `foxx-decoder-drawio` · `foxx-decoder-mail` | `.drawio` `.dio` · `.eml` `.mbox` | `foxx-decoder-html` |
| `foxx-decoder-pdf` · `-svg` · `-image` · `-rtf` | one format each | — |
| `foxx-fetcher-http` · `foxx-fetcher-cdp` | `fetch=http` · `fetch=cdp` | **nothing from foxx** |
| `foxx-extension-table` | — (declared beside a dependent, never chosen alone) | `foxx-core` |

Every decoder package also depends on `foxx-core`. ⚠ **Phase 2 found two
dependencies the item's table did not list**: `foxx-decoder-config` and
`foxx-decoder-xml` both import `foxx-decoder-json`'s helpers (`_prose`, `_label`), the
same way `mail` and `drawio` import `html`. Declared in each `pyproject.toml` and in
`[plugins.packages.*] depends`, so `foxx setup` closes over them.

### Consequences

- **Breaking for every consumer, once.** After the upgrade a repository needs `foxx
  setup`, the install line it prints, and a commit of `.foxx/config/plugins.toml`. `foxx
  doctor` says so in one line on the first run.
- **Engine fixes reach consumers again**, because setup seeds no copy
  ([SR-FETCHER](0117_fetcher.md) decision 6). A copy an older setup left keeps
  overriding; `foxx doctor`'s `seeded copies removable` row names every unedited one.
- **Typosquats are possible** — PyPI has no namespaces, so a `foxx-decoder-*` name foxx
  does not own can be published by anyone. The pin is the defence: a declared package
  runs only at its digest. `foxx doctor` marks the first-party set.
- **The decoders are packages** (phase 2, 2026-10-20). Every module moved out of
  `src/foxx/decode/` into its package with its output unchanged; foxx-core and
  foxx-engine ship no decoder. An undeclared format is no longer read, and is counted.
- **A release re-extracts nothing by itself** (P12, ruling 1): the package version is
  in REGISTER's column, not the reuse key. So REGISTER names the distribution
  installed at the last ingest, which a lockstep bump alone cannot distinguish from
  the one that extracted — accepted, because a module whose output moves bumps its
  own `VERSION`.
- **A copy seeded before phase 2 stops ingest** if it imports a module that moved
  (`foxx.decode.json`, `foxx.decode.ext.table`): the error names the new import and says
  to delete an unedited copy, which `foxx doctor` lists.
- **The per-fetcher `[sources.url.config.<name>]` tables are no longer scaffolded.**
  They were derived from the two templates, which may not be installed when setup runs.

### Alternatives considered

- **A — repository-local files only.** Every format a file in `.foxx/decoders/`. Lost:
  the copies an engine fix can never reach are the defect P9 exists to end.
- **B — discovered entry points.** Lost to L4: what ran would be what the machine had.
- **Optional extras (`foxx-engine[pdf]`).** Refused twice by SR-LAW-2: the choice lives
  on the machine, not in the repository.
- **Pinning the `RECORD` file's own hash.** Lost: it lists installer-written files, so
  pip, uv and an editable checkout of one release would never agree.

### Reference (required)

- W-289 (closed 2026-12-16, archived) — the ruling, the package table and the
  design this record states; what shipped is in
  [`work/IMPLEMENTATION.md`](../work/IMPLEMENTATION.md).
- [`src/foxx/plugins.py`](../src/foxx/plugins.py) and its tests.

### Veto condition

**Reopen this decision if any of these becomes true:**

1. **A package runs that `.foxx/config/plugins.toml` does not declare, or runs although it
   differs from its pin.** `plugins.load` is the only place one is executed.
2. **Two environments on one repository build different indexes** because of what each
   had installed (P13).
3. **An engine module imports a plugin package by name.**

**How to check it:** `uv run pytest -q tests/test_plugins.py tests/test_plugin_fence.py tests/test_plugin_packages.py tests/test_plugin_registry.py tests_e2e/test_plugin_l4_gate.py`.

---

## References

*Every source this record cites, gathered in one place. §2's **Reference
(required)** names the grounding; this is the complete list. An archived
document is never listed here — the body may name one, but archive is not
evidence.*

**Records** — [SR-LAW-2](0004_LAW-2-zero-cost.md) · [SR-DECODE](0139_decode.md) · [SR-DOTFOXX](0102_foxx-directory.md) · [SR-INGEST](0106_ingest.md) · [SR-FETCHER](0117_fetcher.md) · [SR-CDP-FETCHER](0118_cdp-fetcher.md) · [SR-TYPES](0128_types-list.md) · [SR-WORK-RELEASE](0063_WORK-release.md)

**Code**

- [`src/foxx/plugins.py`](../src/foxx/plugins.py)
- [`src/foxx/constants.toml`](../src/foxx/constants.toml)
- [`tests/test_plugins.py`](../tests/test_plugins.py)
- [`tests/test_plugin_fence.py`](../tests/test_plugin_fence.py)
- [`tests/test_plugin_packages.py`](../tests/test_plugin_packages.py)
- [`tests/test_plugin_registry.py`](../tests/test_plugin_registry.py)
- [`tests_e2e/test_plugin_l4_gate.py`](../tests_e2e/test_plugin_l4_gate.py)
- [`src/foxx/decode/__init__.py`](../src/foxx/decode/__init__.py) — the registry the declaration gates

**Project docs**

- [`work/IMPLEMENTATION.md`](../work/IMPLEMENTATION.md)
