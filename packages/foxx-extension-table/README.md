# foxx-extension-table

Part of [foxx](https://github.com/arpitarya/foxx) (pronounced "fox") — rank your written knowledge
from a small index committed to git; fetch content from the systems that own
it; verify freshness at answer time.

**`foxx-extension-table` is a foxx extension package: the table extension the HTML, sheet and office decoders share.** Only `foxx-engine` is mandatory;
everything else is declared per repository in the committed
`.foxx/config/plugins.toml`, pinned to one version and digest, and refused loudly when
it is missing or differs, so two machines on one repository never build
different indexes.

It is never chosen on its own: `foxx-decoder-html`, `foxx-decoder-sheet` and
`foxx-decoder-office` depend on it, and `foxx setup` declares it beside them.

It is released on foxx's own version, together with every other foxx package.
Documentation: <https://github.com/arpitarya/foxx#readme>
