# foxx-reader

Part of [foxx](https://github.com/arpitarya/foxx) (pronounced "fox") — rank your written knowledge
from a small index committed to git; fetch content from the systems that own
it; verify freshness at answer time.

**`foxx-reader` is the reader: `foxx ask`, `find`, `answer` (refer included — the cited document is re-read from its source and re-checked), `lexical`, `verify`, `explain`, `graph`, `path`, `build`, `mcp`, `lsp` and `llms`, plus a reader's `foxx doctor`. It reads a committed index; it never writes one.**

Most people want everything: `pip install foxx-engine` installs `foxx-core`,
`foxx-reader` and `foxx-writer` together, exactly as one package did before.
Install a role package alone for a machine that only reads (an agent backend)
or only writes (a CI job that keeps the index current). A verb from a package
that is not installed is refused by name.

All four packages are released together, on one version, with no third-party
dependency anywhere in the tree. Documentation:
<https://github.com/arpitarya/foxx#readme>
