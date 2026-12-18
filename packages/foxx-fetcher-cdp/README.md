# foxx-fetcher-cdp

Part of [foxx](https://github.com/arpitarya/foxx) (pronounced "fox") — rank your written knowledge
from a small index committed to git; fetch content from the systems that own
it; verify freshness at answer time.

**`foxx-fetcher-cdp` is a foxx fetcher package: your signed-in Chrome, over the DevTools protocol.** Only `foxx-engine` is mandatory;
everything else is declared per repository in the committed
`.foxx/config/plugins.toml`, pinned to one version and digest, and refused loudly when
it is missing or differs, so two machines on one repository never build
different indexes.

It carries one fetcher, imported as `foxx_fetcher_cdp`. It imports nothing from foxx and
depends on nothing: foxx loads it only when a URL line in `.foxx/sources/urls` says
`fetch=cdp`, and only when `.foxx/config/plugins.toml` declares it. A file at
`.foxx/fetchers/cdp.py` in your repository overrides it (SR-PLUGINS P8).

Every fetcher returns HTML for foxx to read, so a repository that declares it also
declares `foxx-decoder-html`; `foxx setup` writes both.

It is released on foxx's own version, together with every other foxx package.
Documentation: <https://github.com/arpitarya/foxx#readme>
