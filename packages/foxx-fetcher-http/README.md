# foxx-fetcher-http

Part of [foxx](https://github.com/arpitarya/foxx) (pronounced "fox") — rank your written knowledge
from a small index committed to git; fetch content from the systems that own
it; verify freshness at answer time.

**`foxx-fetcher-http` is a foxx fetcher package: a plain HTTP GET, standard library only.** Only `foxx-engine` is mandatory;
everything else is declared per repository in the committed
`.foxx/config/plugins.toml`, pinned to one version and digest, and refused loudly when
it is missing or differs, so two machines on one repository never build
different indexes.

It carries one fetcher, imported as `foxx_fetcher_http`. It imports nothing from foxx and
depends on nothing: foxx loads it only when a URL line in `.foxx/sources/urls` says
`fetch=http`, and only when `.foxx/config/plugins.toml` declares it. A file at
`.foxx/fetchers/http.py` in your repository overrides it (SR-PLUGINS P8).

Every fetcher returns HTML for foxx to read, so a repository that declares it also
declares `foxx-decoder-html`; `foxx setup` writes both.

It is released on foxx's own version, together with every other foxx package.
Documentation: <https://github.com/arpitarya/foxx#readme>
